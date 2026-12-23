"""Read-only product trace and delivery evidence checks for the documentation repository."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

from checks import keys, load, require
from framework import MODULES, acceptance, read_catalog, requirements
from schedule import LOCK, check_evidence, scenario_packets, validate_lock


def catalog():
    gates = read_catalog()[2]
    spec = acceptance(gates, MODULES)
    rows = requirements(gates, MODULES, spec)
    packets = scenario_packets(gates, spec)
    return {r["requirement"]: r for r in rows.values()}, packets


def obligations(records):
    result = []
    rows, packets = records
    for row in rows.values():
        packet = packets[row["scenario"]]
        target = "D" if row["scenario"] == "E09" else "N"
        result.append({**row, "target": target, "proofs": packet["runs"][target]})
    return result


def validate(records, folder, plan, design, product):
    """One reviewed product build. The scenario input varies, tools and revisions must agree."""
    require(re.fullmatch(r"[0-9a-f]{40}", product), "Expected a product commit")
    rows, packets = records
    files = {k + ".json" for k in set(packets) | set(rows)}
    require({path.name for path in folder.iterdir()} == files | {"artifacts"}, "Missing or extra records")
    artifacts = folder / "artifacts"
    require(artifacts.is_dir() and not artifacts.is_symlink(), "Missing evidence directory")
    builds = {}
    verified = set()
    toolchain = None

    def read(name):
        path = folder / (name + ".json")
        require(path.is_file() and not path.is_symlink(), "Expected evidence file " + name)
        return load(path)

    def verify_bytes(digest):
        require(isinstance(digest, str) and re.fullmatch("[a-f0-9]{64}", digest), "Invalid artifact digest")
        if digest in verified:
            return
        source = artifacts / digest
        require(source.is_file() and not source.is_symlink() and source.stat().st_size > 0, "Missing artifact")
        with source.open("rb") as stream:
            value = sha256()
            for block in iter(lambda: stream.read(65536), b""):
                value.update(block)
        require(value.hexdigest() == digest, "Artifact content mismatch")
        verified.add(digest)

    for scenario, packet in packets.items():
        target = "D" if scenario == "E09" else "N"
        doc = read(scenario)
        check_evidence(packet, target, doc, design)
        build = doc["build"]
        require(build["plan"] == plan and build["product"] == (plan if target == "D" else product),
                "Different candidate")
        if target != "D":
            toolchain = toolchain or build["toolchains"]
            require(toolchain == build["toolchains"], "Mixed toolchain manifests")
        verify_bytes(build["input"])
        verify_bytes(build["toolchains"])
        for proof in doc["proofs"]:
            verify_bytes(proof["evidence"])
        builds[scenario] = build
    for key, row in rows.items():
        scenario = row["scenario"]
        item = read(key)
        keys(item, "requirement module case gate scenario build observations")
        require(all(item[k] == row[k] for k in ("requirement", "module", "case", "gate", "scenario")),
                "Wrong requirement " + key)
        require(item["build"] == builds[scenario], "Different scenario build " + key)
        observations = item["observations"]
        keys(observations, "normal fault recovery")
        seen = set()
        for stage in ("normal", "fault", "recovery"):
            sample = observations[stage]
            keys(sample, "status evidence")
            require(sample["status"] == ("detected" if stage == "fault" else "passed"), "Unmet " + key + " " + stage)
            verify_bytes(sample["evidence"])
            seen.add(sample["evidence"])
        require(len(seen) == 3, "Reused observation " + key)
    return len(rows), len(builds), len(verified)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path)
    parser.add_argument("--product", help="Full candidate product commit")
    args = parser.parse_args()
    if bool(args.evidence) != bool(args.product):
        parser.error("--evidence and --product must be specified together")
    lock = load(LOCK)
    validate_lock(lock)
    records = catalog()
    if not args.evidence:
        print(json.dumps({"requirements": obligations(records), "scenarios": {
            key: packet["runs"]["D" if key == "E09" else "N"] for key, packet in records[1].items()
        }}, ensure_ascii=False, indent=2))
        return
    require(not subprocess.check_output(["git", "status", "--porcelain", "--", "docs", "eng/ci"]),
            "Use a committed Plan revision")
    plan = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    counts = validate(records, args.evidence, plan, lock["commit"], args.product)
    print("Verified evidence files for %d requirements, %d scenarios, %d artifacts. Review still required." % counts)


if __name__ == "__main__":
    main()
