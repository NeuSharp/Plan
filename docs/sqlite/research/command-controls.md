# Command ownership and completion on local SQLite

On 2026-12-20 two runs of a disposable macOS arm64 Native AOT executable produced identical [observations](#observations). SDK 11.0.101, C# 15, Microsoft.Data.Sqlite 11.0.1, SQLitePCLRaw 3.0.5 and bundled SQLite 3.53.4 match the [earlier AOT control](native-probe.md). This exercise uses the raw provider. The cancellation and mapping controls deliberately inject a signal or error, then drain or roll back explicitly. The harness does not implement a Kx executor.

## Required transfers to Kx

Register the following case IDs with their owners. Preserve the raw control separately. Use both managed and actual published binary variants in the [consumer matrix](../acceptance/consumer.md) and apply the [evidence key](../product-ci.md) to every variant and step. The implementations and product tests belong to Kx. These source snippets only reproduce the baseline outside the product.

| ID and owner | Product fixture and decisive check |
| --- | --- |
| NC-REBIND · [SQ-LOCAL](../tasks/SQ-LOCAL.md) | Replay the three arrays below as four rows with three repeated labels. Compare typed values by ordinal, including all-NULL and empty values. Fresh variant must create, explicitly prepare, execute and dispose 4/4/4/4 business commands. Retained variant on one live lease must record 1/1/4/1 after closing twice. Both bind 12 slots and close four readers. Count lease probes and helper queries separately. |
| NC-INVALIDATE · [SQ-CORE](../tasks/SQ-CORE.md) | For each of changed inline, codec, slot count, projection, timeout, profile, transaction and schema, execute once, alter one dimension, then execute the legal new plan. Require two creates, two prepares and two releases after close. A stale scope, ended borrowed transaction, detached execution or closed and reopened connection must reject the old owner with zero new SQL. Test a listener throwing after prepare and during fetch. Each acquired handle closes once. |
| NC-REOPEN · SQ-LOCAL | Reopen the same managed connection as in the program. The raw stale query could count the new table. Assert the Kx context detects Closed even if the handle is already Open at its next call. A new context obtains zero. Check observer removal on dispose. |
| NC-BOUNDARY · [SQ-PARSER](../tasks/SQ-PARSER.md) | The raw reader below executed a write on dispose and hid the next constraint error. An unexpected second statement must fail validation before any dispatch. In an explicit list, preflight all statements, prepare a dependent query only after its CREATE, keep a trigger body intact and report the precise failing index. A frozen old one-column projection must detect a second column after ALTER even on an empty set. |
| NC-CURSOR · SQ-LOCAL | With a live reader, reject a competing terminal on the lease before dispatch. Complete the first reader normally. Repeat with early disposal, discard the incomplete handle and prove a new query works. Record one guard release per acquisition and zero live readers on exit. |
| NC-CANCEL · SQ-LOCAL | A pre-cancelled write dispatches zero SQL. Provider `Cancel()` in the control still allowed a second row. Trigger product cancellation after the first row. Stop callbacks, clean up and verify the next invocation is unaffected. For DML RETURNING in an owned transaction drain the remaining result and roll back. For a mapper failure after autocommit verify the inserted rows persist. Repeat under the NC-LATE lock and preserve the first exception plus completion errors. |
| NC-NEST · [SQ-TX](../tasks/SQ-TX.md) | Check ABORT, FAIL and full ROLLBACK using exact IDs and autocommit in the program. Include failure inside an atomic repeated-bind batch and standalone FAIL read back independently. After engine-driven rollback invalidate parent and child even while provider objects still match. After a deferred FK commit error 19/787 roll back the active owner. Confirm shadowed manual savepoints and both nested rollback directions. |
| NC-LATE · SQ-LOCAL | With DELETE journal and a second deferred read transaction, the RETURNING row 3 precedes error 5/5 on the next read. Require both steps for a full read, a single-row terminal and early consumer exit. The write failed. Never expose success from just that first row. Verify IDs 1,2 from a fresh connection after the lock clears. |
| NC-LOCK · SQ-TX | Use the file block below with one-second provider timeout, DELETE and WAL, DEFERRED, IMMEDIATE and EXCLUSIVE. After explicit COMMIT fails busy while the transaction remains active, roll it back. Reproduce WAL upgrade error 5/517 with stable reader and new writer snapshots. The application must decide whether to start a fresh transaction. Count one dispatch per requested write and one callback invocation. No library retry. Verify read-only error 8/8. |

SQ-CORE can use an instrumented lease for its own exit. SQ-LOCAL supplies the actual provider evidence to the final join. For NC-BOUNDARY the local owner can test dependent plans independently before the parser is integrated. Keep [transaction evidence](../tasks/SQ-TX.md) separate from a successful control run. A failure before the intended step, missing extended error or leftover locked file fails this fixture. Treat changes on another engine build as an explicit comparison with its recorded source ID and options.

## Performance control

Use [Microsoft's command reuse pattern](https://learn.microsoft.com/en-us/dotnet/standard/data/sqlite/bulk-insert) and [jOOQ's retention API](https://www.jooq.org/doc/3.21/manual/sql-execution/reusing-statements/). Reuse applies to a live prepared command. AOT permits dynamic SQL text. In the separate timing control one published binary selected `v DESC` or `id ASC` at run time with `WHERE id >= $k`, `k=13` and `LIMIT 1`. It returned 60,000 and 13 respectively.

For NC-COST, SQ-LOCAL creates `item(id INTEGER PRIMARY KEY,v INTEGER NOT NULL)` with IDs 1 through 20,000 and `v=3*id` in non-pooled memory. Prepare these two single-statement forms. Use one integer parameter, `k=1+(i%2000)` for zero-based iteration i. Validate the first scalar against `3*k` and the second against `3*(16*k+120)`. In the DSL run, repeated occurrences have separate physical slots with the same value.

```sql
SELECT v FROM item WHERE id=$k
```

```sql
WITH x AS (
  SELECT a.id, sum(b.v) OVER (ORDER BY a.id ROWS UNBOUNDED PRECEDING) AS running
  FROM item a JOIN item b ON b.id=a.id WHERE a.id BETWEEN $k AND $k+15
)
SELECT max(running) AS v FROM x
```

The pinned macOS Native AOT provider run used four warm-up rounds, then 20 rounds rotating the four variants by one place each time. Time all commands, parameter changes, scalar reads, checks and disposal in a round. Create the reused command inside the round. Divide elapsed time by 20,000 point queries or 4,000 window queries. These are medians of round means in microseconds per query.

| Shape | Fresh, implicit | Fresh, explicit Prepare | Reused, implicit | Reused, explicit Prepare |
| --- | ---: | ---: | ---: | ---: |
| Point | 0.8798 | 0.8972 | 0.3290 | 0.3231 |
| Window | 7.8127 | 7.7930 | 3.5807 | 3.5867 |

An explicit call alone did not show consistent benefit. Retaining one command did on this fixture. Measure the full Kx pipeline separately with retention off and on. Keep the same typed inputs, row checks and query count. Record setup costs separately, report per-round allocations and times, p50, p95, paired differences, command counts and all helper calls. Never gate a different machine on the absolute values above. If a benefit is inconclusive, preserve the baseline and the explicit API.

### Query plan regressions

For NC-PLAN, SQ-LOCAL keeps the following independent controls on the same 20,000-row fixture. Provider prepare counts cannot show internal [recompilations](https://sqlite.org/c3ref/c_stmtstatus_counter.html). Record engine source ID and options, typed bindings, values, normalized plan operations and [statement counters](https://sqlite.org/c3ref/stmt_status.html) where available. Keep a missing counter explicitly unavailable. Use counters only for the engine under observation. The following are observations on a separate SQLite 3.55.0 C control with STAT4 and `sqlite3_prepare_v3`. Reset the statement and read and clear each counter after every execution.

1. Compare `SELECT count(*) FROM item WHERE ?1 IS NULL OR id=?1` with a specialized bound predicate `WHERE id=?1` for text `12345`, or no predicate for NULL. Both strategies returned 1 and 20,000 respectively. The OR form took 19,999 full-scan steps on either input. The specialized forms took zero. Specialize only a declared optional condition with the same NULL semantics. Do not transform arbitrary predicates or inline user values.
2. Execute `SELECT v FROM item WHERE id=?1` with consecutive integers 1, 2 and 3. Before the second bind execute `ALTER TABLE item ADD COLUMN other INTEGER`. Expect 3, 6 and 9. Observed reprepare counts were 0, 1 and 0.
3. Create `lookup(id INTEGER PRIMARY KEY,active INTEGER NOT NULL,label TEXT NOT NULL COLLATE NOCASE)`. Populate it with `SELECT id,id%10,printf('item%05d',id) FROM item`. Create `by_label ON lookup(label)` and run `ANALYZE lookup`. For `SELECT count(*) FROM lookup WHERE label LIKE ?1` bind `item12345%`, `%12345`, then `item12345%`. Each returned 1. Full-scan steps were 0, 19,999 and 0.
4. Drop `by_label`. Create `partial_label ON lookup(label) WHERE active=1` and analyze again. Query id for label `item00001` with `active=1`, `active=?1` bound as integer 1 then text 1, and `active=(+CAST(?1 AS INTEGER))` bound as text 1. Keep label bound throughout. All returned id 1. Full-scan steps were 0, 0, 19,999 and 19,999. Adding `active_label ON lookup(active,label)` and reanalyzing reduced the cast variant to zero. Preserve exact transport types. Never add an application index implicitly.

Fail any value or type mismatch. On the pinned fixture fail the optimization claim when a specialized point lookup becomes a table scan. Compare structural operations, never absolute plan text across SQLite versions. Keep the NC-COST timing result separate from these checks.

## Reproduce the correctness control

From Plan on macOS arm64 with SDK 11.0.101 and the [native compiler prerequisites](https://learn.microsoft.com/en-us/dotnet/core/deploying/native-aot/), run the following in a disposable shell. The project is identical to the earlier experiment. The first restore in this environment failed with NU1900 when the package audit service was unreachable. The successful run used the existing verified lock and cached packages via `--source "$HOME/.nuget/packages"` for the locked restore. It makes no claim about a fresh package audit. Normal online reproduction below generates and checks the same lock first. The linker reported two duplicate debug-map entries. No managed AOT or trimming warning was reported.

```sh
set -eu
doc="$PWD/docs/sqlite/research/command-controls.md"
base="$PWD/docs/sqlite/research/native-probe.md"
scratch="$(mktemp -d)"
cd "$scratch"
printf '%s\n' '{"sdk":{"version":"11.0.101","rollForward":"disable"}}' > global.json
test "$(dotnet --version)" = 11.0.101
awk '/^```xml$/ {copy=1; next} /^```$/ {copy=0} copy' "$base" > Controls.csproj
awk '/^```csharp$/ {copy=1; next} /^```$/ {copy=0} copy' "$doc" > Program.cs
dotnet restore -r osx-arm64
shasum -a 256 -c - <<'HASHES'
54f98508f2399a2f15896a60f09093c352c75c56ca0e16ba76e6d9fbacb14bbc  packages.lock.json
HASHES
dotnet restore -r osx-arm64 --locked-mode
dotnet publish -r osx-arm64 -c Release --no-restore
bin/Release/net11.0/osx-arm64/publish/Controls > first.txt
bin/Release/net11.0/osx-arm64/publish/Controls > second.txt
cmp first.txt second.txt
awk '/^```text$/ {copy=1; next} /^```$/ {copy=0} copy' "$doc" > expected.txt
cmp first.txt expected.txt
```

## Observations

```text
sqlite=3.53.4 dynamic=False fk=1
rebind 1 command 1 explicit prepare 4 ordinal checks
overlap InvalidOperationException, Cancel permits second row, early dispose permits fresh execution
early-prepare 1/1
same SELECT * field count 1 -> 2 after ALTER
dispose executed trailing insert and suppressed duplicate
pre-cancel no effect
drained RETURNING cancel + rollback leaves 1, mapping failure + autocommit leaves 1,2,3
abort 19/1555
fail 19/1555
rollback 19/1555
deferred-commit 19/787
duplicate-rebind 19/1555
partial rebind reused prior second value
after-reopen Closed,Open 0
standalone-fail 19/1555
writer-busy 5/5
returning-completion 5/5
explicit-commit 5/5
readonly 8/8
delete-IMMEDIATE 5/5
exclusive-read 5/5
delete-EXCLUSIVE 5/5
wal-IMMEDIATE 5/5
wal-EXCLUSIVE 5/5
wal-upgrade 5/517
file effects 1,2,3
PASS
```

## Disposable program

```csharp
using System.Runtime.CompilerServices;
using Microsoft.Data.Sqlite;
using static SQLitePCL.raw;
if (RuntimeFeature.IsDynamicCodeSupported) throw new Exception("Use the published executable");
static void Check(bool pass, string what)
{
    if (!pass) throw new Exception(what);
}
static SqliteConnection Open(string path, string mode = "ReadWriteCreate")
{
    var db = new SqliteConnection(new SqliteConnectionStringBuilder {
        DataSource = path, Pooling = false, ForeignKeys = true, DefaultTimeout = 1,
        Mode = Enum.Parse<SqliteOpenMode>(mode)
    }.ToString());
    db.Open();
    return db;
}
static SqliteCommand Cmd(SqliteConnection db, string sql)
{
    var q = db.CreateCommand();
    q.CommandText = sql;
    return q;
}
static void Run(SqliteConnection db, string sql)
{
    using var q = Cmd(db, sql);
    q.ExecuteNonQuery();
}
static object? Read(SqliteConnection db, string sql)
{
    using var q = Cmd(db, sql);
    return q.ExecuteScalar();
}
static void Error(string tag, Action action, int primary, int extended)
{
    try { action(); }
    catch (SqliteException e)
    {
        Console.WriteLine($"{tag} {e.SqliteErrorCode}/{e.SqliteExtendedErrorCode}");
        Check(e.SqliteErrorCode == primary && e.SqliteExtendedErrorCode == extended, tag);
        return;
    }
    throw new Exception("expected SQL error at " + tag);
}
static bool Auto(SqliteConnection db) => sqlite3_get_autocommit(db.Handle) != 0;
static string Ids(SqliteConnection db) =>
    (string)Read(db, "SELECT group_concat(id,',' ORDER BY id) FROM t")!;
static string Fresh(string path)
{
    using var db = Open(path);
    return Ids(db);
}
using (var db = Open(":memory:"))
{
    Console.WriteLine($"sqlite={db.ServerVersion} dynamic={RuntimeFeature.IsDynamicCodeSupported} fk={Read(db, "PRAGMA foreign_keys")}");
    using (var q = Cmd(db, "SELECT $p0 AS x, $p1 AS x, $p2 AS x"))
    {
        q.Parameters.Add("$p0", SqliteType.Integer);
        q.Parameters.Add("$p1", SqliteType.Blob);
        q.Parameters.Add("$p2", SqliteType.Text);
        long?[] ints = [long.MinValue, null, long.MaxValue, 0];
        byte[]?[] blobs = [[0, 127, 255], null, [], [1]];
        string?[] texts = ["我'🙂", null, "", "ok"];
        q.Prepare();
        for (int i = 0; i < ints.Length; i++)
        {
            q.Parameters[0].Value = (object?)ints[i] ?? DBNull.Value;
            q.Parameters[1].Value = (object?)blobs[i] ?? DBNull.Value;
            q.Parameters[2].Value = (object?)texts[i] ?? DBNull.Value;
            using var r = q.ExecuteReader();
            Check(r.Read() && r.FieldCount == 3 && Enumerable.Range(0, 3).All(j => r.GetName(j) == "x"), "labels");
            Check(ints[i] == null ? r.IsDBNull(0) : r[0] is long l && l == ints[i], "int");
            Check(blobs[i] == null ? r.IsDBNull(1) : r[1] is byte[] b && b.AsSpan().SequenceEqual(blobs[i]), "blob");
            Check(texts[i] == null ? r.IsDBNull(2) : r[2] is string s && s == texts[i], "text");
            Check(!r.Read(), "extra row");
            r.Close();
            foreach (SqliteParameter slot in q.Parameters) slot.Value = DBNull.Value;
        }
        Console.WriteLine("rebind 1 command 1 explicit prepare 4 ordinal checks");
    }
    using (var q = Cmd(db, "SELECT 1 UNION ALL SELECT 2"))
    {
        using (var r = q.ExecuteReader())
        {
            Check(r.Read(), "first");
            try { q.ExecuteScalar(); throw new Exception("reader overlap permitted"); }
            catch (InvalidOperationException) {}
            q.Cancel();
            Check(r.Read() && r.GetInt64(0) == 2, "cancel");
        }
        using (var r = q.ExecuteReader()) Check(r.Read(), "early");
        Check((long)q.ExecuteScalar()! == 1, "reuse after early dispose");
        Console.WriteLine("overlap InvalidOperationException, Cancel permits second row, early dispose permits fresh execution");
    }
    using (var q = Cmd(db, "SELECT * FROM t"))
    {
        Error("early-prepare", q.Prepare, 1, 1);
        Run(db, "CREATE TABLE t(id INTEGER PRIMARY KEY)");
        q.Prepare();
        using (var r = q.ExecuteReader()) Check(r.FieldCount == 1 && !r.Read(), "empty before DDL");
        Run(db, "ALTER TABLE t ADD COLUMN label TEXT");
        using (var r = q.ExecuteReader()) Check(r.FieldCount == 2 && r.GetName(1) == "label" && !r.Read(), "empty after DDL");
        Console.WriteLine("same SELECT * field count 1 -> 2 after ALTER");
    }
    using (var q = Cmd(db, "SELECT 1 UNION ALL SELECT 2; INSERT INTO t(id) VALUES(1); INSERT INTO t(id) VALUES(1)"))
    {
        using (var r = q.ExecuteReader()) Check(r.Read(), "trailing");
        Check(Ids(db) == "1", "trailing executed");
        Console.WriteLine("dispose executed trailing insert and suppressed duplicate");
    }
    using (var q = Cmd(db, "INSERT INTO t(id) VALUES(2)"))
    {
        using var cts = new CancellationTokenSource();
        cts.Cancel();
        try { q.ExecuteNonQueryAsync(cts.Token).GetAwaiter().GetResult(); throw new Exception("pre-cancel ignored"); }
        catch (OperationCanceledException) {}
        Check(Ids(db) == "1", "pre-cancel effect");
        Console.WriteLine("pre-cancel no effect");
    }
    using (var q = Cmd(db, "INSERT INTO t(id) VALUES(2),(3) RETURNING id"))
    using (var cts = new CancellationTokenSource())
    using (var tx = db.BeginTransaction())
    {
        q.Transaction = tx;
        using (var r = q.ExecuteReader())
        {
            Check(r.Read(), "cancel first");
            cts.Cancel();
            Check(!Auto(db) && cts.IsCancellationRequested, "cancel active");
            Check(r.Read() && !r.Read(), "drain");
        }
        Check(Ids(db) == "1,2,3", "pending");
        tx.Rollback();
    }
    Check(Ids(db) == "1", "cancel rollback");
    using (var q = Cmd(db, "INSERT INTO t(id) VALUES(2),(3) RETURNING id"))
    using (var r = q.ExecuteReader())
    {
        Check(r.Read(), "mapping first");
        try { throw new FormatException("consumer"); }
        catch (FormatException) { Check(r.Read() && !r.Read(), "drain after mapping"); }
    }
    Check(Auto(db) && Ids(db) == "1,2,3", "mapping outcome");
    Run(db, "DELETE FROM t WHERE id > 1");
    Console.WriteLine("drained RETURNING cancel + rollback leaves 1, mapping failure + autocommit leaves 1,2,3");
    using (var tx = db.BeginTransaction())
    {
        Run(db, "INSERT INTO t(id) VALUES(2)");
        tx.Save("s");
        Run(db, "INSERT INTO t(id) VALUES(3)");
        Error("abort", () => Run(db, "INSERT OR ABORT INTO t(id) VALUES(4),(1)"), 19, 1555);
        Check(!Auto(db) && Ids(db) == "1,2,3", "abort state");
        Error("fail", () => Run(db, "INSERT OR FAIL INTO t(id) VALUES(4),(1)"), 19, 1555);
        Check(!Auto(db) && Ids(db) == "1,2,3,4", "fail state");
        tx.Rollback("s");
        tx.Release("s");
        Check(Ids(db) == "1,2", "nested");
        tx.Commit();
    }
    using (var tx = db.BeginTransaction())
    {
        tx.Save("s");
        Run(db, "INSERT INTO t(id) VALUES(3)");
        tx.Release("s");
        tx.Rollback();
    }
    Check(Ids(db) == "1,2", "rollback after release");
    using (var tx = db.BeginTransaction())
    {
        tx.Save("s");
        Error("rollback", () => Run(db, "INSERT OR ROLLBACK INTO t(id) VALUES(5),(1)"), 19, 1555);
        using var marker = db.CreateCommand();
        Check(Auto(db) && marker.Transaction == tx && tx.Connection == db, "provider stale");
    }
    Check(Auto(db) && Ids(db) == "1,2", "rolled back");
    Run(db, "CREATE TABLE c(pid INTEGER REFERENCES t(id) DEFERRABLE INITIALLY DEFERRED)");
    using (var tx = db.BeginTransaction(deferred: true))
    {
        Run(db, "INSERT INTO c VALUES(33)");
        Error("deferred-commit", tx.Commit, 19, 787);
        Check(!Auto(db), "fk active");
        tx.Rollback();
    }
    Check((long)Read(db, "SELECT count(*) FROM c")! == 0, "fk effect");
    Run(db, "SAVEPOINT s");
    using (var marker = db.CreateCommand()) Check(!Auto(db) && marker.Transaction == null, "manual");
    Run(db, "INSERT INTO t(id) VALUES(3)");
    Run(db, "SAVEPOINT s");
    Run(db, "INSERT INTO t(id) VALUES(4)");
    Run(db, "ROLLBACK TO s");
    Run(db, "RELEASE s");
    Check(!Auto(db), "outer alive");
    Run(db, "RELEASE s");
    Check(Auto(db) && Ids(db) == "1,2,3", "manual commit");
    using (var tx = db.BeginTransaction())
    {
        using var q = Cmd(db, "INSERT INTO t(id) VALUES($p0)");
        q.Parameters.AddWithValue("$p0", 4L);
        q.Prepare();
        Check(q.ExecuteNonQuery() == 1, "first write");
        q.Parameters[0].Value = 1L;
        Error("duplicate-rebind", () => q.ExecuteNonQuery(), 19, 1555);
        Check(!Auto(db) && Ids(db) == "1,2,3,4", "earlier write inside");
        tx.Rollback();
    }
    Check(Ids(db) == "1,2,3", "batch rollback");
    using (var q = Cmd(db, "SELECT $p0, $p1"))
    {
        q.Parameters.AddWithValue("$p0", 1L);
        q.Parameters.AddWithValue("$p1", 2L);
        q.Prepare();
        using (var r = q.ExecuteReader()) Check(r.Read() && r.GetInt64(1) == 2, "complete");
        q.Parameters[0].Value = 3L;
        using (var r = q.ExecuteReader()) Check(r.Read() && r.GetInt64(0) == 3 && r.GetInt64(1) == 2, "stale");
        Console.WriteLine("partial rebind reused prior second value");
    }
    using (var retained = Cmd(db, "SELECT count(*) FROM t"))
    {
        retained.Prepare();
        Check((long)retained.ExecuteScalar()! == 3, "old count");
        var states = new List<string>();
        db.StateChange += (_, e) => states.Add(e.CurrentState.ToString());
        db.Close();
        db.Open();
        Check(string.Join(",", states) == "Closed,Open", "connection transitions");
        Run(db, "CREATE TABLE t(id INTEGER PRIMARY KEY)");
        Check((long)retained.ExecuteScalar()! == 0, "old query read new connection");
        Console.WriteLine("after-reopen Closed,Open 0");
    }
}
var dir = Directory.CreateTempSubdirectory("db-controls-");
string path = Path.Combine(dir.FullName, "probe.db");
try
{
    using (var db = Open(path))
    {
        Check((string)Read(db, "PRAGMA journal_mode=DELETE")! == "delete", "delete");
        Run(db, "CREATE TABLE t(id INTEGER PRIMARY KEY)");
        Run(db, "INSERT INTO t VALUES(1)");
        Error("standalone-fail", () => Run(db, "INSERT OR FAIL INTO t VALUES(2),(1)"), 19, 1555);
        Check(Fresh(path) == "1,2" && Auto(db), "partial persisted");
        using var second = Open(path);
        using (var tx = db.BeginTransaction())
        {
            Run(db, "INSERT INTO t VALUES(3)");
            Error("writer-busy", () => Run(second, "INSERT INTO t VALUES(4)"), 5, 5);
            Check(Ids(db) == "1,2,3" && Ids(second) == "1,2", "writer ownership");
            tx.Rollback();
        }
        using (var reader = second.BeginTransaction(deferred: true))
        {
            Check(Ids(second) == "1,2", "file reader");
            using (var cmd = Cmd(db, "INSERT INTO t VALUES(3) RETURNING id"))
            using (var r = cmd.ExecuteReader())
            {
                Check(r.Read() && r.GetInt64(0) == 3, "returning first");
                Error("returning-completion", () => r.Read(), 5, 5);
            }
            using var tx = db.BeginTransaction();
            Run(db, "INSERT INTO t VALUES(3)");
            Error("explicit-commit", tx.Commit, 5, 5);
            Check(!Auto(db), "busy active");
            tx.Rollback();
            reader.Rollback();
        }
        Check(Fresh(path) == "1,2", "busy effects");
        using (var ro = Open(path, "ReadOnly")) Error("readonly", () => Run(ro, "INSERT INTO t VALUES(4)"), 8, 8);
        foreach (var journal in new[] { "delete", "wal" })
        {
            Check((string)Read(db, "PRAGMA journal_mode=" + journal)! == journal, "journal");
            foreach (var mode in new[] { "DEFERRED", "IMMEDIATE", "EXCLUSIVE" })
            {
                Run(db, "BEGIN " + mode);
                Check(!Auto(db), "begin");
                if (mode == "EXCLUSIVE" && journal == "delete")
                    Error("exclusive-read", () => Ids(second), 5, 5);
                else
                    Check(Ids(second) == "1,2", "reader visibility");
                if (mode == "DEFERRED")
                {
                    Run(second, "INSERT INTO t VALUES(6)");
                    Check(Ids(db) == "1,2,6", "deferred first read");
                    Run(db, "END");
                    Run(second, "DELETE FROM t WHERE id=6");
                }
                else
                {
                    Error(journal + "-" + mode, () => Run(second, "INSERT INTO t VALUES(6)"), 5, 5);
                    Run(db, "ROLLBACK");
                }
                Check(Auto(db) && Fresh(path) == "1,2", "manual poststate");
            }
        }
        using (var snapshot = second.BeginTransaction(deferred: true))
        {
            Check(Ids(second) == "1,2", "wal start");
            Run(db, "INSERT INTO t VALUES(3)");
            Check(Ids(second) == "1,2" && Fresh(path) == "1,2,3", "wal snapshot");
            Error("wal-upgrade", () => Run(second, "INSERT INTO t VALUES(4)"), 5, 517);
            Check(!Auto(second), "snapshot active");
            snapshot.Rollback();
        }
        Check(Ids(second) == "1,2,3", "wal refresh");
    }
    Check(Fresh(path) == "1,2,3", "reopen");
    Console.WriteLine("file effects 1,2,3");
}
finally { Directory.Delete(dir.FullName, recursive: true); }
Console.WriteLine("PASS");
```
