from contextlib import closing
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import outbox


class ShopControls(unittest.TestCase):
    def test_guarded_unguarded_and_clean_replay(self):
        outbox.shop_controls()

    def test_failure_after_stock_and_order_rolls_back(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "shop.db"
            with closing(sqlite3.connect(path, isolation_level=None)) as db:
                outbox.seed_shop(db)
                db.execute("INSERT INTO evt VALUES('A','duplicate')")
                with self.assertRaises(sqlite3.IntegrityError) as failure:
                    outbox.shop_order(db, "duplicate", 1)
                self.assertEqual(failure.exception.sqlite_errorname, "SQLITE_CONSTRAINT_PRIMARYKEY")
                self.assertFalse(db.in_transaction)
            with closing(sqlite3.connect(path, isolation_level=None)) as db:
                self.assertEqual(db.execute("SELECT * FROM stock ORDER BY 1").fetchall(),
                                 [("A", 2, 1), ("B", 7, 1)])
                self.assertEqual(db.execute("SELECT * FROM evt").fetchall(), [("A", "duplicate")])
                self.assertFalse(db.execute("SELECT 1 FROM orders WHERE id='duplicate'").fetchone())
                self.assertFalse(db.execute("SELECT 1 FROM guard").fetchone())

    def test_both_pages_filter_tenant_and_buyer(self):
        with closing(sqlite3.connect(":memory:", isolation_level=None)) as db:
            outbox.seed_shop(db)
            db.executescript("""
                INSERT INTO orders VALUES ('A','05','u2','paid',1,101),('B','06','u1','paid',1,99),
                                          ('A','07','u2','paid',1,99);
            """)
            outbox.shop_order(db, "o1", 1)
            self.assertEqual(outbox.shop_page(db), [(100, "03"), (100, "02"), (100, "01")])
            self.assertEqual(outbox.shop_page(db, (100, "02")), [(100, "01"), (99, "o1")])

    def test_unprotected_write_cannot_pass_guarded_check(self):
        with closing(sqlite3.connect(":memory:", isolation_level=None)) as db:
            outbox.seed_shop(db)
            outbox.shop_order(db, "o1", 1)
            self.assertEqual(outbox.shop_order(db, "o2", 1, guard=False), 0)
            with self.assertRaisesRegex(ValueError, "unexpected events"):
                outbox.check_shop(db, [("A", "o1")])
