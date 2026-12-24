"""Check SQLite plan, closed packet schemas and optional immutable Design objects."""
import argparse
import csv
from graphlib import TopologicalSorter
from hashlib import sha256
import io
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import xml.etree.ElementTree as ET

from checks import check_links, distinct, keys, load, require

PRODUCT = {
    "repository": "NeuSharp/Kx",
    "branch": "sqlite",
    "reviewed_commit": "cc7271ba1f76bded94879bd1c0ef5a6f3ae78ac8",
    "sdk": "11.0.101",
    "nuke": "10.1.0",
    "minimum_git": "2.54",
    "project": "eng/Kx.Build",
    "suite_target": "VerifySqlite"
}
HOST = PRODUCT["project"]
CLI = f"dotnet run --project {HOST} -- {PRODUCT['suite_target']} --suite"
ROOT = Path("docs/sqlite")
GRAPH = ROOT / "implementation-graph.json"
INPUTS = ROOT / "design-inputs.json"
HANDOFF = Path("ledger/evidence/sqlite/handoff.md")
SUITES = {"oracle", "surface", "wrangler", "consumer"}
INVENTORY = "27665fa8363f4b40181abfdf62f7fa98f713070b5f44c3415c5052d5dca735aa"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def bindings(data):
    keys(data, "schema_version repository branch state commit contracts catalogs files features review product")
    require(data["schema_version"] == 1 and data["repository"] == "NeuSharp/Design"
            and data["branch"] == "sqlite" and data["state"] == "integrated"
            and re.fullmatch("[a-f0-9]{40}", data["commit"]), "Design binding")
    contracts = data["contracts"]
    ids = distinct([s["id"] for s in contracts], "contract IDs")
    require(len(ids) == 17 and {"NUKE", "QUAL", "VERIFY", "UPGRADE"} <= ids, "Contract count or NUKE contract")
    require(data["product"] == PRODUCT, "Kx baseline drift")
    for s in contracts:
        keys(s, "id revision path sha256")
        require(type(s["revision"]) is int and s["revision"] > 0, s)
    for c in data["catalogs"]:
        keys(c, "path rows sha256")
    require({c["path"]: c["rows"] for c in data["catalogs"]} == {
        "docs/sqlite/surface/api.tsv": 25679, "docs/sqlite/contracts/features.tsv": 117,
        "docs/sqlite/surface/manual.tsv": 1334, "docs/sqlite/surface/tooling.tsv": 4719,
        "docs/sqlite/contracts/qualifications.tsv": 64, "docs/sqlite/contracts/experiments.tsv": 127,
        "docs/sqlite/contracts/projects.tsv": 7, "docs/sqlite/contracts/upgrades.tsv": 10}, "Catalogs")
    for item in data["files"]:
        keys(item, "path sha256")
    require({s["path"] for s in data["files"]} == {
        "docs/sqlite/contracts/index.json", "docs/sqlite/README.md", "eng/surface/inventory.py",
        "eng/surface/baselines.py", "eng/surface/queue_index.py"}, "Files")
    files = contracts + data["catalogs"] + data["files"]
    distinct([s["path"] for s in files], "input paths")
    for s in files:
        require(re.fullmatch("[a-zA-Z0-9_./-]+", s["path"]) and ".." not in s["path"]
                and not s["path"].startswith("/") and re.fullmatch("[a-f0-9]{64}", s["sha256"]), s)
        if s["path"].endswith("api.tsv"):
            require(s["sha256"] == INVENTORY, "jOOQ census digest")
    require(len(data["features"]) == 117, "Feature count")
    review = data["review"]
    require(set(review) == {"SQ-" + name for name in
            "API CORE DDL DML EXPR GEN LOCAL MAPPING MODEL PARSER SCHEMA SELECT SERVICES TX".split()},
            "Review owners")
    for owner, stats in review.items():
        require(set(stats) <= {"api", "tooling", "manual", "sha256"} and
                re.fullmatch("[a-f0-9]{64}", stats["sha256"]) and
                all(type(v) is int and v > 0 for k, v in stats.items() if k != "sha256"),
                f"{owner} review queue")
    for name, count in (("api", 25679), ("manual", 1334), ("tooling", 4719)):
        require(sum(stats.get(name, 0) for stats in review.values()) == count, f"{name} review count")
    return {s["id"]: s for s in contracts}


def cross_check(directory, inputs):
    pin = inputs["commit"]

    def read(path):
        return subprocess.check_output(["git", "-C", directory, "show", f"{pin}:{path}"])

    for s in inputs["contracts"] + inputs["catalogs"] + inputs["files"]:
        require(sha256(read(s["path"])).hexdigest() == s["sha256"], f"Changed Design object {s['path']}")
    index = json.loads(read("docs/sqlite/contracts/index.json"))
    require(index["contracts"] == [{k: v for k, v in s.items() if k != "sha256"}
                                   for s in inputs["contracts"]], "Contract revisions or paths")
    require(index["product"] == inputs["product"], "Kx and Design disagree")
    require(index["catalogs"] == inputs["catalogs"], "Catalog drift")
    require(index["review"] == inputs["review"], "Review owner or digest drift")
    projects = list(csv.DictReader(io.StringIO(read("docs/sqlite/contracts/projects.tsv").decode()),
                                   delimiter="\t"))
    nodes = {n["id"]: n for n in load(GRAPH)["nodes"]}
    build = set(nodes["SQ-BUILD"]["write_scopes"])
    examples = {p for p in nodes["SQ-PACKAGE"]["write_scopes"] if p.startswith("tests/consumers/")}
    require(examples == {f"tests/consumers/{r['project']}.cs" for r in projects
                         if r["candidate"] != "analyzer"}, "Candidate consumer drift")
    expected = {f"src/{r['project']}/{leaf}" for r in projects
                for leaf in (r["project"] + ".csproj", "packages.lock.json")}
    require({p for p in build if p.startswith("src/")} == expected, "Project or lock roster drift")
    upgrades = csv.DictReader(io.StringIO(read("docs/sqlite/contracts/upgrades.tsv").decode()),
                              delimiter="\t")
    require([(r["id"], r["packet"]) for r in upgrades] == list(UPGRADES.items()),
            "Host upgrade handoff differs from Design")
    rows = list(csv.DictReader(io.StringIO(read("docs/sqlite/contracts/features.tsv").decode()), delimiter="\t"))
    for row in rows:
        uid = row["packet"]
        expected = f"| `{row['id']}` | {row['required_check']} |"
        doc = (ROOT / "tasks" / f"{uid}.md").read_text()
        require(expected in section(doc, "Required behavior").splitlines(),
                f"{uid} Design check drift for {row['id']}")
    require({r["id"]: [r["contract"], r["packet"]] for r in rows} == inputs["features"], "Feature drift")
    matrix = list(csv.DictReader((ROOT / "acceptance/local-matrix.tsv").read_text().splitlines(),
                                 delimiter="\t"))
    fields = ("id", "packet", "local", "d1", "do")
    require([[r[k] for k in fields] for r in matrix] == [[r[k] for k in fields] for r in rows],
            "Per-host matrix differs from pinned Design")
    require(index["status"] == inputs["state"] and index["implementation_authorized"] is False,
            "Expected integrated documentation only")
    subprocess.run(["git", "-C", directory, "merge-base", "--is-ancestor", pin, "origin/sqlite"],
                   check=True)
    print(f"Verified {inputs['state']} Design objects at {pin}")


def check_product(directory):
    """Read a clean baseline and the current integration tip without touching the user's checkout."""
    pin = PRODUCT["reviewed_commit"]
    remote = "origin/" + PRODUCT["branch"]
    tip = subprocess.check_output(["git", "-C", directory, "rev-parse", "--verify", remote], text=True).strip()
    subprocess.run(["git", "-C", directory, "merge-base", "--is-ancestor", pin, tip], check=True)

    def read(ref, path):
        return subprocess.check_output(["git", "-C", directory, "show", f"{ref}:{path}"]).decode()

    for ref in dict.fromkeys([pin, tip]):
        sdk = json.loads(read(ref, "global.json"))["sdk"]
        require(sdk["version"] == PRODUCT["sdk"] and sdk["rollForward"] == "disable", "Kx SDK drift")
        versions = ET.fromstring(read(ref, "Directory.Packages.props"))
        require([n.get("Version") for n in versions.iter("PackageVersion") if n.get("Include") == "Nuke.Build"]
                == [PRODUCT["nuke"]], "NUKE version drift")
        project = ET.fromstring(read(ref, f"{HOST}/Kx.Build.csproj"))
        require(any(n.get("Include") == "Nuke.Build" for n in project.iter("PackageReference")),
                "Kx.Build missing NUKE")
        require("NUKE" in read(ref, "AGENTS.md"), "Read the updated repository guidelines")
        targets = read(ref, f"{HOST}/Build.cs")
        for name in ("Verify", "InstallHooks", "CheckTooling", "SelectProjects", "CheckProject", "Consume"):
            require(re.search(rf"\bTarget\s+{name}\b", targets), f"Missing Kx target {name}")
        require("CI / Verification" in read(ref, ".github/workflows/ci.yml"), "Missing Kx verdict")
    print(f"Verified Kx base {pin} and {remote} at {tip}")


def check_scopes(nodes):
    owners = {}
    for task, node in nodes.items():
        scopes = distinct(node["write_scopes"], task)
        require(scopes, f"{task} empty write set")
        for path in scopes:
            key = path.rstrip("/").casefold()
            require(not key.endswith((".py", ".sh", ".ps1", ".mjs", ".js", ".cmd", ".bat")) and
                    not key.startswith(("eng/sqlite/", ".github/ci/")), f"Obsolete product scope {path}")
            require(re.fullmatch("[a-z0-9_.-]+(/[a-z0-9_.-]+)*", key)
                    and not {"..", "."}.intersection(key.split("/")), f"Bad scope {path}")
            require(key not in owners, f"Duplicate owner for {key}")
            owners[key] = task
    for key in owners:
        for prefix in PurePosixPath(key).parents:
            require(str(prefix) not in owners, f"Overlapping write scopes {prefix} and {key}")


def dependencies(nodes):
    parents = {}
    for task, node in nodes.items():
        start = distinct(node["start_dependencies"], task)
        extra = distinct(node["acceptance_dependencies"], task)
        require(not (start & extra) and (start | extra) <= nodes.keys(), f"{task} invalid dependency")
        parents[task] = start | extra
    tuple(TopologicalSorter(parents).static_order())
    required, queue = set(), ["SQ-ACCEPT"]
    while queue:
        task = queue.pop()
        if task not in required:
            required.add(task)
            queue.extend(parents[task])
    require(required == set(nodes), f"Disconnected tasks {nodes.keys() - required}")
    return parents


UPGRADES = {f"U{i:02d}": "SQ-" + name for i, name in enumerate(
    "BUILD CI PORTS BRIDGE D1 DO PACKAGE CONSUMER WORKER ACCEPT".split(), 1)}


def platform(nodes):
    """Keep the provider implementation independent of the SQL executors."""
    require({"SQ-PORTS", "SQ-BRIDGE", "SQ-D1", "SQ-DO"} <= nodes.keys(), "Platform roster")
    require({k for k, n in nodes.items() if "UPGRADE" in n["contracts"]} == set(UPGRADES.values()),
            "Host upgrade contracts")
    for key, uid in UPGRADES.items():
        local = section((ROOT / "tasks" / f"{uid}.md").read_text(), "Local controls")
        require(f"[`{key}`](../acceptance/local.md#host-upgrade-evidence)" in local,
                f"{uid} missing {key} proof")
    for uid, start, extra in (
        ("SQ-PORTS", {"SQ-BUILD"}, {"SQ-CI"}),
        ("SQ-BRIDGE", {"SQ-PORTS"}, {"SQ-CI"}),
        ("SQ-D1", {"SQ-CORE", "SQ-PORTS"}, {"SQ-CI", "SQ-BRIDGE"}),
        ("SQ-DO", {"SQ-CORE", "SQ-PORTS"}, {"SQ-CI", "SQ-BRIDGE"}),
    ):
        require(set(nodes[uid]["start_dependencies"]) == start and
                set(nodes[uid]["acceptance_dependencies"]) == extra, f"{uid} platform handoff")
    expected = {
        "SQ-PORTS": {"src/Kx.Cloudflare.Abstractions/Bindings/"},
        "SQ-BRIDGE": {"src/Kx.Cloudflare.SharpFlare/" + folder + "/"
                      for folder in ("Bindings", "Bridge", "buildTransitive")},
        "SQ-D1": {"src/Kx.Sqlite.Cloudflare/D1/"},
        "SQ-DO": {"src/Kx.Sqlite.Cloudflare/Durable/"},
    }
    for uid, node in nodes.items():
        sources = {p for p in node["write_scopes"] if p.startswith("src/")}
        if uid in expected:
            require(sources == expected[uid], f"{uid} platform scope")
        elif uid != "SQ-BUILD":
            require(not any(p.startswith(("src/Kx.Cloudflare", "src/Kx.Sqlite.Cloudflare"))
                            for p in sources), f"{uid} platform scope")


def assignment(stats):
    return (f"Review keys · runtime {stats.get('api', 0)} · tooling {stats.get('tooling', 0)} · "
            f"manual {stats.get('manual', 0)} · SHA-256 `{stats['sha256']}`")


def section(doc, title):
    key = f"\n## {title}\n"
    require(doc.count(key) == 1, f"Missing or duplicate section {title}")
    return doc.split(key)[1].split("\n## ", 1)[0]


def check_packet(n, inputs, contracts, vectors, edges):
    uid = n["id"]
    keys(n, "id title packet start_dependencies acceptance_dependencies contracts features vectors edges "
            "write_scopes validation command")
    require(re.fullmatch("SQ-[A-Z][A-Z0-9]*", uid) and n["packet"] == f"{ROOT}/tasks/{uid}.md", uid)
    refs = distinct(n["contracts"], uid)
    require(refs and refs <= contracts.keys(), f"{uid} unknown contract")
    expected = {f for f, (contract, task) in inputs["features"].items() if task == uid}
    require(distinct(n["features"], uid) == expected and
            all(inputs["features"][f][0] in refs for f in expected), f"{uid} feature coverage")
    require(distinct(n["vectors"], uid) == {v["id"] for v in vectors if v["feature"] in expected},
            f"{uid} control coverage")
    require(distinct(n["edges"], uid) == {v["id"] for v in edges if v["feature"] in expected},
            f"{uid} state control coverage")
    require(n["validation"] and distinct(n["validation"], uid) <= SUITES, f"{uid} acceptance")
    suffix = uid[3:].lower()
    suite = {"SQ-DIFF": "differential", "SQ-WORKER": "wrangler",
             "SQ-SURFACE": "surface --mode inventory"}.get(uid, suffix)
    require(n["command"] == f"{CLI} {suite}", f"{uid} NUKE suite")
    require({"NUKE", "QUAL", "VERIFY"} <= refs and {f"{HOST}/Sqlite/Suites/{suffix}/",
            f"{HOST}.Tests/Sqlite/{suffix}/"} <= set(n["write_scopes"]), f"{uid} NUKE ownership")
    if uid == "SQ-CI":
        require({f"{HOST}/{name}.cs" for name in ("Build", "Projects", "Selection", "Pipeline", "GitHooks")}
                <= set(n["write_scopes"]), "SQ-CI build host ownership")
    doc = Path(n["packet"]).read_text()
    lines = doc.splitlines()
    require(lines[0] == f"# {uid} · {n['title']}" and n["command"] in section(doc, "Exit").splitlines(), uid)
    for heading, field in [("Start dependencies", "start_dependencies"),
                           ("Additional acceptance dependencies", "acceptance_dependencies")]:
        require(f"{heading} `{', '.join(n[field]) or 'none'}`" in lines, f"{uid} {heading}")
    pin = inputs["commit"]
    require(f"Design commit `{pin}`" in lines, f"{uid} wrong pin")
    links = [f"- [{k} revision {contracts[k]['revision']}](https://github.com/NeuSharp/Design/"
             f"blob/{pin}/{contracts[k]['path']})" for k in n["contracts"]]
    refs = section(doc, "Inputs").splitlines()
    scopes = section(doc, "Exclusive writes in Kx").splitlines()
    require([s for s in refs if s.startswith("- [")] == links, f"{uid} input links")
    require([s for s in scopes if s.strip()] == [f"- `{s}`" for s in n["write_scopes"]],
            f"{uid} scopes")
    behavior = section(doc, "Required behavior") if n["features"] else ""
    require(re.findall(r"^\| `([a-z0-9-]+)` \|", behavior, flags=re.M) == n["features"],
            f"{uid} behavior table")
    expected_review = inputs["review"].get(uid)
    require([s for s in lines if s.startswith("Review keys ·")] ==
            ([assignment(expected_review)] if expected_review else []), f"{uid} review assignment")
    if expected_review:
        require(f'python3 "$review/eng/surface/queue_index.py" --packet {uid}' in lines,
                f"{uid} review command")
    if n["edges"]:
        require(f"`{', '.join(n['edges'])}`" in doc and "(../acceptance/edge-cases.md)" in doc,
                f"{uid} state control list")
    if n["vectors"]:
        require(f"`{', '.join(n['vectors'])}`" in doc, f"{uid} control list")
    require(all(f"(../acceptance/{s}.md)" in doc for s in n["validation"]), uid)
    require("## Implementation sequence" in lines and "## Exit" in lines and
            all(any(l.startswith(f"{i}. ") and len(l) > 60 for l in
                    section(doc, "Implementation sequence").splitlines()) for i in range(1, 4)),
            f"{uid} missing instructions")


def behavior_digest(nodes):
    lines = []
    for node in nodes:
        if node["features"]:
            block = section(Path(node["packet"]).read_text(), "Required behavior")
            for line in block.splitlines():
                if line.startswith("| `"):
                    lines.append(node["id"] + "\t" + line + "\n")
    return sha256("".join(sorted(lines)).encode()).hexdigest()


def validate(graph, inputs):
    keys(graph, "schema_version implementation_authorized product design_commit inputs_sha256 behavior_sha256 nodes")
    require(graph["schema_version"] == 1 and graph["implementation_authorized"] is False and
            graph["product"] == PRODUCT, "Phase drift")
    require(graph["inputs_sha256"] == digest(INPUTS) and graph["design_commit"] == inputs["commit"],
            "Input pin drift")
    contracts = bindings(inputs)
    nodes = {n["id"]: n for n in graph["nodes"]}
    require(len(nodes) == len(graph["nodes"]) == 27 and "SQ-ACCEPT" in nodes, "Packet roster")
    platform(nodes)
    parents = dependencies(nodes)
    check_scopes(nodes)
    require({str(p) for p in (ROOT / "tasks").glob("*.md")} == {n["packet"] for n in nodes.values()},
            "Packet file set")
    require(all(k in contracts and t in nodes for k, t in inputs["features"].values()), "Feature owner")
    vector_path = ROOT / "acceptance/vectors.json"
    vectors = load(vector_path)["cases"]
    edges = load(ROOT / "acceptance/edge-cases.json")["cases"]
    require(all(v["feature"] in inputs["features"] for v in vectors + edges), "Unknown control feature")
    require(inputs["review"].keys() <= nodes.keys(), "Absent review owner")
    require(digest(vector_path) in (ROOT / "research/wrangler-probe.md").read_text(),
            "Wrangler replay requires requalification")
    nav = (ROOT / "README.md").read_text()
    for n in nodes.values():
        check_packet(n, inputs, contracts, vectors, edges)
        cols = [f"[{n['id']}](tasks/{n['id']}.md)", n["title"],
                ", ".join(n["start_dependencies"]) or "none",
                ", ".join(n["acceptance_dependencies"]) or "none"]
        require("| " + " | ".join(cols) + " |" in nav, f"{n['id']} navigation drift")
    require(graph["behavior_sha256"] == behavior_digest(graph["nodes"]), "Behavior check text drift")
    require({c for n in nodes.values() for c in n["contracts"]} == contracts.keys(), "Unused contract")
    require(inputs["commit"] in HANDOFF.read_text(), "Stale handoff")
    print(f"Verified {len(nodes)} packets, {len(inputs['features'])} features, {len(vectors)} vectors and {len(edges)} state controls")
    return nodes, parents


def ready(nodes, parents, done):
    require(done <= nodes.keys(), f"Unknown IDs {done - nodes.keys()}")
    require(all(parents[t] <= done for t in done), "Completed tasks must include their prerequisites")
    return ([t for t, n in nodes.items() if t not in done and set(n["start_dependencies"]) <= done],
            [t for t in nodes if t not in done and parents[t] <= done])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design", type=Path, help="Verify the exact pinned objects in a Design clone")
    parser.add_argument("--kx", type=Path, help="Verify Kx NUKE pins against the fetched origin/sqlite")
    parser.add_argument("--ready", nargs="*", metavar="ACCEPTED", help="List dependency-ready packets")
    args = parser.parse_args()
    inputs = load(INPUTS)
    nodes, parents = validate(load(GRAPH), inputs)
    check_links()
    if args.design:
        cross_check(args.design, inputs)
    if args.kx:
        check_product(args.kx)
    if args.ready is not None:
        start, complete = ready(nodes, parents, set(args.ready))
        print("Can start:", *start)
        print("All input dependencies satisfied:", *complete)
