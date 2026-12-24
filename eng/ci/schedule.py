"""Compose independent framework milestones, frozen SQ packets and integration gates."""
import argparse
from graphlib import TopologicalSorter
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

from checks import distinct, keys, load, require
from framework import MODULES, ROOT, acceptance, experience, flows, read_catalog, requirements, selected_flows

LOCK = ROOT / "design.lock.json"
SQ = Path("docs/sqlite/implementation-graph.json")
STAGES = ["M1", "M2", "M3", "M4"]


def lock_data(directory, revision):
    def git(*args):
        return subprocess.check_output(["git", "-C", directory, *args])

    commit = git("rev-parse", "--verify", "--end-of-options", revision + "^{commit}").decode().strip()
    files = git("ls-tree", "-r", "--name-only", commit, "--", str(ROOT)).decode().splitlines()
    require(all(Path(f).parent == ROOT for f in files), "Nested Design contract")
    return {"repository": "NeuSharp/Design", "commit": commit, "files": {
        Path(f).name: sha256(git("show", f"{commit}:{f}")).hexdigest() for f in files}}


def validate_lock(lock):
    keys(lock, "repository commit files")
    require(isinstance(lock["files"], dict), "Design lock file map")
    require(lock["repository"] == "NeuSharp/Design" and re.fullmatch("[0-9a-f]{40}", lock["commit"]),
            "Invalid design pin")
    expected = {f"{m}.md" for m in MODULES} | {"README.md", "packages.tsv", "gates.tsv", "flows.tsv",
                                                        "product.md", "requirements.tsv"}
    require(lock["files"].keys() == expected, "Incomplete Design lock")
    for name, digest in lock["files"].items():
        require(re.fullmatch("[0-9a-f]{64}", digest), "Bad digest " + name)
        if name.endswith(".tsv"):
            require(sha256((ROOT / name).read_bytes()).hexdigest() == digest,
                    "Design graph or test changed: " + name)


def schedule(data, packets):
    packages, refs, gates = data
    start, finish = {}, {}

    def add(key, before, extra=()):
        require(key not in start, "Duplicate step " + key)
        start[key] = set(before)
        finish[key] = start[key] | set(extra)

    # A project check is its own consumer test. Never wait for a sibling or whole release.
    sq = {"Sqlite": {"SQ-CORE"}, "Sqlite.Generator": {"SQ-GEN"}, "Sqlite.Tool": {"SQ-SCHEMA"},
          "Sqlite.Local": {"SQ-LOCAL"}, "Sqlite.Cloudflare": {"SQ-D1", "SQ-DO"},
          "Cloudflare.Abstractions": {"SQ-PORTS"}, "Cloudflare.SharpFlare": {"SQ-BRIDGE"},
          "Data": {"SQ-TX"}, "Reliability.Sqlite": {"SQ-TX"}}
    for project, row in packages.items():
        owners = {row["module"]} | {packages[key]["module"] for key in refs[project]}
        add("PK." + project, {m + ".M1" for m in owners},
            {"PK." + key for key in refs[project]} | sq.get(project, set()))

    for module in sorted(MODULES):
        direct, bridges = set(), set()
        for name, row in packages.items():
            if row["module"] != module:
                continue
            targets = direct if row["role"] in {"portable", "testing", "service"} else bridges
            targets.update(packages[r]["module"] for r in refs[name])
        direct.discard(module)
        bridges -= direct | {module}
        add(module + ".M1", [])
        implementation = {d + ".M2" for d in direct}
        own = {p for p, row in packages.items() if row["module"] == module}
        primary = {name for name in own if packages[name]["role"] in {"portable", "testing", "service"}}
        if module in {"ai", "diagnostics", "usage", "cache"}:
            primary = {p for p in primary if "." not in p}
        implementation.update("PK." + name for name in primary)
        if module == "sqlite":
            implementation.update({"SQ-PORTS", "SQ-CORE"})
        if module in {"aop", "serialization", "configuration", "validation", "security", "cache", "http", "rpc", "signalr",
                      "messaging", "execution", "integration", "ai", "harness", "boot", "repositories", "reliability",
                      "scheduler", "batch"}:
            implementation.add("generators.M2")
        if module == "repositories":
            implementation.add("SQ-GEN")
        if module in {"resilience", "reliability", "data"}:
            implementation.add("analyzers.M2")
        add(module + ".M2", {module + ".M1"} | {d + ".M1" for d in direct}, implementation)
        integration = {module + ".M2"} | {d + ".M2" for d in direct | bridges}
        integration.update("PK." + name for name in own)
        if module == "parallel":
            # The actual delivery adapter is in Messaging.Cloudflare.
            integration.update({"messaging.M3", "providers.M3"})
        if module == "integration":
            integration.add("scheduler.M3")
        if module == "harness":
            integration.add("execution.M3")
        if module == "sqlite":
            integration.update({"SQ-LOCAL", "SQ-D1", "SQ-DO"})
        if module == "reliability":
            integration.add("SQ-TX")
        if module == "data":
            integration.update({"SQ-TX", "reliability.M3", "sqlite.M3"})
        if module == "rpc":
            integration.add("http.M3")  # Http.Sse is a bridge assembled in M3.
        add(module + ".M3", integration)
        release = {"PK." + dep for name in own for dep in refs[name]}
        if module == "sqlite":
            release.add("SQ-ACCEPT")
        if module == "migrations":
            release.update({"PK.Boot.Tool", "PK.Sqlite.Tool"})  # Compatibility invocation in a separate process.
        add(module + ".M4", [module + ".M3"], release)
    # Keep SQ start and acceptance dependencies distinct (especially SQ-CI vs SQ-BUILD).
    for p in packets:
        before = set(p["start_dependencies"]) | {"sqlite.M1"}
        add(p["id"], before, p["acceptance_dependencies"])
    for gate in gates:
        actors = gate["participants"].split(",")
        if gate["id"] == "F31":
            # RP17 exercises the real read model in a separate joint consumer.
            add("F31", {m + ".M3" for m in actors} | {"PK.Data.Projection"}, {m + ".M4" for m in actors})
        elif gate["id"] == "F39":
            # Compare independent asset inventories. Never install management in a Worker.
            add("F39", {"management.M3", "PK.Cloudflare.Runtime"}, {"management.M4"})
        elif gate["owner"] == "ci":
            add(gate["id"], {"ci.M3"}, {"ci.M4"})  # Documents only.
        else:
            add(gate["id"], {m + ".M3" for m in actors}, {m + ".M4" for m in actors})
    for row in flows(gates):
        add(row["id"], row["gates"].split(","))
    for key, prereqs in finish.items():
        require(prereqs <= finish.keys(), f"Unknown dependency of {key}")
    tuple(TopologicalSorter(finish).static_order())
    return start, finish


def ready(start, finish, done):
    require(done <= finish.keys(), f"Unknown steps {done - finish.keys()}")
    for step in sorted(done):
        require(finish[step] <= done, f"Missing prerequisites for {step}: {finish[step] - done}")
    return {key: sorted(k for k in graph if k not in done and graph[k] <= done)
            for key, graph in (("can_start", start), ("can_finish", finish))}


def invalidated(finish, failed):
    require(failed and failed <= finish.keys(), "Unknown or empty changed steps")
    result = set(failed)
    for step in TopologicalSorter(finish).static_order():
        if finish[step] & result:
            result.add(step)
    return sorted(result)


def gate_packet(key, gates, start, finish):
    spec = acceptance(gates, MODULES)
    require(key in spec, "Unknown joint gate " + key)
    gate = next(row for row in gates if row["id"] == key)
    return {**gate, **spec[key], "start": sorted(start[key]), "finish": sorted(finish[key]),
            "path": "eng/ci/tests" if key == "F27" else f"tests/framework/{key}/{spec[key]['driver']}Tests.cs",
            "scenarios": selected_flows(flows(gates), [key])}

def primary_target(scenario):
    if scenario == "E09":
        return "D"
    return "M" if scenario in {"E20", "E21", "E22"} else "N"


def scenario_packets(gates, spec):
    """Compile obligations per host, keeping build and external probes separate."""
    supported = {k: set(v["targets"].split(",")) for k, v in spec.items()}
    require(all(ts <= {"M", "A", "N", "R", "B", "C", "D"} for ts in supported.values()), "Unknown target")
    result = {}
    for row in flows(gates):
        key, steps = row["id"], row["gates"].split(",")
        tools = {"F35"} if key in {"E12", "E18"} else {"F39"} if key == "E26" else set()
        require(tools <= set(steps), "Missing offline input for " + key)
        runtime = [step for step in steps if step != "F08" and step not in tools]
        required = (primary_target(key),)
        if key in {"E01", "E07", "E15"}:
            require({"F07", "F08"} <= set(steps) and (key != "E07" or "F26" in steps), "Incomplete compiler migration")
        else:
            require("F08" not in steps, "F08 belongs to E01, E07 and E15")
        targets = set.intersection(*(supported[s] for s in runtime))
        require(set(required) <= targets, key + " has no complete target matrix")
        additional = [s + "@" + col for s in steps for col in ("R", "M", "B", "C")
                      if (s == "F08" and col in ("R", "M")) or
                      (s in {"F07", "F29"} and col == "R") or
                      (s in {"F25", "F29"} and col == "M") or
                      (col in {"B", "C"} and col in supported[s])]
        # Cloud records always point at an actual local Worker proof, even in a managed comparison.
        additional.extend(s + "@N" for s in steps if "C" in supported[s])
        additional.extend(step + "@" + col for step in steps if step in tools for col in ("M", "A"))
        if primary_target(key) == "M":
            additional.extend(s + "@" + col for s in steps for col in ("M", "A"))
        if key in {"E02", "E11", "E12", "E14", "E18"}:
            additional.extend(["F09@M", "F17@M"])  # Local SQLite, before the Worker comparison.
        for entry in additional:
            gate, target = entry.split("@")
            require(target in supported[gate], key + " missing " + entry)
        # Application runs exercise the real composition, independently of each gate.
        if key in {"E23", "E24", "E25", "E26"}:
            additional.extend((key + "@N", key + "@C"))
        if key == "E26":
            additional.extend(("E26.cost@M", "E26.margin@M"))
        result[key] = {**row,
                       "runs": {t: list(dict.fromkeys([s + "@" + t for s in runtime] + additional))
                                for t in ("M", "A", "N", "D") if t in targets}}
    return result


def missing_proofs(packet, target, passed):
    require(target in packet["runs"], "Unsupported target")
    expected = packet["runs"][target]
    require(passed <= set(expected), "Unexpected target or gate")
    return [k for k in expected if k not in passed]


def check_evidence(packet, target, manifest, design_pin):
    """Check provenance fields and completeness, without certifying the underlying artifacts."""
    keys(manifest, "scenario target build proofs")
    require(manifest["scenario"] == packet["id"] and manifest["target"] == target, "Wrong scenario or target")
    build = manifest["build"]
    keys(build, "product plan design input toolchains")
    require(build["design"] == design_pin, "Mismatched Design")
    require(target != "D" or build["product"] == build["plan"], "Unexpected product for documents")
    for field, digest in build.items():
        size = 40 if field in {"product", "plan", "design"} else 64
        require(isinstance(digest, str) and re.fullmatch("[0-9a-f]{%d}" % size, digest), field)
    proofs = manifest["proofs"]
    require(isinstance(proofs, list), "Expected proof rows")
    names = []
    for row in proofs:
        require(isinstance(row, dict) and isinstance(row.get("id"), str), "Missing proof ID")
        cloud = row["id"].endswith("@C")
        keys(row, "id lane build status evidence" + (" sourceLane sourceEvidence" if cloud else ""))
        if cloud:
            require(row["sourceLane"] == "N", "Cloud source must be a local Worker")
        require(row["build"] == build and row["lane"] == target, "Foreign build or lane")
        require(row["status"] == "passed", "Missing successful evidence")
        require(isinstance(row["evidence"], str) and re.fullmatch("[0-9a-f]{64}", row["evidence"]),
                "Evidence digest")
        names.append(row["id"])
    missing = missing_proofs(packet, target, distinct(names, "evidence IDs"))
    require(not missing, f"Missing evidence {missing}")
    indexed = {r["id"]: r["evidence"] for r in proofs}
    for name, digest in indexed.items():
        if name.startswith("E"):
            require(sum(other == digest for other in indexed.values()) == 1,
                    "Reused application evidence " + name)
    for row in proofs:
        if row["id"].endswith("@C"):
            local = indexed.get(row["id"][:-1] + "N")
            require(local and row["sourceEvidence"] == local and row["evidence"] != local,
                    "Missing, unrelated or reused Worker evidence")


def verify(modules=MODULES):
    validate_lock(load(LOCK))
    data = read_catalog()
    start, finish = schedule(data, load(SQ)["nodes"])
    scenario_packets(data[2], acceptance(data[2], modules))
    require(len(start) == 5 * len(MODULES) + 27 + len(flows(data[2])) + len(data[0]), "Incomplete schedule")
    print(f"Verified {len(start)} steps including SQ packets and cross-module gates")
    return start, finish


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design", type=Path)
    parser.add_argument("--pin", help="Refresh the lock from this exact Design revision after review")
    parser.add_argument("--ready", nargs="*", help="Already accepted steps, including prerequisites")
    parser.add_argument("--waves", action="store_true", help="Simulate earliest acceptance groups")
    parser.add_argument("--requirement", choices=sorted(MODULES), help="Customer need, outcome and evidence")
    parser.add_argument("--experience", choices=sorted(MODULES), help="Starter, slice and application proof")
    parser.add_argument("--module", choices=sorted(MODULES))
    parser.add_argument("--package", nargs="+", help="Independent project tests and all prerequisites")
    parser.add_argument("--gate", help="Show the assigned consumer, cases, targets and negative control")
    parser.add_argument("--scenario", help="Show target-specific gates and independent proofs")
    parser.add_argument("--target", help="Select one scenario target")
    evidence = parser.add_mutually_exclusive_group()
    evidence.add_argument("--passed", nargs="*", help="Check a proposed list of passed gate@target identifiers")
    evidence.add_argument("--evidence", type=Path, help="Check a scenario proof manifest including build identity")

    parser.add_argument("--invalidate", nargs="+", help="Trace a failed milestone through all dependent acceptances")
    args = parser.parse_args()
    if ((args.passed is not None or args.evidence) and not args.target) or (args.target and not args.scenario):
        parser.error("--passed/--evidence need --target and --target needs --scenario")
    if args.pin:
        if not re.fullmatch("[0-9a-f]{40}", args.pin):
            parser.error("--pin requires a full lowercase commit SHA")
        if not args.design:
            parser.error("--pin requires --design")
        lock = lock_data(args.design, args.pin)
        validate_lock(lock)
        LOCK.write_text(json.dumps(lock, indent=2) + "\n")
    start, finish = verify()
    if args.design:
        current = load(LOCK)
        require(lock_data(args.design, current["commit"]) == current, "Wrong Design objects")
        print("Verified Design framework", current["commit"])
    if args.gate:
        print(json.dumps(gate_packet(args.gate, read_catalog()[2], start, finish), indent=2, ensure_ascii=False))
    if args.scenario:
        gates = read_catalog()[2]
        packets = scenario_packets(gates, acceptance(gates, MODULES))
        if args.scenario not in packets:
            parser.error("Unknown scenario")
        packet = packets[args.scenario]
        if args.target:
            if args.evidence:
                check_evidence(packet, args.target, load(args.evidence), load(LOCK)["commit"])
            missing = missing_proofs(packet, args.target, distinct(args.passed or [], "passed proofs"))
            if args.passed is not None and missing:
                parser.error("Missing: " + ", ".join(missing))
            packet = {**packet, "runs": {args.target: packet["runs"][args.target]}}
        print(json.dumps(packet, indent=2, ensure_ascii=False))
    if args.invalidate:
        print("Reopen:", *invalidated(finish, distinct(args.invalidate, "changed steps")))
    if args.ready is not None:
        print(json.dumps(ready(start, finish, distinct(args.ready, "accepted steps")), indent=2))
    if args.waves:
        done = set()
        wave = 0
        while len(done) < len(finish):
            current = ready(start, finish, done)["can_finish"]
            require(current, "Unreachable step")
            wave += 1
            print(f"{wave:02}", *current)
            done.update(current)
    if args.requirement:
        gates = read_catalog()[2]
        spec = acceptance(gates, {args.requirement})
        row = requirements(gates, {args.requirement}, spec)[args.requirement]
        packet = scenario_packets(gates, spec)[row["scenario"]]
        print(json.dumps({**row, "driver": spec[row["gate"]]["driver"],
                          "proofs": packet["runs"][primary_target(row["scenario"])]},
                         indent=2, ensure_ascii=False))
    if args.experience:
        gates = read_catalog()[2]
        print(json.dumps(experience(gates, acceptance(gates, {args.experience}))[args.experience],
                         indent=2, ensure_ascii=False))
    if args.package:
        from boundaries import selection
        chosen = selection(distinct(args.package, "projects"), read_catalog())
        prerequisites = {"PK." + p for p in chosen["included"]}
        for key in reversed(tuple(TopologicalSorter(finish).static_order())):
            if key in prerequisites:
                prerequisites.update(finish[key])
        chosen["steps"] = {k: {"start": sorted(start[k]), "finish": sorted(finish[k])}
                           for k in sorted(prerequisites)}
        print(json.dumps(chosen, indent=2))

    if args.module:
        m = args.module
        print(f"https://github.com/NeuSharp/Design/blob/{load(LOCK)['commit']}/{ROOT}/{m}.md")
        print(ROOT / (m + ".md"))
        for stage in STAGES:
            key = m + "." + stage
            print(key, "start:", *sorted(start[key]), "additional acceptance:", *sorted(finish[key]-start[key]))

        gates = read_catalog()[2]
        selected = [g["id"] for g in gates if m in g["participants"].split(",")]
        print("Gates:", *selected)
        print("Scenarios:", *selected_flows(flows(gates), selected))
