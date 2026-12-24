"""Validate the portable package graph and select affected cross-module contracts."""
import argparse
import json

from boundaries import enforce, selection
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
diagnostics usage ai harness testing wasm ci serialization boot data repositories
routing sharding projection migrations scheduler batch mcp management parallel governance credits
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
    require(len(names) == 84 and set(roles.values()) == ROLES, "Package coverage or roles")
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
    require(all(n in names for n in MODULES - {"ci", "wasm", "cloudflare", "routing", "sharding",
                                                  "projection", "migrations", "management", "mcp"}), "Missing primary project")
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
                or name in {"Reliability.Sqlite", "Data", "Data.Projection", "Data.Cloudflare", "Data.Reliable", "Repositories"}
                for name, edges in refs.items()), "SQL adapter leakage")
    enforce(by_name, refs)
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
    if touched & {"ci", "wasm", "testing", "generators", "analyzers", "boot"}:
        touched = MODULES.copy()
    affected = {name for name, p in packages.items() if p["module"] in touched}
    for name in TopologicalSorter(refs).static_order():
        if affected & refs[name]:
            affected.add(name)
            touched.add(packages[name]["module"])
    selected = [g for g in gates if touched.intersection(g["participants"].split(","))]
    return sorted(touched | {g["owner"] for g in selected}), sorted(g["id"] for g in selected)


def flows(gates):
    rows = table("flows.tsv", "id owner gates name fixture cut assertion recovery")
    require(distinct([r["id"] for r in rows], "flows") == {f"E{i:02}" for i in range(1, 27)},
            "Scenario roster")
    covered = set()
    owners = {g["id"]: g["owner"] for g in gates}
    leads = ("aop reliability rpc integration harness providers wasm execution ci boot repositories "
             "data boot data boot http reliability sharding scheduler mcp management migrations parallel governance credits usage").split()
    for row in rows:
        cases = distinct(row["gates"].split(","), row["id"])
        require(row["owner"] == leads[int(row["id"][1:])-1] and
                row["owner"] in {owners.get(k) for k in cases}, "Scenario lead " + row["id"])
        covered.update(cases)
        require(len({row[k] for k in ("fixture", "cut", "assertion", "recovery")}) == 4,
                "Incomplete scenario " + row["id"])
    require(covered == {g["id"] for g in gates}, "Unknown or unreachable gate")
    by_flow = {row["id"]: set(row["gates"].split(",")) for row in rows}
    require({"F02", "F09", "F10", "F17"} <= by_flow["E02"], "Missing rollback prerequisite")
    require({"F11", "F19", "F23", "F24"} <= by_flow["E05"], "Missing recovery prerequisite")
    for flow, required in {
        "E01": "01 02 03 04 05 06 07 08 21 28",
        "E02": "01 02 09 10 16 17 18 28",
        "E03": "01 04 05 12 13 14 15 21 28",
        "E04": "05 10 16 17 18 19 20 36",
        "E05": "01 05 11 15 17 19 22 23 24",
        "E06": "03 06 10 11 18 21 25",
        "E07": "07 08 09 13 25 26 28",
        "E08": "16 17 19 20 23 24 28",
        "E10": "29 01 02 03 04 12 13 21 25 28",
        "E11": "31 29 30 06 09 10 16 17",
        "E12": "30 09 10 17 19 24 31 35",
        "E13": "29 16 17 19 20 21 22 23 24 25 26",
        "E14": "30 31 09 10 16 17 06 19 32 33 34",
        "E15": "29 01 02 03 04 05 07 08 10 12 13 14 21 25 26 28",
        "E16": "12 11 10 05 06 15 18 28 13 14",
        "E17": "17 16 19 20 21 22 23 24 05 18",
        "E18": "32 33 34 30 31 09 10 17 35",
        "E19": "36 37 19 20 16 17 18",
        "E20": "38 21",
        "E21": "39 22",
        "E22": "35",
        "E23": "40 01 10 11 15 16 17 19 26 36 37",
        "E24": "41 40 10 16 18 19 21 26",
        "E25": "42 41 40 05 10 16 17 19 22 26",
        "E26": "22 10 11 16 17 19 21 23 26 30 39 40 41 42",
    }.items():
        require(["F" + step for step in required.split()] ==
                next(r["gates"].split(",") for r in rows if r["id"] == flow), "Missing application path " + flow)
    require(by_flow["E09"] == {"F27"} and all("F27" not in group for key, group in by_flow.items()
                                            if key != "E09"), "Document work is independent")

    return rows


def selected_flows(rows, selected):
    return [r["id"] for r in rows if set(selected).intersection(r["gates"].split(","))]


# Independent product baseline. Renumbering or dropping a promise must be an explicit change.
PRODUCT = (
    """
    core/C14/E15/P0 aop/A16/E15/P0 configuration/CFG11/E15/P0 validation/VAL10/E15/P0
    security/SEC11/E15/P0 cache/CA12/E16/P0 generators/G15/E15/P0 analyzers/N14/E15/P0
    sqlite/S9/E14/P0 cloudflare/CF17/E16/P1 providers/P10/E16/P1 http/H-Product/E16/P1
    rpc/R-Product/E16/P1 signalr/H18/E16/P1 streaming/S-Product/E16/P1 messaging/MSG19/E17/P0
    reliability/REL22/E17/P0 resilience/RS15/E16/P0 execution/EX28/E17/P1 integration/IN24/E17/P1
    diagnostics/DG-10/E15/P0 usage/US-11/E17/P1 ai/AI-17/E17/P1 harness/HA-17/E17/P1
    testing/T11/E15/P0 wasm/W8/E07/P0 ci/DX02/E09/P0 serialization/J-Product/E16/P0
    boot/BT11/E15/P0 data/DA14/E14/P1 repositories/RP17/E14/P1 routing/RT01/E18/P0
    sharding/SH01/E18/P1 projection/PJ01/E14/P1 migrations/MG01/E22/P0 scheduler/SC01/E19/P1
    batch/BA01/E19/P1 mcp/MC01/E20/P1 management/CM01/E21/P1
    parallel/PL01/E23/P1 governance/GV01/E24/P0 credits/CR01/E25/P0
    """
).split()


def requirements(gates, modules, spec=None):
    rows = table("requirements.tsv", "requirement module gate case priority scenario user need outcome recovery")
    paths = {r["id"]: r["gates"].split(",") for r in flows(gates)}
    require(len(rows) == len(gates) == len(PRODUCT), "Incomplete product requirements")
    distinct([r["need"] for r in rows], "customer jobs")
    result = {}
    for i, (row, gate, baseline) in enumerate(zip(rows, gates, PRODUCT), 1):
        module = row["module"]
        rid = f"PRD{i:02}"
        key = gate["id"]
        require(row["requirement"] == rid and row["gate"] == key and gate["owner"] == module and
                "/".join(row[k] for k in ("module", "case", "scenario", "priority")) == baseline,
                "Product contract drift " + rid)
        require(key in paths[row["scenario"]], "Unreachable customer outcome " + rid)
        require(len({row[k] for k in ("user", "need", "outcome", "recovery")}) == 4, "Missing oracle " + rid)
        if spec is not None:
            actors = dict(part.split("=") for part in spec[key]["cases"].split(","))
            require(row["case"] in actors[module].split("+"), "Unbound product proof " + rid)
        if module in modules:
            content = (ROOT / (module + ".md")).read_text().split("## 上游行为与实施映射")[0]
            require(re.search(r"(?<![\w.-])" + re.escape(row["case"]) + r"(?![a-zA-Z0-9_-])",
                              content, re.ASCII), "Missing product case " + rid)
        result[module] = row
    return result


def changed_modules(paths):
    changed = {Path(p).stem for p in paths}
    if not paths or any(Path(p).parent != ROOT or not p.endswith(".md") for p in paths) or changed & {"README", "product"}:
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
    "M,A,N": "01 02 03 15 18 21 22 25 32",
    "M,A,N,B": "04 12 13 28",
    "M,A,N,C": "06 09 17 20 24 30 31 33 34 36 37 40 41 42",
    "M,N,C": "05 11 16 19 23",
    "N,B,C": "14",
    "N,C": "10 26",
    "R,M,A,N": "07 29",
    "R,M": "08",
    "D": "27",
    "M,A": "35 38 39",
}
REQUIRED_TARGETS = {"F" + k: set(cols.split(",")) for cols, ids in TARGET_GROUPS.items() for k in ids.split()}


# Removing a still-valid case ID is different from misspelling it.
REQUIRED_CASES = {}
CONSUMER_CASES = {
    "F40": "parallel=PL01+PL02+PL03+PL04+PL05+PL06+PL07+PL08+PL09+PL10+PL11+PL12+PL13+PL14+PL15+PL16,execution=EX32,reliability=REL24,messaging=MSG21,cloudflare=CF18+CF19+CF20,providers=P9+P10,core=C02",
    "F41": "governance=GV01+GV02+GV03+GV04+GV05+GV06+GV07+GV08+GV09+GV10+GV11+GV12+GV13,resilience=RS17,cloudflare=CF18+CF19,core=C02",
    "F42": "credits=CR01+CR02+CR03+CR04+CR05+CR06+CR07+CR08+CR09+CR10+CR11+CR12+CR13+CR14+CR15+CR16,core=C02,cloudflare=CF18",
    "F01": "core=C02+C03+C13+C14+C15,security=SEC03",
    "F02": "aop=A02+A04+A12+A14+A15+A16+A17,core=C08,security=SEC02,validation=VAL05,resilience=RS07+RS14,cache=CA05,diagnostics=DG-02,usage=US-01,boot=BT03",
    "F03": "configuration=CFG04+CFG08+CFG09+CFG10+CFG11+CFG12,validation=VAL04,security=SEC08,boot=BT03,testing=T10",
    "F04": "validation=VAL03+VAL07+VAL08+VAL09+VAL10+VAL11,rpc=F04+R-Field,http=H-Bytes,signalr=H01,aop=A02,boot=BT03",
    "F05": "security=SEC05+SEC08+SEC09+SEC10+SEC11+SEC12,signalr=H07+H15,execution=EX08",
    "F06": "cache=CA04+CA09+CA10+CA11+CA12+CA13,security=SEC03,configuration=CFG04,aop=A02,boot=BT03",
    "F07": "generators=G07+G08+G09+G10+G11+G12+G13+G14+G15+G16,core=C10+C14,aop=A08+A13+A15+A16,configuration=CFG02,validation=VAL01,security=SEC07,cache=CA01,serialization=J06+J11,http=KXHTTP001,signalr=H01,rpc=F07,messaging=MSG02,integration=IN01,execution=EX01,ai=AI-03,harness=KXHARNESS001,boot=BT03+BT11,repositories=RP01+RP17,reliability=REL17,scheduler=SC01,batch=BA01",
    "F08": "analyzers=N08+N09+N10+N11+N12+N13+N14+N15,generators=G08,aop=A07+A16,security=SEC07,serialization=J06,rpc=F07,core=C01+C14,resilience=RS01,reliability=REL01,data=DA06,repositories=RP13+RP17,projection=PJ01+PJ03",
    "F09": "sqlite=S5+S6+S7+S8+S9,reliability=REL08",
    "F10": "cloudflare=CF4+CF9+CF16+CF17+CF-Assets+CF18+CF19+CF20+CF21,sqlite=S3,wasm=W3+W5,usage=US-14+US-15",
    "F11": "providers=P4+P5+P7+P9+P10+P-Isolation+P11+P12,cloudflare=CF6+CF9+CF17,streaming=BackpressureTests.cs",
    "F12": "http=H-Bytes+H-Upload+H-Commit+H-Deadline+H-Head+H-Orders+H-Product+H-Isolation,streaming=LifecycleTests.cs+FaultTests.cs+S-Encode,security=SEC05",
    "F13": "rpc=SnapshotTests.cs+R-Bytes+R-Resource+R-Head+R-Terminal+R-Orders+R-Product+R-Isolation,http=H-Bytes,signalr=H01,validation=VAL03,security=SEC04+SEC08,streaming=ReplayTests.cs",
    "F14": "signalr=H09+H10+H11+H12+H13+H14+H15+H16+H17+H18+Hub-Isolation,cloudflare=CF6,streaming=LifecycleTests.cs,security=SEC05",
    "F15": "streaming=BackpressureTests.cs+LifecycleTests.cs+S-Cancel+S-Pressure+S-Orders+S-Product+S-Isolation,core=C03+C09,ai=AI-02",
    "F16": "messaging=MSG05+MSG12+MSG13+MSG14+MSG15+MSG16+MSG17+MSG18+MSG19+MSG20+MSG21,cloudflare=CF2,reliability=REL07+REL15+REL17",
    "F17": "reliability=REL03+REL05+REL09+REL12+REL13+REL16+REL17+REL18+REL19+REL20+REL21+REL22+REL23+REL24+REL25,sqlite=S5,messaging=MSG06,data=DA08",
    "F18": "resilience=RS07+RS10+RS13+RS14+RS15+RS16+RS17,core=C03,execution=EX08,reliability=REL06",
    "F19": "execution=EX03+EX06+EX15+EX18+EX19+EX20+EX21+EX22+EX23+EX24+EX25+EX26+EX27+EX28+EX29+EX30+EX31+EX32,reliability=REL05+REL14,messaging=MSG10,cloudflare=CF4",
    "F20": "integration=IN06+IN07+IN13+IN14+IN15+IN16+IN17+IN18+IN19+IN20+IN21+IN22+IN23+IN24+IN25,messaging=MSG06,reliability=REL03,execution=EX04+EX18,resilience=RS02",
    "F21": "diagnostics=DG-04+DG-07+DG-06+DG-08+DG-09+DG-10+DG-11+DG-12+DG-13+DG-14,core=C03,usage=US-01,boot=BT03",
    "F22": "usage=US-04+US-05+US-08+US-09+US-10+US-11+US-12+US-13+US-14+US-15+US-16+US-17+US-18+US-19+US-20+US-21+US-22,ai=AI-06,diagnostics=DG-02",
    "F23": "ai=AI-01+AI-02+AI-09+AI-14+AI-15+AI-16+AI-17+AI-18,streaming=FaultTests.cs,usage=US-06,cloudflare=CF3",
    "F24": "harness=HA-04+HA-06+HA-07+HA-09+HA-10+HA-11+HA-12+HA-13+HA-14+HA-15+HA-16+HA-17+HA-18,ai=AI-03,execution=EX08+EX19+EX20,reliability=REL06,security=SEC05+SEC08,streaming=ReplayTests.cs",
    "F25": "testing=T03+T05+T07+T08+T04+T09+T10+T11+T12,core=C08,wasm=W1+W5",
    "F26": "wasm=W2+W3+W5+W6+W7+W8+W9+W10,sqlite=S6+S3,cloudflare=CF9+CF4,streaming=LifecycleTests.cs",
    "F27": "ci=F27+DX01+DX02+DX03,generators=G01,sqlite=S1,core=C01",
    "F28": "serialization=J01+J02+J08+J10+J12+J07+J-Orders+J-Product+J-Isolation,generators=G09,rpc=R-Bytes,messaging=MSG01,cache=CA08,http=H-Bytes,signalr=H01+H17,streaming=S-Orders,boot=BT08,testing=T10",
    "F29": "boot=BT03+BT06+BT08+BT09+BT10+BT11+BT12,core=C13,generators=G14+G15,analyzers=N13+N14,aop=A15,testing=T09+T10+T11",
    "F30": "data=DA01+DA02+DA03+DA04+DA05+DA06+DA07+DA08+DA09+DA10+DA11+DA12+DA13+DA14,core=C13,sqlite=S7+S8+S9,cloudflare=CF16,reliability=REL14+REL21,cache=CA11",
    "F31": "repositories=RP04+RP07+RP10+RP12+RP13+RP14+RP17,data=DA06+DA08+DA14,sqlite=S7+S9,generators=G14,boot=BT03,reliability=REL21",
    "F32": "routing=RT01+RT02+RT03+RT04+RT05+RT06+RT07+RT08,core=C13,data=DA01+DA07",
    "F33": "sharding=SH01+SH02+SH03+SH04+SH05+SH06+SH07+SH08+SH09+SH10,routing=RT01+RT06,data=DA09+DA14",
    "F34": "projection=PJ01+PJ02+PJ03+PJ04+PJ05+PJ06+PJ07+PJ08+PJ09+PJ10+PJ11+PJ12,data=DA06+DA14,sqlite=S9,reliability=REL21,messaging=MSG19,cache=CA11",
    "F35": "migrations=MG01+MG02+MG03+MG04+MG05+MG06,sqlite=S8",
    "F36": "scheduler=SC01+SC02+SC03+SC04+SC05+SC06,execution=EX22+EX23,reliability=REL05",
    "F37": "batch=BA01+BA02+BA03+BA04+BA05+BA06,execution=EX24+EX25+EX26+EX27,reliability=REL14",
    "F38": "mcp=MC01+MC02+MC03+MC04+MC05,ai=AI-03+AI-05+AI-08,harness=HA-18",
    "F39": "management=CM01+CM02+CM03+CF5+CF10+CF11+CF12+CF13+CF14+CF15,cloudflare=CF9",
}
for i, contract in enumerate(PRODUCT, 1):
    actor, case, _, _ = contract.split("/")
    REQUIRED_CASES.setdefault(f"F{i:02}", {}).setdefault(actor, set()).add(case)
for gate, assignments in CONSUMER_CASES.items():
    for assignment in assignments.split(","):
        owner, cases = assignment.split("=")
        REQUIRED_CASES.setdefault(gate, {}).setdefault(owner, set()).update(cases.split("+"))


def experience(gates, spec):
    rows = table("experience.tsv", "module starter slice case entry override assertion")
    require([r["module"] for r in rows] == [g["owner"] for g in gates], "Experience roster")
    starters = {
        "minimal": "core aop configuration validation security cache generators analyzers resilience diagnostics usage ci boot management credits",
        "web": "http rpc signalr streaming serialization",
        "data": "sqlite data repositories routing sharding projection migrations",
        "worker": "cloudflare providers messaging reliability integration wasm governance",
        "jobs": "execution scheduler batch parallel",
        "ai": "ai harness testing mcp",
    }
    for row, gate in zip(rows, gates):
        module = row["module"]
        starter = row["starter"]
        require(module in starters.get(starter, "").split() and
                row["slice"] == ("app" if starter == "minimal" else starter), "Wrong slice " + module)
        cases = dict(item.split("=") for item in spec[gate["id"]]["cases"].split(","))
        require(row["case"] in cases[module].split("+") and
                row["case"] in REQUIRED_CASES[gate["id"]][module], "Missing consumer proof " + module)
        fields = [row[k].strip() for k in ("entry", "override", "assertion")]
        require(all(fields) and len(set(fields)) == 3, "Incomplete experience " + module)
    return {row["module"]: row for row in rows}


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
        require(actors == by_id[key]["participants"].split(",") and REQUIRED_CASES[key].keys() <= set(actors),
                key + " participant drift")
    return {r["gate"]: r for r in rows}

def documents(modules, gates):
    if "ci" in modules:
        expected_routes = "```text\n" + registry.routing_contract() + "\n```"
        require((ROOT / "ci.md").read_text().count(expected_routes) == 1, "CI route table drift")
    require(modules and modules <= MODULES, "Empty or unknown module selection")
    expected = {f"{m}.md" for m in MODULES} | {"README.md", "packages.tsv", "gates.tsv", "flows.tsv",
                                                        "product.md", "requirements.tsv"}
    expected.update({"design.lock.json", "acceptance.tsv", "experience.tsv"})
    require({p.name for p in ROOT.iterdir() if p.name != ".DS_Store"} == expected, "Framework file roster")
    nav = (ROOT / "README.md").read_text()
    for name in MODULES:
        require(f"]({name}.md)" in nav, "Missing module link " + name)
    paths = [ROOT / f"{m}.md" for m in sorted(modules)]
    require("](product.md)" in nav and "](requirements.tsv)" in nav, "Missing product navigation")
    check_links([ROOT / "README.md", ROOT / "product.md", *paths])
    total = 0
    for path in paths:
        content = path.read_text()
        total += references(content, path)
        require(content.count("\n```") % 2 == 0, f"Unclosed code block in {path}")
        gate = next(g["id"] for g in gates if g["owner"] == path.stem)
        require(re.search(rf"\b{gate}\b", content), f"Missing {gate} in {path}")
        steps = re.findall(r"^##[ \t]+(M[1-4])\b", content, re.M)
        require(steps == ["M1", "M2", "M3", "M4"], f"Stage order {path}: {steps}")
    spec = acceptance(gates, modules)
    experience(gates, spec)
    requirements(gates, modules, spec)
    samples.verify(ROOT, modules)
    print(f"Checked {total} implementation mappings in {len(paths)} module plans")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--impact", nargs="+", choices=sorted(MODULES))
    parser.add_argument("--package", nargs="+", help="List exactly the selected project closure as JSON")
    args = parser.parse_args()
    data = read_catalog()
    if args.package:
        print(json.dumps(selection(distinct(args.package, "roots"), data), indent=2))
        return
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
