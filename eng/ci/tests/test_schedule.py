"""Exercise the combined schedule without marking any product step complete."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import schedule as s
import framework as fw


class Schedule(unittest.TestCase):
    def setUp(self):
        self.start, self.finish = s.schedule(s.read_catalog(), s.load(s.SQ)["nodes"])

    def test_every_packet_reachable_and_independent(self):
        done = set()
        self.assertEqual(set(s.ready(self.start, self.finish, done)["can_start"]),
                         {m + ".M1" for m in s.MODULES})
        while future := s.ready(self.start, self.finish, done)["can_finish"]:
            done.update(future)
        self.assertEqual(done, set(self.finish))
        self.assertEqual(len(done), 176)
        self.assertFalse({"security.M4", "F01", "sqlite.M4"} & self.finish["core.M4"])

    def test_ready_is_not_accepted(self):
        done = {"sqlite.M1"}
        state = s.ready(self.start, self.finish, done)
        self.assertIn("SQ-ORACLE", state["can_start"])
        self.assertNotIn("SQ-ORACLE", state["can_finish"])
        self.assertIn("SQ-CI", state["can_start"])
        self.assertNotIn("SQ-CI", state["can_finish"])
        self.assertIn("SQ-PORTS", self.finish["cloudflare.M2"])
        self.assertIn("SQ-ACCEPT", self.finish["sqlite.M4"])
        for invalid in ({"SQ-ORACLE"}, {"core.M4"}, {"unknown"}, {"F01"}):
            with self.assertRaises(ValueError):
                s.ready(self.start, self.finish, invalid)

    def test_every_gate_has_a_runnable_assignment(self):
        gates = fw.read_catalog()[2]
        entries = fw.acceptance(gates, fw.MODULES)
        self.assertEqual(len(entries), 28)
        packet = s.gate_packet("F24", gates, self.start, self.finish)
        self.assertIn("HA-10", packet["cases"])
        self.assertEqual(packet["path"], "tests/framework/F24/ResumeConfirmedTests.cs")
        self.assertIn("security.M3", packet["start"])
        self.assertIn("streaming.M4", packet["finish"])
        self.assertIn("E05", packet["scenarios"])
        self.assertEqual(self.finish["F27"], {"ci.M3", "ci.M4"})
        self.assertEqual(self.finish["E09"], {"F27"})

    def test_damaged_joint_inputs(self):
        gates = fw.read_catalog()[2]
        rows = list(fw.acceptance(gates, fw.MODULES).values())
        for mutation in ({"cases": "core=C02"}, {"cases": "core=C02,security=SEC999"},
                         {"driver": "../bad"}, {"targets": "M,D"}, {"negative_control": " "}):
            changed = [{**rows[0], **mutation}, *rows[1:]]
            with self.subTest(mutation=mutation), patch.object(fw, "table", return_value=changed), self.assertRaises(ValueError):
                fw.acceptance(gates, fw.MODULES)

    def test_reopen_only_transitive_followers(self):
        jobs = set(s.invalidated(self.finish, {"execution.M3"}))
        ports = set(s.invalidated(self.finish, {"SQ-PORTS"}))
        self.assertTrue({"F19", "F24", "E05", "execution.M3", "harness.M4"} <= jobs)
        self.assertTrue({"SQ-PORTS", "cloudflare.M2", "SQ-BRIDGE"} <= ports)
        self.assertFalse({"execution.M2", "core.M4", "F27", "E09"} & (jobs | ports))
        self.assertNotIn("SQ-PORTS", jobs)
        self.assertNotIn("harness.M2", ports)
        for reopened in (jobs, ports):
            state = s.ready(self.start, self.finish, set(self.finish) - reopened)
            self.assertTrue(state["can_start"])
        with self.assertRaises(ValueError):
            s.invalidated(self.finish, {"typo"})

    def test_scenario_is_not_a_union_of_hosts(self):
        gates = fw.read_catalog()[2]
        spec = fw.acceptance(gates, fw.MODULES)
        packets = s.scenario_packets(gates, spec)
        self.assertEqual(packets["E09"]["runs"], {"D": ["F27@D"]})
        migration = packets["E07"]
        self.assertEqual(set(migration["runs"]), {"N", "N+", "W"})
        for key, packet in packets.items():
            for host, proofs in packet["runs"].items():
                self.assertEqual(len(proofs), len(set(proofs)))
                self.assertFalse(s.missing_proofs(packet, host, set(proofs)))
                for k in proofs:
                    self.assertEqual(s.missing_proofs(packet, host, set(proofs) - {k}), [k])
        self.assertTrue({"F07@R", "F08@M", "F08@R", "F26@N", "F26@C"} <= set(migration["runs"]["N"]))
        self.assertIn("F14@B", packets["E03"]["runs"]["W"])
        for host, passed in (("R", set()), ("N", {"F26@W"}), ("W", {"F08@W"})):
            with self.assertRaises(ValueError):
                s.missing_proofs(migration, host, passed)
        for gate, targets in (("F08", "M"), ("F26", "N,W"), ("F07", "N,N+,W")):
            with self.assertRaises(ValueError):
                s.scenario_packets(gates, {**spec, gate: {"targets": targets}})

    def test_real_bridges_and_required_cloud_evidence(self):
        reopened = set(s.invalidated(self.finish, {"SQ-TX"}))
        self.assertTrue({"reliability.M3", "F20", "F24"} <= reopened)
        self.assertFalse({"integration.M3", "harness.M3"} & reopened)
        gates = fw.read_catalog()[2]
        rows = fw.acceptance(gates, fw.MODULES)
        rows["F10"]["targets"] = "N,N+,W,B"
        with patch.object(fw, "table", return_value=list(rows.values())), self.assertRaisesRegex(
                ValueError, "F10 incompatible"):
            fw.acceptance(gates, fw.MODULES)

    def test_manifest_rejects_mixed_builds_and_partial_proofs(self):
        gates = fw.read_catalog()[2]
        packet = s.scenario_packets(gates, fw.acceptance(gates, fw.MODULES))["E07"]
        build = dict(product="1"*40, plan="2"*40, design="3"*40, input="4"*64, toolchains="5"*64)
        rows = [dict(id=name, lane="N", build=build, status="passed", evidence="6"*64)
                for name in packet["runs"]["N"]]
        doc = dict(scenario="E07", target="N", build=build, proofs=rows)
        s.check_evidence(packet, "N", doc, build["design"])
        for delta in (dict(build=dict(build, toolchains="7"*64)), dict(lane="W"), dict(status="blocked"),
                      dict(id="F08@N"), dict(evidence="bad")):
            with self.subTest(delta=delta), self.assertRaises(ValueError):
                s.check_evidence(packet, "N", dict(doc, proofs=[dict(rows[0], **delta), *rows[1:]]), build["design"])
        for bad in (rows[1:], rows + [rows[0]]):
            with self.assertRaises(ValueError):
                s.check_evidence(packet, "N", dict(doc, proofs=bad), build["design"])

    def test_dropping_a_required_case_fails(self):
        gates = fw.read_catalog()[2]
        rows = fw.acceptance(gates, fw.MODULES)
        for gate, case in (("F25", "T04"), ("F26", "CF4"), ("F17", "REL09"), ("F24", "HA-14")):
            changed = dict(rows[gate], cases=rows[gate]["cases"].replace("+" + case, ""))
            with patch.object(fw, "table", return_value=list({**rows, gate: changed}.values())), self.assertRaisesRegex(
                    ValueError, "missing required case"):
                fw.acceptance(gates, fw.MODULES)

    def test_review_lock_rejects_drift(self):
        lock = s.load(s.LOCK)
        s.validate_lock(lock)
        lock["files"]["gates.tsv"] = "0" * 64
        with self.assertRaises(ValueError):
            s.validate_lock(lock)
