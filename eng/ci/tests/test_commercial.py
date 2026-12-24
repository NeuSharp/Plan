"""Independent handoff oracles for distributed and metered applications."""
from decimal import Decimal as D
from itertools import permutations
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import commercial as c


class Commercial(unittest.TestCase):
    def test_immutable_winners(self):
        first = [(0, 50, 625, 650), (50, 100, 1875, 1900), (100, 101, 101, 0)]
        second = [first[0], (50, 100, 1885, 1900), first[2]]
        for version, parts in enumerate([first, second], 1):
            for order in permutations(parts):
                c.check_winners(order, version)
            for bad in (parts[:-1], parts + parts[:1], [(0, 51, 625, 650), *parts[1:]], [second, first][version-1]):
                with self.assertRaises(ValueError):
                    c.check_winners(bad, version)

    def test_capacity_prefix(self):
        run = [("grant", "a1"), ("grant", "a2"), ("start", "a1"), ("start", "a2"),
               ("uncertain", "a1"), ("finish", "a2"), ("grant", "b1"), ("start", "b1"),
               ("confirmed_stop", "a1"), ("finish", "b1")]
        c.check_capacity(run)
        for bad in [run[:5] + run[6:], run[:5] + [("finish", "a1")] + run[5:],
                    run[:4] + run[3:], run[:-1], run + run[:1]]:
            with self.assertRaises(ValueError):
                c.check_capacity(bad)

    def test_prepaid_conservation_under_both_winner_orders(self):
        for winner in ("alpha", "beta"):
            record = dict(winner=winner, issued=100_000_000, held=0, consumed=60_000_000,
                          released=20_000_000, available=40_000_000, debits=1)
            c.check_receipt(record)
            for fault in (dict(debits=2), dict(debits=True), dict(winner="merchant"),
                          dict(held=1), dict(available=60_000_000), dict(issued=2**63),
                          dict(consumed=59_999_999), dict(released=-1)):
                with self.assertRaises(ValueError):
                    c.check_receipt(record | fault)

    def test_missing_is_not_free(self):
        sample = c.quote(1)
        for field in sample:
            self.assertIsNone(c.cost(sample | {field: None}))
        for bad in ({}, sample | {"cpu_ms": False}, sample | {"cpu_ms": -1}, sample | {"gpu": 1}):
            with self.assertRaises(ValueError):
                c.cost(bad)

    def test_boundary_and_physical_attempt(self):
        self.assertEqual(c.quote(1, encoded_bytes=128000)["queue_units"], 6)
        self.assertEqual(c.cost(c.quote(22858, encoded_bytes=64001)), D("0.230042912"))
        self.assertEqual(c.quote(1, encoded_bytes=64000)["queue_units"], 3)
        self.assertEqual(c.quote(1, redeliveries=1, encoded_bytes=64001)["queue_units"], 8)
        self.assertEqual(c.quote(1, redeliveries=1)["r2_a"], 1)
        with self.assertRaises(ValueError):
            c.quote(1, encoded_bytes=128001)
        report = c.scenario()
        self.assertEqual(report["million_rows_nodes"], 22_858)
        for key, value in [("api_million_usd", "15.8365"), ("million_rows_usd", "0.202613312"),
                           ("one_map_usd", "0.000008864"), ("replayed_1000_usd", "0.204177312"),
                           ("incremental_path_usd", "0.000053184"),
                           ("per_tenant_million_credits_after_fee_usd", "2.6635")]:
            self.assertEqual(D(report[key]), D(value))
