# Wrangler, SharpFlare and SQLite observations

On 2026-12-19, a disposable C# Worker compiled to WebAssembly and served HTTP
locally through Wrangler. D1 and SQLite Durable Objects each reproduced the
14 indexed SQL result sets emitted by the [jOOQ OSS
fixture](jooq-probe.md). A second Worker exercised the bindings directly.
**These are reference and host observations.** Kx.Sqlite had no runtime to
test. The [product gate](../acceptance/wrangler.md) requires an independent
C# query builder, generated projection code and the packaged bridge.

## What ran

| Input | Observed version or condition |
| --- | --- |
| Host | macOS 27.2.1 arm64, .NET SDK 11.0.101, C# 15, Node 24.23.0, npm 11.21.3 |
| Worker | [SharpFlare.Sdk 0.2.1](https://github.com/sebastienros/SharpFlare/tree/88b9809fc8d9d5eebc8f53dede2d2a9756c38941), NetWasm 0.16.1, `net10.0-netwasm`, Release. The combined probe produced a 783,572-byte Wasm module in the original run. |
| Runtime | Wrangler 4.176.0, Miniflare 5.20261216.0, workerd 1.20261216.1, compatibility date 2026-12-01. Both bindings reported local. |
| Java input | 14 `ROW` records from jOOQ 3.21.10, SQLDialect.SQLITE, Xerial 3.55.0.0. The converter verifies the entire stdout digest before compiling any of it. |
| Build inputs | [Kx d047eb8](https://github.com/NeuSharp/Kx/tree/d047eb8404c27e295b2c7e400b0ce8f1f969757d), with a central SharpFlare package version added in the disposable copy. Locked restore and Release build completed with zero warnings and errors. |

The default SDK package reference reproduced NU1008 under Kx central package
management. Explicitly setting `SharpFlareDisableImplicitReference`, adding a
versionless PackageReference and centrally pinning SharpFlare 0.2.1 fixed
the failure. Compiling with the pinned SDK and targeting the guest platform
are separate choices. No installed .NET Wasm workload was needed on this host.
Check the [NetWasm license](https://www.nuget.org/packages/NetWasm.Sdk/0.16.1/License)
before choosing the toolchain for a different use.

### C# HTTP results

All seven paths returned HTTP 200 and the exact bodies checked by the
driver below, including on a repeat run. The initial SQL fixture applies
a two-row seed and an upsert. The query combines a recursive CTE, an outer
join, a running window and an ordered correlated JSON aggregate. The generated
`JsonSerializerContext` mapped the resulting fixed four-column shape into
`Row` including the missing third value. The histories were `[2]`, `[2,3]`,
`[2,3]` and running totals were 2, 5, 5.

* `/d1/run` reported the duplicate primary key on the second item in
  `BatchAsync`. The inserted third row was absent from the query and from
  `/d1/read`. `/do/run` and `/do/read` matched the successful write path.
  The separate binding control exercised DO rollback with `transactionSync`.
* Both `/replay` paths compared all 14 row sets, including the DISTINCT ON
  rewrite, filtered window, seek, CTE, anti join, MULTISET JSON payload and
  DML RETURNING. A separate `wrangler d1 execute --local` inspection of the
  persisted state gave `(1,A,5) (2,A,9) (3,A,7) (5,B,3) (6,C,1)`.
  The setup explicitly arranges the state before the upsert and inserts id 6
  before the final read. The `state` and `savepoint` labels verify readback
  only. No Java callback transaction ran inside D1. See the [desktop
  transaction probe](native-probe.md).
* This tiny replay compares unambiguous small values and known, unique
  projection labels in result order. It converts integer arguments to C#
  int for this data set. It cannot establish storage class, exact Int64
  transport, arbitrary duplicate aliases, nested C# record mapping, growth
  limits or all jOOQ coverage. The program accepts no SQL from HTTP.

### Independent binding controls

The JS control ran 38 schema and query operations plus 64 scalar and
boundary operations **on each backend**, then a separate binding and
transaction scenario. This count includes intentional denials. The responses
are interpreted by operation, so an expected denial cannot cover a missing
success. See the [D1 binding](https://developers.cloudflare.com/d1/worker-api/d1-database/),
[raw rows](https://developers.cloudflare.com/d1/worker-api/prepared-statements/#raw)
and [DO SQL API](https://developers.cloudflare.com/durable-objects/api/sqlite-storage-api/).

| Observation on both local targets unless named | Consequence for the design |
| --- | --- |
| `sqlite_version()`, `sqlite_source_id()` and `PRAGMA compile_options` were denied. The initial unguarded version read produced HTTP 500. | Record workerd and compatibility date. Probe the exact operation under the actual authorizer. |
| 100 bound variables succeeded. 101 variables and a 101-column projection failed. `?2, ?1, ?2` gave `2,1,2`. | Count physical slots and final width after all rewrites. |
| A JS 3 bound as REAL. Dividing by two returned 1.5, compared with 1 after casting the operand to INTEGER. JSON arrays preserved the distinction as `[1.0,1]`. | Guard integer semantics, including JSON and affinity. Cross-check the typed Worker marker in the product test. |
| Selecting 9007199254740993 through the numeric bridge returned 9007199254740992. Text projection preserved 9007199254740993. A strict INTEGER column also stored that exact decimal input when sent as text. | Never trust an unsafe JS number. Protect both directions and compare the returned representation. |
| Raw rows preserved duplicate labels `x,x`, blob bytes `00 7f ff`, NULL and quoted Unicode text. D1's first-primary bookmark was absent before the first read and present after it. | Use positional rows and keep session lifetimes separate. |
| Both SQL BEGIN and SAVEPOINT failed. D1 batch and DO transactionSync each rolled back an insert followed by a duplicate primary key. DO immediate changes() returned 1. | Dispatch atomic operations through the corresponding host protocol. |
| STRICT WITHOUT ROWID, stored generated columns, partial expression indexes, triggers, materialized CTE, row comparison, UPDATE FROM, RIGHT/FULL joins, FILTER with GROUPS EXCLUDE, JSONB, FTS5, trigram table creation and RTree ranges worked. | Check support per operation. Separate table creation from actual MATCH or range assertions. |
| `pow`, `log` and `ceil` worked. `power`, `log10`, `ceiling`, `json_pretty` and `unistr` were denied. REGEXP, soundex, generate_series and median were absent. | Do not infer support for aliases. Test equivalent rewrites independently on NULL, domain and overflow boundaries. |
| TEMP table and view, user_version, cache_size and database_list were denied. Setting foreign_keys OFF returned normally but a fresh read still reported 1. The two-statement string returned the last SELECT's rows. | Verify effects, reject unsupported profiles and preserve statement boundaries. |

### Shared SQLite controls

The same driver then ran the [37 Plan controls](../acceptance/vectors.json)
on each local binding. On each backend, **34** returned the specified rows
without changing the SQL. The trigger case submitted its setup and count
read in one D1 batch. **One** exposed a transport mismatch. V-ARITHMETIC
returned `[2.5,null,6]` with bare JS numeric arguments. Explicit integer
markers with decimal text restored `[2,null,6]`. **Two** transaction
fixtures stopped at the opening BEGIN or BEGIN IMMEDIATE as expected.
The separate control also checks that SAVEPOINT is rejected. Never report
the latter two as successful nested transactions. JS result comparisons
cannot distinguish INTEGER from REAL when both arrive as the same Number.
The Python SQLite checks cover the local storage classes.

These are local observations for the exact versions above. No remote
database, account, deploy or production endpoint was used. Geographical
replication and production billing behavior were outside this run.

## Reproduce the experiment

Run the [Java fixture](jooq-probe.md) first. Keep its shell variables
`plan` (absolute Plan checkout path) and `probe` (the directory containing
`probe.txt`). Use the Kx checkout alongside Plan, or set `KX_ROOT` to a
checkout containing the named commit. Reserve ports 28909 through 28912.
All generated files and new persistence state belong in a fresh directory.
The two launch paths are isolated. The shell excerpts target bash.

```sh
set -eu
export WRANGLER_SEND_METRICS=false
kx="${KX_ROOT:-$plan/../Kx}"
rev=d047eb8404c27e295b2c7e400b0ce8f1f969757d
work="$(mktemp -d)"
doc="$plan/docs/sqlite/research/wrangler-probe.md"
mkdir "$work/guest" "$work/control"
cp "$probe/probe.txt" "$work/guest/"
cp "$plan/docs/sqlite/acceptance/vectors.json" "$work/control/"
for name in global.json Directory.Build.props Directory.Packages.props .editorconfig NuGet.config
do
  git -C "$kx" show "$rev:$name" > "$work/guest/$name"
done
cd "$work"
shasum -a 256 -c - <<'DIGEST'
cc3ea72a5fb28c57812010bcd2555e55a428cabb97de20f4f1304889afac3fc5  control/vectors.json
DIGEST
python3 - "$doc" <<'PY'
from pathlib import Path
import sys
doc = Path(sys.argv[1]).read_text()
for name in ["guest/Worker.cs", "guest/Replay.cs", "guest/make.py",
             "guest/Probe.csproj", "guest/wrangler.jsonc",
             "control/hosts.mjs", "verify.py"]:
    block = doc.split("### " + name + "\n\n", 1)[1].split("\n", 1)[1]
    Path(name).write_text(block.split("\n```", 1)[0] + "\n")
cp = Path("guest/Directory.Packages.props")
cp.write_text(cp.read_text().replace("  </ItemGroup>",
    '    <PackageVersion Include="SharpFlare" Version="0.2.1" />\n  </ItemGroup>'))
cfg = Path("guest/wrangler.jsonc").read_text().replace("build/worker/shim.mjs","hosts.mjs")
Path("control/wrangler.jsonc").write_text(cfg.replace("WorkerObject","Probe")
                                            .replace("sqlite-worker","sqlite-probe"))
PY
npm init -y >/dev/null
npm install --save-dev --save-exact wrangler@4.176.0 --no-audit --no-fund
npm ls wrangler miniflare workerd
(
  cd guest
  python3 make.py
  dotnet restore Probe.csproj --use-lock-file
  dotnet restore Probe.csproj --locked-mode
  dotnet build Probe.csproj -c Release --no-restore
  wc -c build/worker/*.wasm
)
python3 verify.py
cd guest
../node_modules/.bin/wrangler d1 execute probe --local --persist-to ./state \
  --command 'SELECT id,g,v FROM t ORDER BY id' --json
```

If npm resolves different transitive tool versions, retain and label the new
result separately. The original observations used the versions shown above.
On failure inspect the two local logs. Rerun in a fresh directory. Never
substitute a live binding. The [Wrangler local development
guide](https://developers.cloudflare.com/d1/best-practices/local-development/)
explains the shared local state directory.

## Disposable fixture

### guest/Probe.csproj

```xml
<Project Sdk="SharpFlare.Sdk/0.2.1">
  <PropertyGroup>
    <TargetFramework>net10.0-netwasm</TargetFramework>
    <LangVersion>15.0</LangVersion>
    <SharpFlareDisableImplicitReference>true</SharpFlareDisableImplicitReference>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
  </PropertyGroup>
  <ItemGroup><PackageReference Include="SharpFlare" /></ItemGroup>
</Project>
```

### guest/wrangler.jsonc

```json
{
  "name": "sqlite-worker",
  "main": "build/worker/shim.mjs",
  "compatibility_date": "2026-12-01",
  "d1_databases": [
    {"binding":"DB","database_name":"probe","database_id":"00000000-0000-4000-8000-000000000001"}
  ],
  "durable_objects": {"bindings":[{"name":"OBJECTS","class_name":"WorkerObject"}]},
  "migrations": [{"tag":"v1","new_sqlite_classes":["WorkerObject"]}]
}
```

### guest/make.py

```python
from pathlib import Path
import json, hashlib
data = Path('probe.txt').read_bytes()
if hashlib.sha256(data).hexdigest() != 'c1bb322c115aebd102ef1fee525dc1b811c4ad0e3c5cae82e5fb5674e0d0b0ba':
    raise SystemExit("Unexpected jOOQ fixture digest")
rows = [line.split('\t') for line in data.decode().splitlines() if line.startswith("ROW\t")]
if len(rows) != 14:
    raise SystemExit("Incomplete jOOQ fixture")
with Path("Sql.g.cs").open("w") as f:
    f.write("namespace SqliteProbe;\ninternal static class Sql\n{\n")
    f.write("    internal static (string Key, string Text, object[] Args, string Expected)[] Cases => [\n")
    for _, key, sql, expected, *args in rows:
        values = [int(a[1:]) if a.startswith("i") else a[1:] for a in args]
        f.write("        (" + ", ".join(map(json.dumps,(key,sql,values,expected))) + "),\n")
    f.write("    ];\n}\n")
```

### guest/Worker.cs

```csharp
using System.Text.Json;
using System.Text.Json.Serialization;
using SharpFlare;

namespace SqliteProbe;

public sealed record Row(int I, int? N, int Running, string History);

[JsonSerializable(typeof(Row))]
internal sealed partial class RowJsonContext : JsonSerializerContext;

public static class Fixture
{
    public const string Drop = "DROP TABLE IF EXISTS t";
    public const string Ddl = "CREATE TABLE t(id INTEGER PRIMARY KEY, n INTEGER NOT NULL)";
    public const string Insert = "INSERT INTO t VALUES (?, ?)";
    public const string Upsert = Insert + " ON CONFLICT(id) DO UPDATE SET n=excluded.n RETURNING id,n";
    public const string Query = """
        WITH RECURSIVE seq(i) AS (VALUES(1) UNION ALL SELECT i+1 FROM seq WHERE i<?)
        SELECT i AS I,t.n AS N,sum(t.n) OVER(ORDER BY i ROWS UNBOUNDED PRECEDING) AS Running,
          (SELECT json_group_array(q.n ORDER BY q.id) FROM t q WHERE q.id<=s.i) AS History
        FROM seq s LEFT JOIN t ON t.id=s.i ORDER BY i
        """;

    public static CfResponse Rows(IReadOnlyList<JsonElement> rows, string tx)
    {
        var text = tx;
        foreach (var r in rows)
        {
            var x = r.Deserialize(RowJsonContext.Default.Row)!;
            text += $"|{x.I}:{x.N?.ToString(System.Globalization.CultureInfo.InvariantCulture) ?? "-"}:{x.Running}:{x.History}";
        }
        return CfResponse.OkText(text);
    }
}

[DurableObject("WorkerObject")]
public sealed class WorkerObject : DurableObjectBase
{
    public override Task<CfResponse> FetchAsync(CfRequest request)
    {
        var sql = State.Storage.Sql;
        if (request.Path == "/do/replay")
        {
            return Replay.RunAsync((q, a) => Task.FromResult(sql.Exec(q, a).Rows));
        }
        if (request.Path == "/do/run")
        {
            sql.Exec(Fixture.Drop);
            sql.Exec(Fixture.Ddl);
            sql.Exec(Fixture.Insert, 1, 1);
            sql.Exec(Fixture.Insert, 2, 3);
            sql.Exec(Fixture.Upsert, 1, 2);
        }
        return Task.FromResult(Fixture.Rows(sql.Exec(Fixture.Query, 3).Rows, "do"));
    }
}

[Worker]
public sealed class Worker : WorkerEntrypoint
{
    public override async Task<CfResponse> FetchAsync(CfRequest request, CfEnv env, CfExecutionContext ctx)
    {
        if (request.Path == "/ready")
        {
            return CfResponse.OkText("AOT");
        }
        if (request.Path.StartsWith("/do/", StringComparison.Ordinal))
        {
            using var ns = env.GetDurableObject("OBJECTS");
            using var stub = ns.GetByName("a");
            return await stub.FetchAsync(request);
        }
        using var db = env.GetD1("DB");
        if (request.Path == "/d1/replay")
        {
            return await Replay.RunAsync(async (q, a) =>
            {
                using var stmt = db.Prepare(q);
                if (a.Length == 0)
                {
                    return (await stmt.AllAsync()).Results;
                }
                using var bound = stmt.Bind(a);
                return (await bound.AllAsync()).Results;
            });
        }
        var label = "d1";
        if (request.Path == "/d1/run")
        {
            await db.Prepare(Fixture.Drop).RunAsync();
            await db.Prepare(Fixture.Ddl).RunAsync();
            await db.BatchAsync(db.Prepare(Fixture.Insert).Bind(1, 1), db.Prepare(Fixture.Insert).Bind(2, 3));
            await db.Prepare(Fixture.Upsert).Bind(1, 2).AllAsync();
            try
            {
                await db.BatchAsync(db.Prepare(Fixture.Insert).Bind(3, 9), db.Prepare(Fixture.Insert).Bind(1, 0));
                label = "succeeded";
            }
            catch (Exception ex)
            {
                label = ex.Message.Contains("UNIQUE") ? "rollback" : ex.Message;
            }
        }
        return Fixture.Rows((await db.Prepare(Fixture.Query).Bind(3).AllAsync()).Results, label);
    }
}
```

### guest/Replay.cs

```csharp
using System.Text.Json;
using SharpFlare;

namespace SqliteProbe;

internal static class Replay
{
    internal static async Task<CfResponse> RunAsync(Func<string, object[], Task<IReadOnlyList<JsonElement>>> run)
    {
        await run("DROP TABLE IF EXISTS t", []);
        await run("CREATE TABLE t(id integer primary key,g text not null,v integer)", []);
        await run("INSERT INTO t VALUES(1,'A',4),(2,'A',7),(3,'A',7),(4,'B',null),(5,'B',3)", []);
        var passed = new List<string>();
        foreach (var (key, text, args, expected) in Sql.Cases)
        {
            if (key == "upsert")
            {
                await run("UPDATE t SET v=8 WHERE id=2", []);
            }
            if (key == "savepoint")
            {
                await run("INSERT INTO t VALUES(6,'C',1)", []);
            }
            var rows = await run(text, args);
            var list = new List<string>();
            foreach (var row in rows)
            {
                var values = new List<string>();
                foreach (var field in row.EnumerateObject())
                {
                    var v = field.Value;
                    values.Add(v.ValueKind == JsonValueKind.String ? v.GetString()! : v.GetRawText());
                }
                list.Add("[" + string.Join(", ", values) + "]");
            }
            var actual = "[" + string.Join(", ", list) + "]";
            if (actual != expected)
            {
                return CfResponse.OkText(key + " mismatch " + actual + " vs " + expected);
            }
            passed.Add(key);
        }
        return CfResponse.OkText(string.Join(",", passed));
    }
}
```

### control/hosts.mjs

```js
import vectors from "./vectors.json";

async function vector(sql,path,db) {
  const id = path.split("/").pop();
  const c = vectors.cases.find(item=>item.id===id);
  if (!c) return new Response("unknown",{status:404});
  for (const t of ["a","b","t","k","mirror"]) await sql("DROP TABLE IF EXISTS "+t);
  for (const q of vectors.fixture) await sql(q);
  if (id==="V-TRANSACTION" || id==="V-SAVEPOINT") {
    return Response.json(await caught(()=>sql(c.setup[0])));
  }
  if (id==="V-SCHEMA" && db) {
    const result=await db.batch([...c.setup,c.sql].map(q=>db.prepare(q)));
    return Response.json(result.at(-1).results.map(r=>Object.values(r)));
  }
  for (const q of c.setup) await sql(q);
  const raw=await sql(c.sql,...c.binds);
  if (id==="V-ARITHMETIC") {
    const p="(+CAST(? AS INTEGER))";
    const adapted=await sql(`SELECT ${p} / ${p}, ${p} / 0, ${p} << 1`,...c.binds.map(String));
    return Response.json({raw,adapted});
  }
  return Response.json(raw);
}
import { DurableObject } from "cloudflare:workers";
const schema = [
["strict","CREATE TABLE q(a INTEGER PRIMARY KEY,b TEXT NOT NULL,c INTEGER AS(length(b)) STORED) STRICT, WITHOUT ROWID"],
["insert","INSERT INTO q(a,b) VALUES(1,'abc'),(2,'def') RETURNING *"],
["partial","CREATE UNIQUE INDEX q_idx ON q(lower(b)) WHERE c>0"],
["trigger","CREATE TRIGGER validate_q BEFORE INSERT ON q WHEN NEW.b='invalid' BEGIN SELECT RAISE(ABORT,'invalid'); END"],
["abort","INSERT INTO q(a,b) VALUES(3,'invalid')"],
["view","CREATE VIEW v AS SELECT a,b,c FROM q WHERE c>0"],
["materialized","WITH c AS MATERIALIZED (SELECT * FROM v) SELECT a FROM c WHERE (a,b)>(1,'abc') ORDER BY a"],
["updateFrom","UPDATE q SET b=x.label FROM (SELECT 1 AS a,'jkl' AS label) AS x WHERE x.a=q.a RETURNING a,b"],
["right","SELECT t.a,x.n FROM q t RIGHT JOIN (SELECT 3 AS n) x ON t.a=x.n"],
["full","SELECT t.a,x.n FROM q t FULL OUTER JOIN (SELECT 3 AS n) x ON t.a=x.n ORDER BY t.a NULLS LAST"],
["filter","SELECT count(*) FILTER(WHERE a=2) OVER(ORDER BY c GROUPS CURRENT ROW EXCLUDE CURRENT ROW) FROM q ORDER BY a"],
["unionAll","SELECT a FROM q UNION ALL SELECT a FROM q WHERE a=2 ORDER BY a"],
["jsonEach","SELECT key,value FROM json_each('[1,null,3]') ORDER BY key"],
["jsonb","SELECT typeof(jsonb('[1]')), json_extract(jsonb('[1]'),'$[0]')"],
["math","SELECT sqrt(9),power(2,4),pi()>3"],
["fts","CREATE VIRTUAL TABLE ft USING fts5(b)"],
["ftsInsert","INSERT INTO ft(b) VALUES ('abc def')"],
["ftsQuery","SELECT b FROM ft WHERE ft MATCH 'abc'"],
["rtree","CREATE VIRTUAL TABLE rt USING rtree(id,x,y)"],
["percentile","SELECT median(a) FROM q"],
["regexp","SELECT 'abc' REGEXP 'b'"],
["series","SELECT value FROM generate_series(1,3)"],
["temp","CREATE TEMP TABLE x(i)"],
["fk","PRAGMA foreign_keys"],
["tableXInfo","PRAGMA table_xinfo(q)"],
["qplan","EXPLAIN QUERY PLAN SELECT * FROM q WHERE a=1"],
["tableList","PRAGMA table_list"],
["version","PRAGMA user_version"],
["compile","PRAGMA compile_options"],
["bind100","SELECT 1 IN ("+Array(100).fill("?").join(",")+")",...Array(100).fill(1)],
["bind101","SELECT 1 IN ("+Array(101).fill("?").join(",")+")",...Array(101).fill(1)],
["ordered","SELECT ?2, ?1, ?2",1,2],
["alter","ALTER TABLE q ADD COLUMN d TEXT"],
["delete","DELETE FROM q WHERE a=2 RETURNING a"],
["alterDrop","ALTER TABLE q DROP COLUMN d"],
["rename","ALTER TABLE q RENAME COLUMN b TO b2"],
["types","SELECT typeof(?),typeof(?),typeof(?),typeof(?)",1,1.5,"abc",new Uint8Array([1,2]).buffer],
["batch","SELECT 1; SELECT 2"],
];
const scalar = [
...[
  "power(2,4)","pow(2,4)","sqrt(9)","log(10)",
  "log10(10)","ln(1)","pi()","abs(-1)",
  "ceil(1.5)","ceiling(1.5)","floor(1.5)","trunc(1.5)",
  "mod(9,2)","cos(0)","exp(1)","radians(0)",
  "lower('A')","length('x')","concat('a','b')","concat_ws('-','a','b')",
  "octet_length('a')","unhex('00') IS NOT NULL","substring('abc',2)","sign(-3)",
  "round(1.2)","typeof(1)","typeof(TRUE)","iif(1, 'x', 'y')",
  "timediff('2025-12-01','2025-12-02')","row_number() OVER()","json_array(1,2,3)","json_pretty('[1]')",
  "json_valid('[1]',6)","json_extract('[1]','$[0]')","unicode('C')","sqlite_source_id()",
  "last_insert_rowid()","changes()","total_changes()","sqlite_compileoption_used('RTREE')",
  "soundex('ab')","randomblob(3) is not null","unistr('x')"
].map(s=>[s,"SELECT "+s]),
["bound","SELECT typeof(?),typeof(CAST(? AS INTEGER)),?/2,CAST(? AS INTEGER)/2,? IS TRUE, json_array(?,CAST(? AS INTEGER))",3,3,3,3,1,1,1],
["ctas","CREATE TABLE i AS SELECT 1 AS x"],
["affinity","CREATE TABLE j(x INTEGER) STRICT"],
["ia","INSERT INTO j(x) VALUES(?) RETURNING typeof(x),x",1],
["text","INSERT INTO j(x) VALUES(?) RETURNING typeof(x),x","9007199254740993"],
["textcast","SELECT typeof(x), CAST(x AS TEXT) FROM j ORDER BY x"],
["st","SELECT value FROM json_each('[1,2,3]')"],
["dbList","PRAGMA database_list"],
["q","PRAGMA quick_check"],
["fk","PRAGMA foreign_keys=OFF"],
["fk2","PRAGMA foreign_keys"],
["tr","PRAGMA recursive_triggers"],
["cache","PRAGMA cache_size"],
["maxcol","SELECT "+Array(101).fill("1").join(",")],
["doubled","SELECT ?1+?1",2],
["qx","SELECT ?1 IS ?2",null,null],
["tm","CREATE TEMP VIEW tmp AS SELECT 1"],
["fts5","CREATE VIRTUAL TABLE f USING fts5(x, tokenize='trigram')"],
["rtree","CREATE VIRTUAL TABLE r USING rtree(i,x,y)"],
["r1","INSERT INTO r VALUES(1,3,4)"],
["r2","SELECT i FROM r WHERE y>=4"],
];

async function sample(sql,path) {
  const result={};
  for (const [k,q,...args] of path.endsWith("/schema") ? schema : scalar) {
    result[k]=await caught(()=>sql(q,...args));
  }
  return Response.json(result);
}
const ddl = "CREATE TABLE t(id INTEGER PRIMARY KEY, n INTEGER NOT NULL)";
const ins = "INSERT INTO t VALUES (?, ?)";
const up = ins+" ON CONFLICT(id) DO UPDATE SET n=excluded.n RETURNING id,n";
const scan = "SELECT id,n FROM t ORDER BY id";
const complex = `WITH RECURSIVE seq(i) AS (
  VALUES(1) UNION ALL SELECT i+1 FROM seq WHERE i<?
) SELECT i,t.n,sum(t.n) OVER(ORDER BY i ROWS UNBOUNDED PRECEDING),
  (SELECT json_group_array(q.n ORDER BY q.id) FROM t q WHERE q.id<=s.i)
  FROM seq s LEFT JOIN t ON t.id=s.i ORDER BY i`;
const types = "SELECT 1 AS x, 1.0 AS x, ? AS b, ? AS z, ? AS txt";
const args = [new Uint8Array([0,127,255]).buffer,null,"中' or 1=1 --"];
const big = "SELECT 9007199254740993 AS n, CAST(9007199254740993 AS TEXT) AS t";
async function caught(fn) {
  try { return await fn(); } catch(e) { return String(e.message); }
}
async function run(sql, batch) {
  await sql("DROP TABLE IF EXISTS t");
  await sql(ddl);
  const version = await caught(()=>sql("SELECT sqlite_version()"));
  const ok = await batch([[ins,1,1],[ins,2,3]]);
  const ret = await sql(up,1,2);
  const bad = await caught(() => batch([[ins,3,9],[ins,1,0]]));
  const rows = await sql(scan);
  const query = await sql(complex,3);
  const begin = await caught(()=>sql("BEGIN"));
  const save = await caught(()=>sql("SAVEPOINT s"));
  const large = await caught(()=>sql(big));
  return {version,ok,ret,bad,rows,query,begin,save,large};
}
function out(data) {
  return new Response(JSON.stringify(data, (_,v) =>
    v instanceof ArrayBuffer ? Array.from(new Uint8Array(v)) : v));
}
export class Probe extends DurableObject {
  async fetch(req) {
    const st = this.ctx.storage;
    const sql = (q,...a) => Array.from(st.sql.exec(q,...a).raw());
    if (req.url.includes("/vector/")) return vector(sql,req.url);
    if (!req.url.endsWith("/run")) return sample(sql,req.url);
    const r = await run(sql, statements=>st.transactionSync(()=>
      statements.map(([q,...a])=>{ sql(q,...a); return sql("SELECT changes()")[0][0]; })));
    sql("UPDATE t SET n=n WHERE id=2");
    r.changes = sql("SELECT changes()");
    const cur = st.sql.exec(types,...args);
    r.types = [cur.columnNames,...cur.raw()];
    return out(r);
  }
}
export default {
  async fetch(req,{DB,OBJECTS}) {
    const path = new URL(req.url).pathname;
    if (path === "/ready") return new Response("OK");
    if (path.startsWith("/do/")) return OBJECTS.getByName(path).fetch(req);
    const prep = (q,...a) => a.length ? DB.prepare(q).bind(...a) : DB.prepare(q);
    const sql = (...a) => prep(...a).raw();
    if (path.startsWith("/d1/vector/")) return vector(sql,path,DB);
    if (path === "/d1/schema" || path === "/d1/scalar") return sample(sql,path);
    if (path !== "/d1/run") return new Response("unknown",{status:404});
    const r = await run(sql, async stmts=>
      (await DB.batch(stmts.map(a=>prep(...a)))).map(x=>x.meta.changes));
    r.types = await prep(types,...args).raw({columnNames:true});
    const s = DB.withSession("first-primary");
    r.bookmark = [s.getBookmark() !== null];
    await s.prepare(scan).all();
    r.bookmark.push(s.getBookmark() !== null);
    return out(r);
  }
}
```

### verify.py

```python
from pathlib import Path
from urllib.request import urlopen
from urllib.error import URLError
import json, os, signal, subprocess, time

def same(actual, expected):
    if actual != expected:
        raise SystemExit((actual, expected))

def run(directory, port, test):
    def read(path):
        with urlopen("http://127.0.0.1:" + str(port) + "/" + path, timeout=10) as r:
            same(r.status, 200)
            return r.read().decode()
    args = ["../node_modules/.bin/wrangler", "dev", "--local", "--no-latest",
            "--ip", "127.0.0.1", "--port", str(port), "--inspector-port",
            str(port+1), "--persist-to", "./state", "--no-show-interactive-dev-session"]
    with open(directory + ".log","w") as log:
        proc = subprocess.Popen(args, cwd=directory, start_new_session=True,
                                stdout=log, stderr=subprocess.STDOUT)
        try:
            for _ in range(120):
                if proc.poll() is not None:
                    raise SystemExit("Wrangler exited. Check " + directory + ".log")
                try:
                    same(read("ready"), "AOT" if directory == "guest" else "OK")
                    break
                except URLError:
                    time.sleep(0.25)
            else:
                raise SystemExit("Wrangler readiness timeout")
            test(read)
        finally:
            if proc.poll() is None:
                os.killpg(proc.pid,signal.SIGINT)
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid,signal.SIGKILL)
                    proc.wait()

def guest(read):
    rows = "|1:2:2:[2]|2:3:5:[2,3]|3:-:5:[2,3]"
    replay = "bind,top,ties,seek,window,cte,sets,anti,nest,upsert,update,delete,state,savepoint"
    for db in ["d1","do"]:
        same(read(db+"/run"), ("rollback" if db == "d1" else "do")+rows)
        same(read(db+"/read"), db+rows)
        same(read(db+"/replay"), replay)
        print(db, "14 C# SQL replay comparisons and typed fixture passed")

def control(read):
    for db in ["d1","do"]:
        def get(group):
            data = json.loads(read(db+"/"+group))
            Path(db+"-"+group+".json").write_text(json.dumps(data, indent=2))
            return data
        a,b,r = get("schema"),get("scalar"),get("run")
        same([len(a),len(b)], [38,64])
        same({k for k,v in a.items() if isinstance(v,str)}, {
            "abort","math","percentile","regexp","series","temp","version","compile","bind101"})
        same({k for k,v in b.items() if isinstance(v,str)}, {
            "power(2,4)","log10(10)","ceiling(1.5)","json_pretty('[1]')","sqlite_source_id()",
            "sqlite_compileoption_used('RTREE')","soundex('ab')","unistr('x')",
            "dbList","cache","maxcol","tm"})
        same(a["full"],[[1,None],[2,None],[None,3]])
        same(a["filter"],[[1],[0]])
        same(a["jsonb"],[["blob",1]])
        same(a["ftsQuery"],[["abc def"]])
        same(a["ordered"],[[2,1,2]])
        same(a["bind100"],[[1]])
        same(b["r2"],[[1]])
        same(b["fk2"],[[1]])
        same(b["bound"],[["real","integer",1.5,1,1,"[1.0,1]"]])
        same(b["textcast"],[["integer","1"],["integer","9007199254740993"]])
        same(r["ok"],[1,1])
        same(r["ret"],[[1,2]])
        same(r["rows"],[[1,2],[2,3]])
        same(r["query"],[[1,2,2,"[2]"],[2,3,5,"[2,3]"],[3,None,5,"[2,3]"]])
        same(r["types"],[["x","x","b","z","txt"],[1,1,[0,127,255],None,"中' or 1=1 --"]])
        same(r["large"],[[9007199254740992,"9007199254740993"]])
        for key,token in {"version":"not authorized","bad":"UNIQUE constraint",
                          "begin":"transaction","save":"transaction"}.items():
            same(token in r[key],True)
        if db=="d1":
            same(r["bookmark"],[False,True])
        else:
            same(r["changes"],[[1]])
        print(db, "control outcomes matched. Inspect JSON for individual returns.")
        cases=json.loads(Path("control/vectors.json").read_text())["cases"]
        same(len(cases),37)
        for c in cases:
            key=c["id"]
            got=json.loads(read(db+"/vector/"+key))
            if key in ("V-SAVEPOINT","V-TRANSACTION"):
                same(isinstance(got,str) and "transaction" in got,True)
            elif key=="V-ARITHMETIC":
                same(got["raw"],[[2.5,None,6]])
                same(got["adapted"],c["rows"])
            else:
                same((key,got), (key,c["rows"]))
        print(db,"37 vectors checked including two explicit SQL control denials")

run("guest",28909,guest)
run("control",28911,control)
```
