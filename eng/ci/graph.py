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

from checks import check_links, distinct, keys, load, require

ROOT = Path("docs/sqlite")
GRAPH = ROOT / "implementation-graph.json"
INPUTS = ROOT / "design-inputs.json"
HANDOFF = Path("ledger/evidence/sqlite/handoff.md")
SUITES = {"oracle", "surface", "wrangler", "consumer"}
INVENTORY = "27665fa8363f4b40181abfdf62f7fa98f713070b5f44c3415c5052d5dca735aa"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def bindings(data):
    keys(data, "schema_version repository branch state commit contracts catalogs files features")
    require(data["schema_version"] == 1 and data["repository"] == "NeuSharp/Design"
            and data["branch"] == "sqlite" and data["state"] in {"candidate", "integrated"}
            and re.fullmatch("[a-f0-9]{40}", data["commit"]), "Design binding")
    contracts = data["contracts"]
    ids = distinct([s["id"] for s in contracts], "contract IDs")
    require(len(ids) == 13, "Contract count")
    for s in contracts:
        keys(s, "id revision path sha256")
        require(type(s["revision"]) is int and s["revision"] > 0, s)
    for c in data["catalogs"]:
        keys(c, "path rows sha256")
    require({c["path"]: c["rows"] for c in data["catalogs"]} == {
        "docs/sqlite/surface/api.tsv": 25679, "docs/sqlite/contracts/features.tsv": 91}, "Catalogs")
    for item in data["files"]:
        keys(item, "path sha256")
    require({s["path"] for s in data["files"]} == {
        "docs/sqlite/contracts/index.json", "docs/sqlite/README.md", "eng/surface/inventory.py"}, "Files")
    files = contracts + data["catalogs"] + data["files"]
    distinct([s["path"] for s in files], "input paths")
    for s in files:
        require(re.fullmatch("[a-zA-Z0-9_./-]+", s["path"]) and ".." not in s["path"]
                and not s["path"].startswith("/") and re.fullmatch("[a-f0-9]{64}", s["sha256"]), s)
        if s["path"].endswith("api.tsv"):
            require(s["sha256"] == INVENTORY, "jOOQ census digest")
    require(len(data["features"]) == 91, "Feature count")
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
    require(index["catalogs"] == inputs["catalogs"], "Catalog drift")
    rows = csv.DictReader(io.StringIO(read("docs/sqlite/contracts/features.tsv").decode()), delimiter="\t")
    require({r["id"]: [r["contract"], r["packet"]] for r in rows} == inputs["features"], "Feature drift")
    if inputs["state"] == "integrated":
        subprocess.run(["git", "-C", directory, "merge-base", "--is-ancestor", pin, "origin/sqlite"],
                       check=True)
    print(f"Verified {inputs['state']} Design objects at {pin}")


def check_scopes(nodes):
    owners = {}
    for task, node in nodes.items():
        scopes = distinct(node["write_scopes"], task)
        require(scopes, f"{task} empty write set")
        for path in scopes:
            key = path.rstrip("/").casefold()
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


def check_packet(n, inputs, contracts, vectors):
    uid = n["id"]
    keys(n, "id title packet start_dependencies acceptance_dependencies contracts features vectors "
            "write_scopes validation command")
    require(re.fullmatch("SQ-[A-Z][A-Z0-9]*", uid) and n["packet"] == f"{ROOT}/tasks/{uid}.md", uid)
    refs = distinct(n["contracts"], uid)
    require(refs and refs <= contracts.keys(), f"{uid} unknown contract")
    expected = {f for f, (contract, task) in inputs["features"].items() if task == uid}
    require(distinct(n["features"], uid) == expected and
            all(inputs["features"][f][0] in refs for f in expected), f"{uid} feature coverage")
    require(distinct(n["vectors"], uid) == {v["id"] for v in vectors if v["feature"] in expected},
            f"{uid} control coverage")
    require(n["validation"] and distinct(n["validation"], uid) <= SUITES, f"{uid} acceptance")
    require(re.fullmatch(r"python3 eng/sqlite/verify.py --suite [a-z0-9]+( --mode inventory)?", n["command"]),
            uid)
    suite = {"SQ-DIFF": "differential", "SQ-WORKER": "wrangler",
             "SQ-SURFACE": "surface --mode inventory"}.get(uid, uid[3:].lower())
    require(n["command"] == f"python3 eng/sqlite/verify.py --suite {suite}", f"{uid} suite")
    doc = Path(n["packet"]).read_text()
    lines = doc.splitlines()
    require(lines[0] == f"# {uid} · {n['title']}" and n["command"] in lines, uid)
    for heading, field in [("Start dependencies", "start_dependencies"),
                           ("Additional acceptance dependencies", "acceptance_dependencies")]:
        require(f"{heading} `{', '.join(n[field]) or 'none'}`" in lines, f"{uid} {heading}")
    pin = inputs["commit"]
    require(f"Design commit `{pin}`" in lines, f"{uid} wrong pin")
    links = [f"- [{k} revision {contracts[k]['revision']}](https://github.com/NeuSharp/Design/"
             f"blob/{pin}/{contracts[k]['path']})" for k in n["contracts"]]
    require([s for s in lines if s.startswith("- [")] == links, f"{uid} input links")
    require([s for s in lines if s.startswith("- `")] == [f"- `{s}`" for s in n["write_scopes"]],
            f"{uid} scopes")
    require(re.findall(r"\| `([a-z0-9-]+)` \|", doc) == n["features"], f"{uid} behavior table")
    if n["vectors"]:
        require(f"`{', '.join(n['vectors'])}`" in doc, f"{uid} control list")
    require(all(f"(../acceptance/{s}.md)" in doc for s in n["validation"]), uid)
    require("## Implementation sequence" in lines and "## Exit" in lines and
            all(any(l.startswith(f"{i}. ") and len(l) > 60 for l in lines) for i in range(1, 4)),
            f"{uid} missing instructions")


def validate(graph, inputs):
    keys(graph, "schema_version implementation_authorized product design_commit inputs_sha256 nodes")
    require(graph["schema_version"] == 1 and graph["implementation_authorized"] is False and
            graph["product"] == {"repository": "NeuSharp/Kx",
                                 "reviewed_commit": "d047eb8404c27e295b2c7e400b0ce8f1f969757d"}, "Phase drift")
    require(graph["inputs_sha256"] == digest(INPUTS) and graph["design_commit"] == inputs["commit"],
            "Input pin drift")
    contracts = bindings(inputs)
    nodes = {n["id"]: n for n in graph["nodes"]}
    require(len(nodes) == len(graph["nodes"]) == 26 and "SQ-ACCEPT" in nodes, "Packet roster")
    parents = dependencies(nodes)
    check_scopes(nodes)
    require({str(p) for p in (ROOT / "tasks").glob("*.md")} == {n["packet"] for n in nodes.values()},
            "Packet file set")
    require(all(k in contracts and t in nodes for k, t in inputs["features"].values()), "Feature owner")
    vector_path = ROOT / "acceptance/vectors.json"
    vectors = load(vector_path)["cases"]
    require(all(v["feature"] in inputs["features"] for v in vectors), "Unknown vector feature")
    require(digest(vector_path) in (ROOT / "research/wrangler-probe.md").read_text(),
            "Wrangler replay requires requalification")
    nav = (ROOT / "README.md").read_text()
    for n in nodes.values():
        check_packet(n, inputs, contracts, vectors)
        cols = [f"[{n['id']}](tasks/{n['id']}.md)", n["title"],
                ", ".join(n["start_dependencies"]) or "none",
                ", ".join(n["acceptance_dependencies"]) or "none"]
        require("| " + " | ".join(cols) + " |" in nav, f"{n['id']} navigation drift")
    require({c for n in nodes.values() for c in n["contracts"]} == contracts.keys(), "Unused contract")
    require(inputs["commit"] in HANDOFF.read_text(), "Stale handoff")
    print(f"Verified {len(nodes)} packets, {len(inputs['features'])} features, {len(vectors)} controls")
    return nodes, parents


def ready(nodes, parents, done):
    require(done <= nodes.keys(), f"Unknown IDs {done - nodes.keys()}")
    require(all(parents[t] <= done for t in done), "Completed tasks must include their prerequisites")
    return ([t for t, n in nodes.items() if t not in done and set(n["start_dependencies"]) <= done],
            [t for t in nodes if t not in done and parents[t] <= done])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design", type=Path, help="Verify the exact pinned objects in a Design clone")
    parser.add_argument("--ready", nargs="*", metavar="ACCEPTED", help="List dependency-ready packets")
    args = parser.parse_args()
    inputs = load(INPUTS)
    nodes, parents = validate(load(GRAPH), inputs)
    check_links()
    if args.design:
        cross_check(args.design, inputs)
    if args.ready is not None:
        start, complete = ready(nodes, parents, set(args.ready))
        print("Can start:", *start)
        print("All input dependencies satisfied:", *complete)
