"""F09/F17 reference control on local SQLite. No Kx, D1 or DO implementation."""
import sqlite3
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


if __name__ == "__main__":
    control()
    print(f"SQLite {sqlite3.sqlite_version}: verified stale, rollback, tenant, unguarded, lease and precision controls")
