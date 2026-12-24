"""Replay multi-step SQL controls in isolated SQLite databases."""
from contextlib import closing
import math
from pathlib import Path
import re
import sqlite3
import sys

from checks import distinct, keys, load, require


CASES = Path("docs/sqlite/acceptance/edge-cases.json")
INPUTS = Path("docs/sqlite/design-inputs.json")
MAX_ROWS = 64


def cell(value):
    """Preserve SQLite storage classes, including empty blobs and signed zero."""
    if value is None or type(value) is str:
        return value
    if type(value) is int and -(2**63) <= value < 2**63:
        return value
    if type(value) is float and math.isfinite(value):
        return value
    if type(value) is dict:
        keys(value, "blob")
        if type(value["blob"]) is str and re.fullmatch(r"(?:[0-9a-f]{2})*", value["blob"]):
            return bytes.fromhex(value["blob"])
    raise ValueError("Invalid SQLite cell")


def configure(db):
    db.execute("PRAGMA foreign_keys=ON")
    require(db.execute("PRAGMA foreign_keys").fetchone() == (1,), "Foreign keys disabled")
    db.execute("PRAGMA temp_store=MEMORY")
    db.execute("PRAGMA max_page_count=128")
    denied = (sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DETACH, sqlite3.SQLITE_PRAGMA)
    db.set_authorizer(lambda op, *_: sqlite3.SQLITE_DENY if op in denied else sqlite3.SQLITE_OK)
    db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 16384)
    db.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, 4096)
    db.setlimit(sqlite3.SQLITE_LIMIT_COLUMN, 32)
    db.setlimit(sqlite3.SQLITE_LIMIT_VARIABLE_NUMBER, 32)
    db.setlimit(sqlite3.SQLITE_LIMIT_TRIGGER_DEPTH, 16)
    db.setlimit(sqlite3.SQLITE_LIMIT_EXPR_DEPTH, 64)
    budget = 100

    def progress():
        nonlocal budget
        budget -= 1
        return budget <= 0

    db.set_progress_handler(progress, 1000)


def check_step(db, step):
    keys(step, "sql binds columns rows error inTransaction")
    sql, binds = step["sql"], step["binds"]
    columns, rows = step["columns"], step["rows"]
    error, active = step["error"], step["inTransaction"]
    require(type(sql) is str and sql.strip(), "Expected one SQL statement")
    require(type(binds) is list and len(binds) <= 32, "Bind list")
    require(type(columns) is list and all(type(c) is str for c in columns), "Column names")
    require(type(rows) is list and len(rows) <= MAX_ROWS and all(
        type(row) is list and len(row) == len(columns) for row in rows), "Row shape")
    require(type(active) is bool, "Transaction flag")
    if error is not None:
        require(type(error) is int and error > 255 and error & 255 == sqlite3.SQLITE_CONSTRAINT
                and not columns and not rows, "Expected extended constraint error")
    actual_error = None
    actual_columns, result = [], []
    try:
        with closing(db.execute(sql, [cell(v) for v in binds])) as cursor:
            actual_columns = [c[0] for c in cursor.description or ()]
            result = cursor.fetchmany(MAX_ROWS + 1)
    except sqlite3.IntegrityError as exc:
        actual_error = exc.sqlite_errorcode
    require(actual_error == error, f"Expected error {error}, got {actual_error}")
    require(db.in_transaction is active, f"Expected inTransaction={active}")
    require(actual_columns == columns, f"Expected columns {columns}, got {actual_columns}")
    require(len(result) <= MAX_ROWS, "Result row budget exceeded")
    require(len(result) == len(rows), f"Expected {len(rows)} rows, got {len(result)}")
    for index, (observed, expected) in enumerate(zip(result, rows)):
        for ordinal, (actual, value) in enumerate(zip(observed, expected)):
            target = cell(value)
            where = f"Row {index} column {ordinal}"
            require(type(actual) is type(target), f"{where} storage class")
            equal = actual.hex() == target.hex() if type(actual) is float else actual == target
            require(equal, f"{where} differs")


def run(case, fixtures):
    keys(case, "id feature fixture steps")
    fixture = fixtures[case["fixture"]]
    steps = case["steps"]
    require(type(fixture) is list and len(fixture) <= 8, "Fixture budget")
    require(type(steps) is list and 1 <= len(steps) <= 16, "Step budget")
    with closing(sqlite3.connect(":memory:", isolation_level=None)) as db:
        configure(db)
        setup = [dict(sql=sql, binds=[], columns=[], rows=[], error=None, inTransaction=False)
                 for sql in fixture]
        for phase, statements in (("fixture", setup), ("step", steps)):
            for index, step in enumerate(statements, 1):
                try:
                    check_step(db, step)
                except (sqlite3.Error, ValueError) as exc:
                    raise ValueError(f"{case['id']} {phase} {index}: {exc}") from exc
        require(not db.in_transaction, f"{case['id']} left a transaction open")


def validate(doc):
    require(sys.version_info >= (3, 11), "Python 3.11 or later required")
    require(sqlite3.sqlite_version_info >= (3, 45, 0), "SQLite 3.45 or later required")
    keys(doc, "schema_version fixtures cases")
    cases, fixtures = doc["cases"], doc["fixtures"]
    require(type(doc["schema_version"]) is int and doc["schema_version"] == 1
            and type(cases) is list and len(cases) == 32, "Edge control set changed")
    ids = distinct([case["id"] for case in cases], "edge IDs")
    require(all(re.fullmatch(r"E-[A-Z0-9]+(?:-[A-Z0-9]+)*", uid) for uid in ids), "Invalid edge ID")
    require(type(fixtures) is dict and set(fixtures) == {case["fixture"] for case in cases},
            "Unknown or unused fixture")
    features = load(INPUTS)["features"]
    for case in cases:
        require(case["feature"] in features, f"{case['id']} unknown feature")
        run(case, fixtures)
    count = sum(len(case["steps"]) for case in cases)
    require(count == 117, "Step count changed")
    print(f"SQLite {sqlite3.sqlite_version}: {len(cases)} edge controls, {count} steps passed")


if __name__ == "__main__":
    require(CASES.stat().st_size <= 128 * 1024, "Edge corpus size")
    validate(load(CASES))
