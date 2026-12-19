from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import edges
from checks import load


class EdgeChecks(unittest.TestCase):
    def setUp(self):
        self.doc = load(edges.CASES)
        self.cases = {c["id"]: c for c in self.doc["cases"]}

    def run_case(self, uid):
        edges.run(self.cases[uid], self.doc["fixtures"])

    def test_all_controls_and_isolation(self):
        edges.validate(self.doc)
        self.run_case("E-FK-REPAIR")
        self.run_case("E-FK-ROLLBACK")

    def test_wrong_extended_code_and_missing_error(self):
        step = self.cases["E-OR-ABORT"]["steps"][2]
        for code in (2067, None):
            step["error"] = code
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, "got 1555"):
                self.run_case("E-OR-ABORT")

    def test_wrong_transaction_and_state_after_error(self):
        steps = self.cases["E-OR-FAIL"]["steps"]
        steps[2]["inTransaction"] = False
        with self.assertRaisesRegex(ValueError, "inTransaction"):
            self.run_case("E-OR-FAIL")
        steps[2]["inTransaction"] = True
        steps[3]["rows"].pop(1)
        with self.assertRaisesRegex(ValueError, "Expected 2 rows"):
            self.run_case("E-OR-FAIL")

    def test_unclosed_transaction(self):
        self.cases["E-FK-ROLLBACK"]["steps"] = self.cases["E-FK-ROLLBACK"]["steps"][:4]
        with self.assertRaisesRegex(ValueError, "transaction open"):
            self.run_case("E-FK-ROLLBACK")

    def test_empty_result_metadata_and_storage_classes(self):
        self.cases["E-EMPTY-ALIASES"]["steps"][0]["columns"].pop()
        with self.assertRaisesRegex(ValueError, "Expected columns"):
            self.run_case("E-EMPTY-ALIASES")
        row = self.cases["E-DUPLICATE-ALIASES"]["steps"][0]["rows"][0]
        for ordinal, value in ((0, 1.0), (1, 1), (3, "00ff")):
            original = row[ordinal]
            row[ordinal] = value
            with self.subTest(ordinal=ordinal), self.assertRaisesRegex(ValueError, "storage class"):
                self.run_case("E-DUPLICATE-ALIASES")
            row[ordinal] = original

    def test_bind_order_and_returned_value(self):
        self.cases["E-REPEAT-SLOTS"]["steps"][0]["binds"][1] = 2.25
        self.cases["E-AFTER-INSERT"]["steps"][1]["rows"][0][1] = 12
        for uid in ("E-REPEAT-SLOTS", "E-AFTER-INSERT"):
            with self.subTest(uid=uid), self.assertRaisesRegex(ValueError, "column 1 differs|column 0 differs"):
                self.run_case(uid)

    def test_no_external_database_or_configuration(self):
        for statement in ("ATTACH ':memory:' AS other", "DETACH main", "PRAGMA foreign_keys=OFF"):
            self.doc["fixtures"]["empty"] = [statement]
            with self.subTest(sql=statement), self.assertRaisesRegex(ValueError, "not authorized"):
                self.run_case("E-REPEAT-SLOTS")

    def test_row_and_execution_budgets(self):
        step = self.cases["E-EMPTY-ALIASES"]["steps"][0]
        for projection, error in (("n", "row budget"), ("sum(n)", "interrupted")):
            step["sql"] = ("WITH RECURSIVE t(n) AS (VALUES(1) UNION ALL SELECT n+1 FROM t WHERE n<20000) "
                           f"SELECT {projection} AS x,1 AS x FROM t")
            with self.subTest(projection=projection), self.assertRaisesRegex(ValueError, error):
                self.run_case("E-EMPTY-ALIASES")

    def test_lost_step_and_unknown_field(self):
        self.cases["E-OR-IGNORE"]["steps"].pop()
        with self.assertRaisesRegex(ValueError, "Step count"):
            edges.validate(self.doc)
        self.cases["E-OR-FAIL"]["steps"][1]["unexpected"] = 1
        with self.assertRaisesRegex(ValueError, "Expected exactly"):
            self.run_case("E-OR-FAIL")

    def test_schema_identity_and_types(self):
        first = self.doc["cases"][0]
        first["feature"] = "unassigned"
        with self.assertRaisesRegex(ValueError, "unknown feature"):
            edges.validate(self.doc)
        first["id"] = self.doc["cases"][1]["id"]
        with self.assertRaisesRegex(ValueError, "edge IDs"):
            edges.validate(self.doc)
        for value in (True, 2**63, float("inf"), {"blob": "x"}, {"blob": "0"}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                edges.cell(value)
