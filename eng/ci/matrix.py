"""Validate local reference evidence and print a packet from the exact Design Git objects."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from pathlib import Path
import statistics
import subprocess

from checks import distinct, keys, load, require

ROOT = Path("docs/sqlite")
REF = ROOT / "research"
TABLE = ROOT / "acceptance/local-matrix.tsv"
HOSTS = ("local", "d1", "do")
FILES = {
    "call-controls": "bb8f43abbfd028675ae26d03e971b03324937cb1500d0149e00c0823520a5d5d",
    "binding-cases": "a79e5f589588761228a96d2026a81ce909858815ffd3622a1807d4992d2fa40f",
    "costs": "83cf3711c2a07754bbf447927bf614e7dbbd694a124976768327a3fa63b7f8a5",
    "edge-hosts": "66e18ac79b2488ca15afefe69248d844b470cb7b27c0ee90d0c0d5212748f820",
}


def calls(doc, owners):
    require(doc["schema"] == 1 and doc["baseline"] == "jOOQ OSS 3.21.10", "Java baseline")
    require(set(doc["queues"]) == set(owners), "Unassigned Java projection")
    for field, total in (("projections", 257588), ("changedDescriptor", 17279),
                         ("hiddenAbsent", 35), ("inherited", 232568)):
        require(sum(row[field] for row in doc["queues"].values()) == total, field)
    require(len(doc["shadowed"]) == 35 and len(doc["overlaps"]) == 92 and
            all(r["selected"] in r["candidates"] for r in doc["overlaps"]), "Receiver resolution")
    require(len(distinct([r["key"] for r in doc["calls"]], "calls")) == 105, "Compiled calls")
    examples = doc["manual"]
    require(len(distinct([r["key"] for r in examples], "examples")) == 695, "Guide examples")
    require(Counter(r["stage"] for r in examples) ==
            {"rendered": 599, "render-error": 1, "compile-error": 95}, "Manual stages")
    require(len({k for r in examples for k in r["ids"]}) == 628, "Invoked symbols")
    for name, counts in (("guide", (365, 17, 8)), ("oss", (392, 195, 12))):
        require(Counter(r[name]["outcome"] for r in examples if name in r) ==
                dict(zip(("RRR", "EEE", "REE"), counts)), f"{name} execution outcomes")


def timings(items):
    require(len(distinct([r["id"] for r in items], "costs")) == 52, "Missing HTTP shape")
    for row in items:
        keys(row, "id ns p50_ms p95_ms")
        runs = row["ns"]
        require(len(runs) == 2 and all(len(run) == 50 for run in runs), "HTTP sample count")
        values = sorted(runs[0] + runs[1])
        require(all(type(n) is int and n > 0 for n in values), "Invalid timing")
        require(statistics.median(values) / 1e6 == row["p50_ms"] and values[94] / 1e6 == row["p95_ms"],
                f"Percentiles {row['id']}")


def raw_cases(items):
    require(len(distinct([r["id"] for r in items], "direct controls")) == 81, "Binding cases")
    counts = Counter()
    for row in items:
        keys(row, "id feature sql params expected setup labels group observed")
        keys(row["observed"], "local d1 do")
        require(all(isinstance(v, str) and v for v in row["observed"].values()), "Missing observation")
        counts[tuple(h for h in HOSTS if row["observed"][h] == "match")] += 1
    require(counts == {HOSTS: 69, ("local",): 10, (): 2}, "Binding outcomes")


def host_steps(doc, cases):
    keys(doc, "schema_version source_sha256 controls cases")
    original = ROOT / "acceptance/edge-cases.json"
    require(doc["schema_version"] == 1 and doc["source_sha256"] ==
            sha256(original.read_bytes()).hexdigest(), "Stale state replay")
    require(len(distinct([r["sql"] for r in doc["controls"]], "control SQL")) == 11
            and all(r["d1"] == r["do"] == "denied" for r in doc["controls"]), "Transaction controls")
    require([r["id"] for r in doc["cases"]] == [r["id"] for r in cases], "State replay IDs")
    for host, count in (("d1", 42), ("do", 38)):
        total = 0
        for item, case in zip(doc["cases"], cases):
            evidence = item[host]
            require(len(evidence["steps"]) == len(case["steps"]), f"{host} step count {item['id']}")
            require("run" in evidence["traces"], "Missing primary state run")
            for trace in evidence["traces"].values():
                require("got" in trace and "read" in trace, "Missing separate readback")
                total += 1
        require(total == count, f"{host} state variants")


def matrix(rows, inputs, controls, bindings):
    indexed = []
    for source in (controls, bindings):
        by_feature = defaultdict(list)
        for case in source:
            require(case["feature"] in inputs["features"], "Unknown reference feature")
            by_feature[case["feature"]].append(case["id"])
        indexed.append(by_feature)
    ids = distinct([r["id"] for r in rows], "feature matrix")
    require(ids == set(inputs["features"]), "Feature set")
    for row in rows:
        keys(row, "id packet local d1 do witness plan bindings")
        key = row["id"]
        require(row["packet"] == inputs["features"][key][1], f"Matrix owner {key}")
        require(row["witness"] in {"compile", "trace", "generate", "lease", "service", "schema",
                                   "state", "query"}, f"Witness {key}")
        for field, mapping in zip(("plan", "bindings"), indexed):
            require(row[field] == (",".join(mapping.get(key, [])) or "-"), f"{key} {field} references")
    require(Counter(r[h] for h in HOSTS for r in rows) == dict(N=68, R=72, A=118, P=64, X=29),
            "Host coverage")
    require(len(ids - (indexed[0].keys() | indexed[1].keys())) == 34, "Additional witness roster")


def inspect_packet(directory, packet, inputs, rows, nodes):
    require(packet in nodes, f"Unknown packet {packet}")
    pin = inputs["commit"]

    def catalog(name):
        path = f"docs/sqlite/contracts/{name}.tsv"
        data = subprocess.check_output(["git", "-C", directory, "show", f"{pin}:{path}"])
        digest = next(c["sha256"] for c in inputs["catalogs"] if c["path"] == path)
        require(sha256(data).hexdigest() == digest, f"Catalog drift {name}")
        return list(csv.DictReader(data.decode().splitlines(), delimiter="\t", quoting=csv.QUOTE_NONE))

    features = {r["id"]: r for r in catalog("features")}
    experiments = {r["id"]: r for r in catalog("experiments")}
    decisions = {(r["feature"], r["host"]): r for r in catalog("qualifications")}
    selected = {r["id"]: r for r in rows if r["packet"] == packet}
    node = nodes[packet]
    require(set(selected) == set(node["features"]), f"{packet} feature ownership")
    print(f"{packet}  {node['packet']}  Design {pin}")
    for item in catalog("upgrades"):
        if item["packet"] == packet:
            print(f"\n{item['id']}  Host boundary")
            print("  Baseline:", item["baseline"])
            print("  Fault:", item["fault"])
            print("  Only on a future host change:", item["replacement"])
    for key in node["features"] or [packet]:
        exp = experiments[key]
        require(exp["packet"] == packet, f"Wrong comparison owner {key}")
        print(f"\n{key}\n  Compare: {exp['comparison']}\n  Require: {exp['acceptance']}\n  {exp['source']}")
        if key in selected:
            row = selected[key]
            print(f"  Witness: {row['witness']}  Plan: {row['plan']}  Bindings: {row['bindings']}")
            print("  Required:", features[key]["required_check"])
            for host in HOSTS:
                policy = row[host]
                require(policy == features[key][host], f"Policy drift {key} {host}")
                print(f"  {host}: {policy}")
                if policy == "P":
                    rule = decisions[(key, host)]
                    for field in ("fixture", "positive", "negative", "stage", "assertion"):
                        print(f"    {field}: {rule[field]}")
    print("\nKx exit after the suite is implemented:", node["command"])


def validate():
    inputs = load(ROOT / "design-inputs.json")
    nodes = {n["id"]: n for n in load(ROOT / "implementation-graph.json")["nodes"]}
    for name, digest in FILES.items():
        require(sha256((REF / f"{name}.json").read_bytes()).hexdigest() == digest,
                f"Requalify changed observation {name}")
    calls(load(REF / "call-controls.json"), inputs["review"])
    timings(load(REF / "costs.json")["cases"])
    edges = load(ROOT / "acceptance/edge-cases.json")["cases"]
    host_steps(load(REF / "edge-hosts.json"), edges)
    controls = load(ROOT / "acceptance/vectors.json")["cases"] + edges
    bindings = load(REF / "binding-cases.json")["cases"]
    raw_cases(bindings)
    rows = list(csv.DictReader(TABLE.read_text().splitlines(), delimiter="\t"))
    matrix(rows, inputs, controls, bindings)
    for uid, node in nodes.items():
        text = Path(node["packet"]).read_text()
        require(f"python3 eng/ci/matrix.py --design ../Design --packet {uid}" in text.splitlines()
                and "(../acceptance/local.md)" in text, f"{uid} missing local protocol")
    print("Verified 117 families, 351 policies, 81 direct cases, 80 state variants, 695 examples and 5200 timings")
    return inputs, rows, nodes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design", type=Path)
    parser.add_argument("--packet")
    args = parser.parse_args()
    if bool(args.packet) != bool(args.design):
        parser.error("Use --packet with --design")
    data = validate()
    if args.packet:
        inspect_packet(args.design, args.packet, *data)
