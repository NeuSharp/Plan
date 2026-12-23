"""Compose independent framework milestones, frozen SQ packets and integration gates."""
import argparse
from graphlib import TopologicalSorter
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

from checks import distinct, keys, load, require
from framework import MODULES, ROOT, acceptance, flows, read_catalog, selected_flows

LOCK = ROOT / "design.lock.json"
SQ = Path("docs/sqlite/implementation-graph.json")
STAGES = ["M1", "M2", "M3", "M4"]


def lock_data(directory, revision):
    def git(*args):
        return subprocess.check_output(["git", "-C", directory, *args])

    commit = git("rev-parse", "--verify", "--end-of-options", revision + "^{commit}").decode().strip()
    files = git("ls-tree", "-r", "--name-only", commit, "--", str(ROOT)).decode().splitlines()
    return {"repository": "NeuSharp/Design", "commit": commit, "files": {
        Path(f).name: sha256(git("show", f"{commit}:{f}")).hexdigest() for f in files}}


def validate_lock(lock):
    keys(lock, "repository commit files")
    require(isinstance(lock["files"], dict), "Design lock file map")
    require(lock["repository"] == "NeuSharp/Design" and re.fullmatch("[0-9a-f]{40}", lock["commit"]),
            "Invalid design pin")
    expected = {f"{m}.md" for m in MODULES} | {"README.md", "packages.tsv", "gates.tsv", "flows.tsv"}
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

    for module in sorted(MODULES):
        direct, bridges = set(), set()
        for name, row in packages.items():
            if row["module"] != module:
                continue
            targets = direct if row["role"] in {"portable", "testing", "service"} else bridges
            targets.update(packages[r]["module"] for r in refs[name])
        direct.discard(module)
        bridges -= direct | {module}
        if module == "cloudflare":
            direct.remove("sqlite")  # Only ports and bridge are required, never the SQL release.
        add(module + ".M1", [])
        implementation = {d + ".M2" for d in direct}
        if module == "cloudflare":
            implementation.add("SQ-PORTS")
        if module == "sqlite":
            implementation.update({"SQ-PORTS", "SQ-CORE"})
        if module in {"aop", "serialization", "configuration", "validation", "security", "cache", "http", "rpc", "signalr",
                      "messaging", "execution", "integration", "ai", "harness"}:
            implementation.add("generators.M2")
        if module in {"resilience", "reliability"}:
            implementation.add("analyzers.M2")
        add(module + ".M2", {module + ".M1"} | {d + ".M1" for d in direct}, implementation)
        integration = {module + ".M2"} | {d + ".M2" for d in direct | bridges}
        if module == "cloudflare":
            integration.add("SQ-BRIDGE")
        if module == "sqlite":
            integration.update({"SQ-LOCAL", "SQ-D1", "SQ-DO"})
        if module == "reliability":
            integration.add("SQ-TX")
        if module == "rpc":
            integration.add("http.M3")  # Http.Sse is a bridge assembled in M3.
        add(module + ".M3", integration)
        release = {d + ".M4" for d in direct | bridges}
        if module == "sqlite":
            release.add("SQ-ACCEPT")
        if module == "cloudflare":
            release.add("SQ-PORTS")
        add(module + ".M4", [module + ".M3"], release)
    # Keep SQ start and acceptance dependencies distinct (especially SQ-CI vs SQ-BUILD).
    for p in packets:
        before = set(p["start_dependencies"]) | {"sqlite.M1"}
        add(p["id"], before, p["acceptance_dependencies"])
    for gate in gates:
        actors = gate["participants"].split(",")
        if gate["owner"] == "ci":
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

def verify():
    validate_lock(load(LOCK))
    start, finish = schedule(read_catalog(), load(SQ)["nodes"])
    require(len(start) == 5 * len(MODULES) + 27 + 9, "Incomplete schedule")
    print(f"Verified {len(start)} steps including SQ packets and cross-module gates")
    return start, finish


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design", type=Path)
    parser.add_argument("--pin", help="Refresh the lock from this exact Design revision after review")
    parser.add_argument("--ready", nargs="*", help="Already accepted steps, including prerequisites")
    parser.add_argument("--waves", action="store_true", help="Simulate earliest acceptance groups")
    parser.add_argument("--module", choices=sorted(MODULES))
    parser.add_argument("--gate", help="Show the assigned consumer, cases, targets and negative control")
    parser.add_argument("--invalidate", nargs="+", help="Trace a failed milestone through all dependent acceptances")
    args = parser.parse_args()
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
