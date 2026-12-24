"""Temporary synthetic records exercise the evidence format only."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import product as pr


class Product(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = pr.catalog()

    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        (self.root / "artifacts").mkdir()
        self.records = {}

        def artifact(name):
            key = sha256(name.encode()).hexdigest()
            (self.root / "artifacts" / key).write_text(name)
            return key

        for scenario, packet in self.rows[1].items():
            lane = "D" if scenario == "E09" else "M" if scenario in {"E20", "E21", "E22"} else "N"
            build = dict(plan="1"*40, design="2"*40, product=("1" if lane == "D" else "3")*40,
                         input=artifact(scenario), toolchains=artifact("tools"))
            proofs = [dict(id=name, lane=lane, build=build, status="passed", evidence=artifact(scenario+name))
                      for name in packet["runs"][lane]]
            for proof in proofs:
                if proof["id"].endswith("@C"):
                    proof.update(sourceLane="N", sourceEvidence=artifact(scenario + proof["id"][:-1] + "N"))
            self.records[scenario] = dict(scenario=scenario, target=lane, build=build, proofs=proofs)
        for row in pr.obligations(self.rows):
            key = row["requirement"]
            build = self.records[row["scenario"]]["build"]
            self.records[key] = {k: row[k] for k in ("requirement", "module", "case", "gate", "scenario")}
            samples = {k: dict(status="detected" if k == "fault" else "passed", evidence=artifact(key+k))
                       for k in ("normal", "fault", "recovery")}
            self.records[key].update(build=build, observations=samples)

    def check(self):
        for key, item in self.records.items():
            (self.root / (key + ".json")).write_text(json.dumps(item))
        return pr.validate(self.rows, self.root, "1"*40, "2"*40, "3"*40)

    def test_trace(self):
        self.assertEqual(self.check()[:2], (42, 26))
        self.assertEqual(self.records["PRD25"]["case"], "T11")

    def test_missing_cloud_composition_despite_passing_gates(self):
        proofs = self.records["E26"]["proofs"]
        self.assertTrue({"E26@N", "E26@C", "E26.cost@M", "E26.margin@M"} <= {p["id"] for p in proofs})
        proofs.remove(next(p for p in proofs if p["id"] == "E26@C"))
        with self.assertRaisesRegex(ValueError, "Missing evidence"):
            self.check()

    def test_gate_cannot_stand_in_for_an_application(self):
        proofs = {p["id"]: p for p in self.records["E23"]["proofs"]}
        proofs["E23@C"]["evidence"] = proofs["F40@C"]["evidence"]
        with self.assertRaisesRegex(ValueError, "Reused application evidence"):
            self.check()

    def test_cost_cannot_replace_margin_review(self):
        proofs = {p["id"]: p for p in self.records["E26"]["proofs"]}
        proofs["E26.margin@M"]["evidence"] = proofs["E26.cost@M"]["evidence"]
        with self.assertRaisesRegex(ValueError, "Reused application evidence"):
            self.check()

    def test_missing_supporting_scenario(self):
        del self.records["E03"]
        with self.assertRaisesRegex(ValueError, "Missing or extra"):
            self.check()

    def test_unrelated_product_cannot_stand_in(self):
        self.records["E03"]["build"]["product"] = "7"*40
        with self.assertRaisesRegex(ValueError, "Different candidate"):
            self.check()

    def test_lost_case(self):
        del self.records["PRD01"]
        with self.assertRaisesRegex(ValueError, "Missing or extra"):
            self.check()

    def test_wrong_build(self):
        self.records["PRD25"]["build"] = dict(self.records["PRD25"]["build"], product="7"*40)
        with self.assertRaisesRegex(ValueError, "Different scenario build"):
            self.check()

    def test_reused_observation(self):
        samples = self.records["PRD30"]["observations"]
        samples["fault"]["evidence"] = samples["normal"]["evidence"]
        with self.assertRaisesRegex(ValueError, "Reused observation"):
            self.check()

    def test_missed_negative_control(self):
        self.records["PRD01"]["observations"]["fault"]["status"] = "passed"
        with self.assertRaisesRegex(ValueError, "Unmet PRD01 fault"):
            self.check()

    def test_damaged_file(self):
        sample = self.records["PRD25"]["observations"]["recovery"]
        (self.root / "artifacts" / sample["evidence"]).write_text("wrong")
        with self.assertRaisesRegex(ValueError, "content mismatch"):
            self.check()
