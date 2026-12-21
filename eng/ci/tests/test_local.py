from pathlib import Path
import csv
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import compositions
import matrix
import run
from checks import load


class LocalReferences(unittest.TestCase):
    def test_reassigned_direct_outcome(self):
        cases = load(matrix.REF / "binding-cases.json")["cases"]
        next(c for c in cases if c["id"] == "slots-101")["observed"]["do"] = "match"
        with self.assertRaisesRegex(ValueError, "Binding outcomes"):
            matrix.raw_cases(cases)

    def test_missing_fresh_read(self):
        cases = load(matrix.ROOT / "acceptance/edge-cases.json")["cases"]
        evidence = load(matrix.REF / "edge-hosts.json")
        del evidence["cases"][0]["do"]["traces"]["run"]["read"]
        with self.assertRaisesRegex(ValueError, "separate readback"):
            matrix.host_steps(evidence, cases)

    def test_lost_latency_trial(self):
        data = load(matrix.REF / "costs.json")["cases"]
        data[0]["ns"][1].pop()
        with self.assertRaisesRegex(ValueError, "sample count"):
            matrix.timings(data)

    def test_fabricated_percentile(self):
        data = load(matrix.REF / "costs.json")["cases"]
        data[0]["p95_ms"] = 0
        with self.assertRaisesRegex(ValueError, "Percentiles"):
            matrix.timings(data)

    def test_missing_projection(self):
        data = load(matrix.REF / "call-controls.json")
        data["queues"]["SQ-API"]["projections"] -= 1
        with self.assertRaisesRegex(ValueError, "projections"):
            matrix.calls(data, load(matrix.ROOT / "design-inputs.json")["review"])

    def test_modified_composition(self):
        data = load(compositions.PATH)
        data["cases"][0]["expected"]["rows"].clear()
        with self.assertRaisesRegex(ValueError, "roster"):
            compositions.validate(data)

    def test_lost_seed(self):
        data = load(compositions.PATH)
        data["cases"].pop()
        with self.assertRaisesRegex(ValueError, "roster"):
            compositions.validate(data)

    def test_duplicate_or_wrong_reference(self):
        inputs = load(matrix.ROOT / "design-inputs.json")
        rows = list(csv.DictReader(matrix.TABLE.read_text().splitlines(), delimiter="\t"))
        controls = [r for kind in ("vectors", "edge-cases")
                    for r in load(matrix.ROOT / f"acceptance/{kind}.json")["cases"]]
        bindings = load(matrix.REF / "binding-cases.json")["cases"]
        matrix.matrix(rows, inputs, controls, bindings)
        rows[0]["bindings"] = bindings[0]["id"]
        with self.assertRaisesRegex(ValueError, "references"):
            matrix.matrix(rows, inputs, controls, bindings)
        rows[0] = rows[1]
        with self.assertRaisesRegex(ValueError, "duplicate"):
            matrix.matrix(rows, inputs, controls, bindings)

    def test_observation_routes(self):
        for name in matrix.FILES:
            self.assertIn("matrix", run.select([f"docs/sqlite/research/{name}.json"], set()))
        for path in ("docs/sqlite/research/compositions.json", "docs/sqlite/acceptance/oracle.md"):
            self.assertIn("compositions", run.select([path], set()))
