"""Execute the independent SQLite controls in memory. No Kx or JVM required."""
from contextlib import closing
import sqlite3

from checks import distinct, keys, load, require


def run(case, fixture):
    keys(case, "id feature setup sql binds rows")
    uid = case["id"]
    require(uid == "V-" + case["feature"].upper(), uid)
    require(isinstance(case["setup"], list) and isinstance(case["binds"], list)
            and isinstance(case["rows"], list), uid)
    with closing(sqlite3.connect(":memory:", isolation_level=None)) as db:
        # Keep control statements local to the disposable in-memory database.
        denied = (sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DETACH, sqlite3.SQLITE_PRAGMA)
        db.set_authorizer(lambda op, *_: sqlite3.SQLITE_DENY if op in denied else sqlite3.SQLITE_OK)
        db.set_progress_handler(lambda: 1, 500_000)
        for statement in fixture + case["setup"]:
            db.execute(statement)
        cursor = db.execute(case["sql"], case["binds"])
        require(cursor.description and not db.in_transaction, f"{uid} missing projection or open transaction")
        result = [list(row) for row in cursor.fetchmany(1001)]
        require(len(result) <= 1000 and result == case["rows"], f"{uid}: got {result!r}")
        for actual, expected in zip(result, case["rows"]):
            require(all(type(a) is type(b) for a, b in zip(actual, expected)), f"{uid} storage class")


def validate(doc):
    keys(doc, "schema_version fixture cases")
    require(doc["schema_version"] == 1 and len(doc["cases"]) == 37, "Control set changed")
    distinct([x["id"] for x in doc["cases"]], "vector IDs")
    for case in doc["cases"]:
        try:
            run(case, doc["fixture"])
        except sqlite3.Error as exc:
            raise ValueError(f"{case['id']} SQLite {sqlite3.sqlite_version}: {exc}") from exc
    print(f"SQLite {sqlite3.sqlite_version}: {len(doc['cases'])} isolated controls passed")


if __name__ == "__main__":
    validate(load("docs/sqlite/acceptance/vectors.json"))
