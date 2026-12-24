"""F09/F17 and DA08 reference controls on local SQLite. No Kx, D1 or DO implementation."""
from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from checks import require


def exercise(db, tenant, expected, event, guard=True):
    db.execute("BEGIN IMMEDIATE")
    try:
        db.execute("UPDATE item SET v=v+1 WHERE tenant=? AND v=?", (tenant, expected))
        if guard:
            db.execute("INSERT INTO guard VALUES(changes())")
        db.execute("INSERT INTO intent VALUES(?,?)", (tenant, event))
        db.execute("DELETE FROM guard")
        db.commit()
        return "ok"
    except sqlite3.IntegrityError as error:
        db.rollback()
        return error.sqlite_errorname


def lease_controls(db):
    """Use a fixed SQL clock for reproducible before/equal/after checks."""
    db.executescript("""
        CREATE TABLE lease(id TEXT PRIMARY KEY, version INTEGER NOT NULL);
        CREATE TABLE result(id INTEGER PRIMARY KEY);
        INSERT INTO lease VALUES('job',8),('slot',6),('group',1);
    """)
    # Verify the UTC millisecond expression separately, without overriding SQLite's clock.
    ms = "CAST(strftime('%s',?) AS INTEGER)*1000+CAST(substr(strftime('%f',?),4,3) AS INTEGER)"
    for tick in (30099, 30100, 30101):
        literal = f"1970-01-01T00:00:30.{tick - 30000:03}Z"
        require(db.execute("SELECT " + ms, (literal, literal)).fetchone() == (tick,), "Time conversion")
    for tick, slot, checked, allowed in (
        (30099, 6, True, True), (30100, 6, True, False), (30101, 6, True, False),
        (30099, 7, True, False), (30100, 6, False, True),
    ):
        db.execute("UPDATE lease SET version=? WHERE id='slot'", (slot,))
        db.create_function("test_now", 0, lambda: tick)
        db.execute("BEGIN IMMEDIATE")
        try:
            db.execute("UPDATE lease SET version=2 WHERE id='group' AND version=1")
            db.execute("INSERT INTO guard VALUES(changes())")
            db.execute("INSERT INTO result VALUES(1)")
            for name, version in (("job", 8), ("slot", 6)):
                db.execute("INSERT INTO guard VALUES(EXISTS(SELECT 1 FROM lease WHERE id=? AND version=?))",
                           (name, version))
            if checked:
                db.execute("INSERT INTO guard VALUES(CASE WHEN test_now()>=0 AND test_now()<30100 THEN 1 ELSE 0 END)")
            db.execute("DELETE FROM guard")
            db.commit()
            committed = True
        except sqlite3.IntegrityError as error:
            db.rollback()
            require(error.sqlite_errorname == "SQLITE_CONSTRAINT_CHECK", "Unexpected lease failure")
            committed = False
        require(committed == allowed, (tick, slot, checked))
        require(db.execute("SELECT version FROM lease WHERE id='group'").fetchone() == (1 + allowed,), "Group drift")
        require(db.execute("SELECT count(*) FROM result").fetchone() == (int(allowed),), "Effect drift")
        require(not list(db.execute("SELECT * FROM guard")), "Lease guard leaked")
        db.execute("DELETE FROM result")
        db.execute("UPDATE lease SET version=1 WHERE id='group'")


def seed_shop(db):
    db.executescript("""
        CREATE TABLE orders(tenant_id TEXT,id TEXT,buyer_id TEXT,status TEXT,
                            version INTEGER,created_ms INTEGER,PRIMARY KEY(tenant_id,id)) WITHOUT ROWID;
        CREATE TABLE stock(tenant_id TEXT PRIMARY KEY,left_count INTEGER,version INTEGER);
        CREATE TABLE evt(tenant_id TEXT,id TEXT,PRIMARY KEY(tenant_id,id));
        CREATE TABLE guard(ok INTEGER NOT NULL CHECK(ok=1));
        INSERT INTO stock VALUES('A',2,1),('B',7,1);
        INSERT INTO orders VALUES ('A','01','u1','paid',1,100),('A','02','u1','paid',1,100),
                                  ('A','03','u1','paid',1,100),('B','04','u1','paid',1,101);
    """)


def shop_order(db, key, expected, *, guard=True):
    with db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("UPDATE stock SET left_count=left_count-1,version=version+1 "
                   "WHERE tenant_id=? AND version=? AND left_count>0", ("A", expected))
        affected, = db.execute("SELECT changes() AS kx_count_1").fetchone()
        if guard:
            db.execute("INSERT INTO guard VALUES(changes())")
        db.execute("INSERT INTO orders VALUES(?,?,'u1','new',1,99)", ("A", key))
        db.execute("INSERT INTO evt VALUES(?,?)", ("A", key))
        db.execute("DELETE FROM guard")
    return affected


def shop_page(db, after=None):
    sql = "SELECT created_ms,id FROM orders WHERE tenant_id=? AND buyer_id=?"
    args = ("A", "u1")
    if after is not None:
        sql += " AND (created_ms,id)<(?,?)"
        args += after
    return db.execute(sql + " ORDER BY created_ms DESC,id DESC LIMIT 3", args).fetchall()


def check_shop(db, expected):
    require(db.execute("SELECT * FROM stock ORDER BY tenant_id").fetchall()
            == [("A", 1, 2), ("B", 7, 1)], "DA08 stock or tenant drift")
    require(db.execute("SELECT tenant_id,id FROM evt ORDER BY 1,2").fetchall() == expected,
            "DA08 unexpected events")
    require(db.execute("SELECT tenant_id,id FROM orders WHERE status='new' ORDER BY 1,2").fetchall()
            == expected, "DA08 unexpected orders")
    require(not db.execute("SELECT 1 FROM guard").fetchone(), "DA08 guard leaked")


def shop_controls():
    """Replay the guarded scenario from scratch after observing the missing-guard failure."""
    with TemporaryDirectory(prefix="da08-") as directory:
        for name in ("negative", "clean"):
            path = Path(directory) / f"{name}.db"
            with closing(sqlite3.connect(path, isolation_level=None)) as db:
                seed_shop(db)
                require(shop_order(db, "o1", 1) == 1, "DA08 first update")
                try:
                    shop_order(db, "o2", 1)
                except sqlite3.IntegrityError as error:
                    require(error.sqlite_errorname == "SQLITE_CONSTRAINT_CHECK", "DA08 wrong constraint")
                else:
                    raise ValueError("DA08 stale order accepted")
                require(not db.in_transaction, "DA08 failed transaction still active")
            with closing(sqlite3.connect(path, isolation_level=None)) as db:
                check_shop(db, [("A", "o1")])
                first = shop_page(db)
                require(first == [(100, "03"), (100, "02"), (100, "01")], "DA08 first page")
                # Page size two. The third row is lookahead, never the cursor.
                require(shop_page(db, first[1]) == [(100, "01"), (99, "o1")], "DA08 second page")
                if name == "negative":
                    require(shop_order(db, "o2", 1, guard=False) == 0, "DA08 negative control")
            if name == "negative":
                with closing(sqlite3.connect(path, isolation_level=None)) as db:
                    check_shop(db, [("A", "o1"), ("A", "o2")])


def control():
    db = sqlite3.connect(":memory:", isolation_level=None)
    try:
        db.executescript("""
          CREATE TABLE item(tenant TEXT PRIMARY KEY,v INTEGER NOT NULL);
          CREATE TABLE intent(tenant TEXT,id TEXT,PRIMARY KEY(tenant,id)) WITHOUT ROWID;
          CREATE TABLE guard(ok INTEGER NOT NULL CHECK(ok=1));
          CREATE TABLE audit(tenant TEXT,v INTEGER);
          CREATE TRIGGER after_write AFTER UPDATE ON item BEGIN
            INSERT INTO audit VALUES(new.tenant,new.v);
          END;
          INSERT INTO item VALUES('A',1),('B',1);
        """)
        for args, result in (
            (("A", 1, "e"), "ok"),
            (("A", 1, "stale"), "SQLITE_CONSTRAINT_CHECK"),
            (("A", 2, "e"), "SQLITE_CONSTRAINT_PRIMARYKEY"),
            (("B", 1, "e"), "ok"),
            (("A", 1, "phantom", False), "ok"),
        ):
            require(exercise(db, *args) == result and not db.in_transaction, args)
        for name, expected in {
            "item": [("A", 2), ("B", 2)],
            "audit": [("A", 2), ("B", 2)],
            "intent": [("A", "e"), ("A", "phantom"), ("B", "e")],
        }.items():
            require(list(db.execute(f"SELECT * FROM {name} ORDER BY 1,2")) == expected, name)
        require(not list(db.execute("SELECT * FROM guard")), "Guard leaked")
        lease_controls(db)
        n = 2**53 + 1
        require(db.execute("SELECT ?,CAST(? AS INTEGER)", (n, str(n))).fetchone() == (n, n)
                and int(float(n)) != n, "Precision sentinel")
    finally:
        db.close()
    shop_controls()


if __name__ == "__main__":
    control()
    print(f"Local SQLite {sqlite3.sqlite_version}: verified stale, rollback, tenant, unguarded, "
          "lease, precision and DA08 Shop controls")
