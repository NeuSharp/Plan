"""Exercise the combined schedule without marking any product step complete."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import schedule as s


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

    def test_review_lock_rejects_drift(self):
        lock = s.load(s.LOCK)
        s.validate_lock(lock)
        lock["files"]["gates.tsv"] = "0" * 64
        with self.assertRaises(ValueError):
            s.validate_lock(lock)
