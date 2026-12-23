"""Validate the portable package graph and select affected cross-module contracts."""
import argparse
import registry
import csv
from graphlib import TopologicalSorter
import os
from pathlib import Path
import re

from checks import check_links, distinct, require
import samples

ROOT = Path("docs/framework")
MODULES = set("""
core aop generators analyzers configuration validation security cache sqlite cloudflare
providers http rpc signalr streaming messaging resilience reliability execution integration
diagnostics usage ai harness testing wasm ci serialization
""".split())
ROLES = {"portable", "compiler", "bridge", "host", "tool", "testing", "service"}


def table(name, columns):
    with (ROOT / name).open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file, delimiter="\t")
        require(reader.fieldnames == columns.split(), name + " header")
        rows = list(reader)
    require(all(None not in row and all(v and v == v.strip() for v in row.values()) for row in rows), name + " shape")
    return rows


def catalog(packages, gates):
    names = distinct([p["package"].casefold() for p in packages], "project scopes")
    require({p["module"] for p in packages} == MODULES - {"ci", "wasm"}, "Module coverage")
    by_name = {p["package"]: p for p in packages}
    roles = {name: p["role"] for name, p in by_name.items()}
    require(len(names) == 53 and set(roles.values()) == ROLES, "Package coverage or roles")
    refs = {}
    for name, p in by_name.items():
        require(re.fullmatch(r"[A-Z][A-Za-z0-9]*(?:\.[A-Z][A-Za-z0-9]*)*", name), name)
        deps = p["references"]
        refs[name] = set() if deps == "-" else distinct(deps.split(","), name)
        require(refs[name] <= by_name.keys(), "Unknown dependency of " + name)
        allowed = {"portable"} if p["role"] in {"portable", "testing", "service"} else {"portable", "bridge"}
        if p["role"] == "host":
            allowed.add("host")
        if p["role"] in {"compiler", "tool"} or name in {"Core", "Serialization"}:
            allowed.clear()
        require({roles[d] for d in refs[name]} <= allowed, "Layer violation " + name)
    require(roles.get("Core") == "portable" and roles.get("Testing") == "testing", "Foundation roles")
    require({k for k, v in roles.items() if v == "compiler"} ==
            {"Generators", "Analyzers", "Sqlite.Generator"}, "Compiler leakage")
    require({k for k, v in roles.items() if v == "host"} ==
            {"Cloudflare.SharpFlare", "Cloudflare.Runtime.SharpFlare"}, "Host isolation")
    require(all(n in names for n in MODULES - {"ci", "wasm", "cloudflare"}), "Missing primary project")
    for name, row in by_name.items():
        if name.lower() in MODULES:
            require(row["module"] == name.lower(), "Wrong primary owner " + name)
    # The portable contracts can gain a reverse edge without forming a cycle.
    # Keep the optional DTO codec and the legacy data slice independent.
    require(all("Serialization" not in edges for edges in refs.values()), "Codec must be opt-in")
    require(not refs["Sqlite"] and not refs["Cloudflare.Abstractions"], "SQL baseline dependency")
    require(refs["Testing"] == {"Core"}, "Test fixture leakage")
    require(all(by_name[target]["module"] == "sqlite"
                for name in by_name if by_name[name]["module"] == "sqlite"
                for target in refs[name]), "SQL slice must not import upper modules")
    require(all(by_name[name]["module"] == "sqlite" or "Sqlite" not in edges
                or name == "Reliability.Sqlite" for name, edges in refs.items()), "SQL adapter leakage")
    tuple(TopologicalSorter(refs).static_order())
    require(distinct([g["owner"] for g in gates], "gate owners") == MODULES, "Gate coverage")
    require(distinct([g["id"] for g in gates], "gate IDs") ==
            {f"F{i:02}" for i in range(1, len(MODULES) + 1)}, "Gate IDs")
    for g in gates:
        actors = distinct(g["participants"].split(","), g["id"])
        require(g["owner"] in actors and len(actors) > 1 and actors <= MODULES and
                g["stimulus"] != g["oracle"], "Invalid gate " + g["id"])
    return by_name, refs, gates


def read_catalog():
    return catalog(table("packages.tsv", "module package role references"),
                   table("gates.tsv", "id owner participants stimulus oracle"))


def impact(changed, data):
    packages, refs, gates = data
    require(changed <= MODULES, f"Unknown modules {changed - MODULES}")
    # Propagate through the actual changed projects. A bridge does not taint its siblings.
    touched = set(changed)
    if touched & {"ci", "wasm", "testing", "generators", "analyzers"}:
        touched = MODULES.copy()
    affected = {name for name, p in packages.items() if p["module"] in touched}
    for name in TopologicalSorter(refs).static_order():
        if affected & refs[name]:
            affected.add(name)
            touched.add(packages[name]["module"])
    selected = [g for g in gates if touched.intersection(g["participants"].split(","))]
    return sorted(touched | {g["owner"] for g in selected}), sorted(g["id"] for g in selected)


def flows(gates):
    rows = table("flows.tsv", "id gates name fixture cut assertion recovery")
    require(distinct([r["id"] for r in rows], "flows") == {f"E{i:02}" for i in range(1, 10)},
            "Scenario roster")
    covered = set()
    for row in rows:
        covered.update(distinct(row["gates"].split(","), row["id"]))
        require(len({row[k] for k in ("fixture", "cut", "assertion", "recovery")}) == 4,
                "Incomplete scenario " + row["id"])
    require(covered == {g["id"] for g in gates}, "Unknown or unreachable gate")
    by_flow = {row["id"]: set(row["gates"].split(",")) for row in rows}
    require({"F02", "F09", "F10", "F17"} <= by_flow["E02"], "Missing rollback prerequisite")
    require({"F11", "F19", "F23", "F24"} <= by_flow["E05"], "Missing recovery prerequisite")
    require(by_flow["E09"] == {"F27"} and all("F27" not in group for key, group in by_flow.items()
                                            if key != "E09"), "Document work is independent")

    return rows


def selected_flows(rows, selected):
    return [r["id"] for r in rows if set(selected).intersection(r["gates"].split(","))]


def changed_modules(paths):
    changed = {Path(p).stem for p in paths}
    if not paths or any(Path(p).parent != ROOT or not p.endswith(".md") for p in paths) or "README" in changed:
        changed = MODULES
    return sorted(changed)


MAPPING = "## 上游行为与实施映射"
HEADER = "| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |"
PINNED = re.compile(r"\]\(https://github\.com/[^/]+/[^/]+/blob/[a-f0-9]{40}/[^)#\s]+#L[1-9]\d*(?:-L\d+)?\)")


def references(content, path):
    require(content.count(MAPPING) == 1, f"Missing or duplicate implementation map in {path}")
    body, section = content.split(MAPPING)
    require(section.count(HEADER) == 1, f"Missing implementation header in {path}")
    lines = section.split(HEADER)[1].strip().splitlines()
    require(lines and lines[0].replace(" ", "") == "|---|---|---|---|---|", f"Bad table in {path}")
    rows = [line for line in lines[1:] if line.startswith("|")]
    require(len(rows) >= 4 and rows == lines[1:1 + len(rows)], f"Incomplete mapping in {path}")
    for n, line in enumerate(rows, 1):
        cells = [s.strip() for s in line.strip("|").split("|")]
        where = f"{path} mapping {n}"
        require(len(cells) == 5 and all(cells) and cells[0] == str(n), where + " order or shape")
        for field in cells[1:3]:
            require(PINNED.search(field), where + " needs a source and a test pinned to lines")
        case = re.search(r"[A-Za-z][A-Za-z0-9_.-]*", cells[-1])
        require(case and re.search(r"(?<![\w.-])" + re.escape(case[0]) + r"(?![a-zA-Z0-9_-])",
                                   body, re.ASCII), where + " unknown acceptance reference")
    return len(rows)


# The Plan owns target selection independently of the shared Design tables.
TARGET_GROUPS = {
    "M,A,N,N+,W": "01 02 03 15 18 21 22 25",
    "M,A,N,N+,W,B": "04 12 13 28",
    "M,A,N,N+,W,C": "06 09 17 20 24",
    "M,N,N+,W,C": "05 11 16 19 23",
    "N,N+,W,B,C": "14",
    "N,N+,W,C": "10 26",
    "R,M,A,N,N+,W": "07",
    "R,M": "08",
    "D": "27",
}
REQUIRED_TARGETS = {"F" + k: set(cols.split(",")) for cols, ids in TARGET_GROUPS.items() for k in ids.split()}


# Removing a still-valid case ID is different from misspelling it.
REQUIRED_CASES = {
    "F16": {"messaging": {"MSG13"}, "reliability": {"REL15"}},
    "F17": {"reliability": {"REL09", "REL12", "REL16"}},
    "F19": {"execution": {"EX18"}, "reliability": {"REL14"}},
    "F20": {"integration": {"IN17", "IN18"}},
    "F23": {"ai": {"AI-01", "AI-02"}, "cloudflare": {"CF3"}},
    "F24": {"harness": {"HA-10", "HA-12", "HA-13", "HA-14"}},
    "F25": {"testing": {"T04"}},
    "F26": {"cloudflare": {"CF4", "CF9"}, "sqlite": {"S3", "S6"}, "wasm": {"W3", "W5", "W6"}},
}


def acceptance(gates, modules):
    """Require one named fixture from every actor, even those without a package."""
    rows = table("acceptance.tsv", "gate driver cases targets negative_control")
    by_id = {g["id"]: g for g in gates}
    require(distinct([r["gate"] for r in rows], "test packets") == set(by_id), "Incomplete test packets")
    distinct([r["driver"] for r in rows], "joint drivers")
    content = {m: (ROOT / (m + ".md")).read_text().partition(MAPPING)[0] for m in modules}
    for row in rows:
        key = row["gate"]
        require(row["negative_control"].strip(), key + " missing negative control")
        require(re.fullmatch("[A-Z][A-Za-z0-9]+", row["driver"]), key + " driver")
        targets = distinct(row["targets"].split(","), key + " target")
        require(targets == REQUIRED_TARGETS[key],
                key + " incompatible targets")
        actors = []
        for assignment in row["cases"].split(","):
            module, sep, refs = assignment.partition("=")
            actors.append(module)
            require(sep and refs, key + " invalid case reference")
            cases = distinct(refs.split("+"), key + " cases")
            require(REQUIRED_CASES.get(key, {}).get(module, set()) <= cases, key + " missing required case")
            for case in cases:
                if module in content:
                    require(re.search(r"(?<![\w.-])" + re.escape(case) + r"(?![a-zA-Z0-9_-])",
                                      content[module], re.ASCII), f"{key}: unknown case {module}/{case}")
        require(actors == by_id[key]["participants"].split(","), key + " participant drift")
    return {r["gate"]: r for r in rows}

def documents(modules, gates):
    if "ci" in modules:
        expected_routes = "```text\n" + registry.routing_contract() + "\n```"
        require((ROOT / "ci.md").read_text().count(expected_routes) == 1, "CI route table drift")
    require(modules and modules <= MODULES, "Empty or unknown module selection")
    expected = {f"{m}.md" for m in MODULES} | {"README.md", "packages.tsv", "gates.tsv", "flows.tsv"}
    expected.update({"design.lock.json", "acceptance.tsv"})
    require({p.name for p in ROOT.iterdir() if p.name != ".DS_Store"} == expected, "Framework file roster")
    nav = (ROOT / "README.md").read_text()
    for name in MODULES:
        require(f"]({name}.md)" in nav, "Missing module link " + name)
    paths = [ROOT / f"{m}.md" for m in sorted(modules)]
    check_links([ROOT / "README.md", *paths])
    total = 0
    for path in paths:
        content = path.read_text()
        total += references(content, path)
        require(content.count("\n```") % 2 == 0, f"Unclosed code block in {path}")
        gate = next(g["id"] for g in gates if g["owner"] == path.stem)
        require(re.search(rf"\b{gate}\b", content), f"Missing {gate} in {path}")
        steps = re.findall(r"^##[ \t]+(M[1-4])\b", content, re.M)
        require(steps == ["M1", "M2", "M3", "M4"], f"Stage order {path}: {steps}")
    acceptance(gates, modules)
    samples.verify(ROOT, modules)
    print(f"Checked {total} implementation mappings in {len(paths)} module plans")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--impact", nargs="+", choices=sorted(MODULES))
    args = parser.parse_args()
    data = read_catalog()
    changes = args.impact or os.environ.get("KX_CHANGED_MODULES", "").split() or MODULES
    modules, gates = impact(set(changes), data)
    documents(set(modules), data[2])
    print(f"Validated {len(data[0])} projects. Modules:", *modules)
    print("Integration gates:", *gates)
    print("Scenarios:", *selected_flows(flows(data[2]), gates))

    from schedule import verify
    verify(set(modules))


if __name__ == "__main__":
    main()
