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
        n = 2**53 + 1
        require(db.execute("SELECT ?,CAST(? AS INTEGER)", (n, str(n))).fetchone() == (n, n)
                and int(float(n)) != n, "Precision sentinel")
    finally:
        db.close()


if __name__ == "__main__":
    control()
    print(f"SQLite {sqlite3.sqlite_version}: verified stale, rollback, tenant, unguarded and precision controls")
