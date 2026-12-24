"""Preflight a set of parallel starts against externally verified acceptance records."""
import argparse
from pathlib import Path
import re

import graph
from checks import distinct, keys, load, require


def accepted(state, design):
    keys(state, "design accepted")
    require(state["design"] == design, "Acceptance ledger belongs to another Design revision")
    rows = state["accepted"]
    require(isinstance(rows, list), "Expected an accepted array")
    for row in rows:
        keys(row, "id commit pr run evidence")
        for key in ("pr", "run"):
            require(type(row[key]) is int and row[key] > 0, f"Expected a positive {key} number")
        for key, length in (("commit", 40), ("evidence", 64)):
            value = row[key]
            require(isinstance(value, str) and re.fullmatch(r"[0-9a-f]{%d}" % length, value)
                    and value != "0" * length, f"Invalid {key} digest")
    return distinct([row["id"] for row in rows], "accepted tasks")


def preflight(nodes, parents, done, requested):
    batch = distinct(requested, "requested tasks")
    require(batch and batch <= nodes.keys(), f"Unknown or empty request {sorted(batch - nodes.keys())}")
    require(not done & batch, f"Already accepted {sorted(done & batch)}")
    start, complete = graph.ready(nodes, parents, done)
    missing = {t: sorted(set(nodes[t]["start_dependencies"]) - done) for t in requested if t not in start}
    require(not missing, f"Missing accepted start dependencies {missing}")
    return [(t, [] if t in complete else sorted(parents[t] - done)) for t in requested]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, help="Verified JSON ledger. Omit only for an empty ledger.")
    parser.add_argument("--packet", action="append", required=True, help="Repeat for each requested start")
    args = parser.parse_args()
    try:
        inputs = load(graph.INPUTS)
        nodes, parents = graph.validate(load(graph.GRAPH), inputs)
        done = accepted(load(args.state), inputs["commit"]) if args.state is not None else set()
        results = preflight(nodes, parents, done, args.packet)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print("Dependency check only. Verify commits, reports and authorization separately.")
    for task, missing in results:
        print(task, "can start |", "acceptance still needs " + ", ".join(missing)
              if missing else "all input dependencies satisfied")
