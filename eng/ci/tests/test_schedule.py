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

    def test_review_lock_rejects_drift(self):
        lock = s.load(s.LOCK)
        s.validate_lock(lock)
        lock["files"]["gates.tsv"] = "0" * 64
        with self.assertRaises(ValueError):
            s.validate_lock(lock)
