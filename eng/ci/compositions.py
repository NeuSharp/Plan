"""Replay the frozen Plan corpus against SQLite and eight targeted SQL faults."""
from contextlib import closing
from hashlib import sha256
import json
import sqlite3

from checks import load, require


PATH = "docs/sqlite/research/compositions.json"
TEMPLATES = ["correlated", "cycle", "sets", "qualify", "seek", "multiset", "upsert", "delete"]
CHOICES = {"base": [-7, -1, 0, 10], "take": [2, 3], "gap": [1, 3, 6], "step": [1, 2, 5, 9]}
DEPTHS = [1, 2, 4, 8]
COLUMNS = ["id child n", "id level", "x", "p n total", "p x id", "id bag", "id n", "id"]
POST = "SELECT id,n FROM p ORDER BY id"
SQL_SHA256 = "6763791b0aa6290aef80ad0e4f4091647f963f0a6d21ba8f6a0b06abe9ffb7b5"
RESULT_SHA256 = "0c89dc0aefffc65a03e4fd1383e876c67242b6a08012816a1bb838fdfe51a63b"


def canonical(value):
    return json.dumps(value, separators=(",", ":"), sort_keys=True, allow_nan=False).encode()


def descriptor(seed):
    template, rest = divmod(seed, 32)
    index, sample = divmod(rest, 8)
    inputs = {}
    for draw, (key, values) in enumerate(CHOICES.items()):
        digest = sha256(f"kx-sqlite/v1/{seed}/{draw}".encode()).digest()
        inputs[key] = values[int.from_bytes(digest[:8], "big") % len(values)]
    return dict(id=f"compose.{TEMPLATES[template]}.{DEPTHS[index]}.{sample}",
                seed=seed, template=template, depth=DEPTHS[index], sample=sample, **inputs)


def expected(case):
    """Closed-form answers independent of the SQL, including post-trigger data."""
    k = case["template"]
    base, take = case["base"], case["take"]
    hi, lo = base + case["gap"], base - case["gap"]
    parents = [[1, base], [2, hi], [3, lo], [4, None], [90 + case["sample"], case["seed"]]]
    if k == 0:
        rows = [[1, 1, 2], [1, 2, 2], [1, 3, 2], [2, 4, 1], [2, 5, 1],
                [3, 6, 0], [4, 7, 0], [parents[-1][0], None, 0]]
    elif k == 1:
        # Both 1->2->4 and 1->3->4 survive. The back-edge 4->1 cannot extend either.
        rows = [[base + i, level] for i, level in ((1, 0), (2, 1), (3, 1), (4, 2), (4, 2))]
    elif k == 2:
        # Left takes hi,hi[,lo]. Right takes NULL,lo[,NULL].
        rows = [[None]] * (take - 1) + [[lo]] * (take - 1) + [[hi], [hi]]
    elif k == 3:
        rows = [[1, 3, 7], [2, 2, 7], [3, 1, 7]][:take]
    elif k == 4:
        rows = [[2, hi, 4], [3, lo, 6], [4, None, 7]][:take]
    elif k == 5:
        rows = [[1, f"[[{hi}],[{hi}],[{lo}]]"], [2, f"[[{hi}],[null]]"],
                [3, f"[[{lo}]]"], [4, "[[null]]"], [parents[-1][0], "[]"]]
    elif k == 6:
        rows = [[2, hi + case["step"]]]
        parents[1][1] += case["step"] + 100
    else:
        rows = [[i + 1] for i in range(take)]
        parents = parents[take:]
    return dict(columns=COLUMNS[k].split(), rows=rows, after=parents)


def program(case, fault=False):
    """Construct only from generated descriptors. The JSON file is never executable."""
    k = case["template"]
    base, take = case["base"], case["take"]
    hi, lo = base + case["gap"], base - case["gap"]
    setup = [
        "CREATE TABLE p(id INTEGER PRIMARY KEY,n INTEGER)",
        f"INSERT INTO p VALUES(1,{base}),(2,{hi}),(3,{lo}),(4,NULL),"
        f"({90 + case['sample']},{case['seed']})",
        "CREATE TABLE b(id INTEGER PRIMARY KEY,p INTEGER,x INTEGER)",
        f"INSERT INTO b VALUES(1,1,{hi}),(2,1,{hi}),(3,1,{lo}),(4,2,{hi}),"
        f"(5,2,NULL),(6,3,{lo}),(7,4,NULL)",
    ]
    # Wrap a base table only. Keep recursive references and DML targets at their own level.
    source = "p" if k in (0, 1, 5, 6) else "b"
    for i in range(case["depth"]):
        source = f"(SELECT * FROM {source} AS d{i})"
    if k == 0:
        join = "JOIN" if fault else "LEFT JOIN"
        sql = ("SELECT t.id,z.id AS child,(SELECT count(*) FROM b AS c "
               "WHERE c.p=t.id AND c.x>=?) AS n "
               f"FROM {source} AS t {join} b AS z ON z.p=t.id ORDER BY t.id,z.id")
        binds = [base]
    elif k == 1:
        distinct = "DISTINCT " if fault else ""
        sql = ("WITH RECURSIVE edge(u,v) AS (VALUES(1,2),(1,3),(2,4),(3,4),(4,1)),"
               "walk(id,path,level) AS ("
               f"SELECT id,',1,',0 FROM {source} AS t WHERE id=1 UNION ALL "
               "SELECT e.v,w.path||e.v||',',w.level+1 FROM walk AS w "
               "JOIN edge AS e ON e.u=w.id WHERE instr(w.path,','||e.v||',')=0) "
               f"SELECT {distinct}id+CAST(? AS INTEGER) AS id,level FROM walk ORDER BY level,id")
        binds = [base]
    elif k == 2:
        op = "UNION" if fault else "UNION ALL"
        sql = (f"SELECT l.x FROM (SELECT x FROM {source} AS t ORDER BY id LIMIT ?) AS l "
               f"{op} SELECT r.x FROM (SELECT x FROM b ORDER BY id DESC LIMIT ?) AS r "
               "ORDER BY x")
        binds = [take, take]
    elif k == 3:
        op = "<" if fault else "<="
        sql = ("SELECT p,n,total FROM (SELECT p,count(*) AS n,sum(count(*)) OVER () AS total,"
               "row_number() OVER (ORDER BY count(*) DESC,p) AS rn "
               f"FROM {source} AS t GROUP BY p) AS g WHERE rn{op}? ORDER BY rn")
        binds = [take]
    elif k == 4:
        op = ">=" if fault else ">"
        sql = ("SELECT p,x,id FROM (SELECT p,x,id,row_number() OVER "
               f"(PARTITION BY p ORDER BY x DESC NULLS LAST,id) AS rn FROM {source} AS t) AS q "
               f"WHERE rn=1 AND (x IS NULL OR x<? OR (x=? AND p{op}?)) "
               "ORDER BY x DESC NULLS LAST,p,id LIMIT ?")
        binds = [hi, hi, 1, take]
    elif k == 5:
        distinct = "DISTINCT " if fault else ""
        sql = ("SELECT t.id,(SELECT json_group_array(json_array(s.x)) FROM "
               f"(SELECT {distinct}x FROM b WHERE p=t.id ORDER BY id) AS s) AS bag "
               f"FROM {source} AS t ORDER BY t.id")
        binds = []
    elif k == 6:
        setup.append("CREATE TRIGGER bump AFTER UPDATE OF n ON p WHEN new.n<50 "
                     "BEGIN UPDATE p SET n=n+100 WHERE id=new.id; END")
        projection = "n+100 AS n" if fault else "n"
        sql = (f"INSERT INTO p(id,n) SELECT id,? FROM {source} AS t WHERE id=? "
               f"ON CONFLICT(id) DO UPDATE SET n=p.n+excluded.n RETURNING id,{projection}")
        binds = [case["step"], 2]
    else:
        distinct = "" if fault else "DISTINCT "
        sql = (f"DELETE FROM p WHERE id IN (SELECT {distinct}t.id FROM p AS t "
               f"JOIN {source} AS z ON z.p=t.id ORDER BY t.id LIMIT ?) RETURNING id")
        binds = [take]
    return dict(setup=setup, sql=sql, binds=binds, post=POST)


def execute(case, fault=False):
    ops = program(case, fault)
    with closing(sqlite3.connect(":memory:", isolation_level=None)) as db:
        db.set_progress_handler(lambda: 1, 200_000)
        for sql in ops["setup"]:
            db.execute(sql)
        cur = db.execute(ops["sql"], ops["binds"])
        columns = [c[0] for c in cur.description]
        rows = [list(r) for r in cur.fetchall()]
        if case["template"] in (6, 7):
            rows.sort()  # RETURNING has no order guarantee.
        after = [list(r) for r in db.execute(POST)]
        require(not db.in_transaction, f"{case['id']} unfinished transaction")
        return dict(columns=columns, rows=rows, after=after)


def validate(doc):
    cases = [descriptor(i) for i in range(256)]
    require(len({c["id"] for c in cases}) == len(cases), "duplicate composition IDs")
    require(canonical(cases) == canonical([descriptor(i) for i in range(256)]), "unstable generation")
    reference = dict(schema_version=1, templates=TEMPLATES, choices=CHOICES,
                     cases=[dict(**c, expected=expected(c)) for c in cases])
    require(canonical(doc) == canonical(reference), "composition roster, inputs or answers changed")
    statements = [[program(c), program(c, True)] for c in cases]
    require(sha256(canonical(statements)).hexdigest() == SQL_SHA256, "composition fixture SQL changed")
    observations = []
    for case in cases:
        key = case["id"]
        answer = expected(case)
        try:
            control = execute(case)
            require(canonical(control) == canonical(answer), f"{key} control")
            mutant = execute(case, True)
            require(mutant["columns"] == answer["columns"] and mutant["rows"] != answer["rows"],
                    f"{key} row fault escaped or changed labels")
            require((mutant["after"] != answer["after"]) == (case["template"] == 7),
                    f"{key} unexpected fault effects")
            require(canonical(execute(case)) == canonical(answer), f"{key} clean replay")
            observations.append([key, control, mutant])
        except sqlite3.Error as exc:
            raise ValueError(f"{key} SQLite {sqlite3.sqlite_version}: {exc}") from exc
    require(sha256(canonical(observations)).hexdigest() == RESULT_SHA256, "composition trace changed")
    print(f"SQLite {sqlite3.sqlite_version}: 256 compositions passed twice and 256 SQL faults detected")


if __name__ == "__main__":
    validate(load(PATH))
