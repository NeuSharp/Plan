# Local C# Native AOT experiment

On 2026-12-19 a disposable `osx-arm64` executable tested two hypotheses.
First, an ahead-of-time compiled .NET consumer can run a parameterized
SQLite transaction, roll back to a savepoint and read duplicate result
labels by ordinal. Second, SQL and ordered values extracted from the
[jOOQ experiment](jooq-probe.md) can reproduce its 14 successful result
vectors on a different SQLite build. Both checks passed.

The host used SDK 11.0.101, C# 15, Microsoft.Data.Sqlite 11.0.1,
SQLitePCLRaw 3.0.5, Native AOT compiler 11.0.1 and bundled SQLite 3.53.4.
Java used Xerial SQLite 3.55.0.0. The native process printed the following.

```text
SQLite=3.53.4 dynamic=False
x=3 x=9007199254740993 x=00FF
x=6 x=9007199254740993 x=00FF
bind top ties seek window cte sets anti nest upsert update delete state savepoint
```

The first upsert returned id 2 and value 8 on a strict table. Rolling back
the savepoint restored the original values, as shown by the running sums 3
and 6. All three columns reported the name `x`. A 64-bit integer greater
than 2^53 and the bytes `00 FF` survived by ordinal. The second table
replayed the numbered results from Java. We separately executed an outer
rollback on extended error 1555 and a successful outer commit after inner
rollback, then compared committed rows against the Java expectations. See
[Microsoft.Data.Sqlite transactions](https://learn.microsoft.com/en-us/dotnet/standard/data/sqlite/transactions)
and [type mappings](https://learn.microsoft.com/en-us/dotnet/standard/data/sqlite/types).

These observations are limited to a local provider. The C# program reused
rendered Java SQL, compared the nested JSON wire text and checked the
returned rows on these small fixed inputs. Kx query generation, C# DSL
parity, generated materializers, WebAssembly, D1 and Durable Objects still
need independent evidence. The first Java default-profile upsert mismatch
stays in the JVM experiment. Recreate its row-2 post-state directly before
the corrected native-returning statement in the 14 replayed results. See the
[Worker probe](wrangler-probe.md) for separate WebAssembly evidence.

The native publish exited successfully. The Apple toolchain diagnosed
`xcodebuild` discovery with Command Line Tools selected, duplicate debug
map entries and missing cached Clang modules. Debug information may be
incomplete. There were no managed AOT or trimming warnings in this run.
One subsequent repeat exited during native code generation without an
explanation. The unchanged publish command then succeeded and the executable
matched all rows. Keep the publish log, exit status and executable run together.

## Reproduce

Continue in the same shell after the [JVM steps](jooq-probe.md), with
`plan` and `probe` still set. The host needs the
[Native AOT build prerequisites](https://learn.microsoft.com/en-us/dotnet/core/deploying/native-aot/).
The first restore creates a disposable lock file. Compare dependency versions
and its digest before running the locked build. Run the published binary
directly alongside the native SQLite library.

```sh
set -eu
cd "$probe"
mkdir replay
cd replay
doc="$plan/docs/sqlite/research/native-probe.md"
awk '/^```xml$/ {copy=1; next} /^```$/ {copy=0} copy' "$doc" > Replay.csproj
awk '/^```csharp$/ {copy=1; next} /^```$/ {copy=0} copy' "$doc" > Program.cs
test "$(dotnet --version)" = 11.0.101
dotnet restore -r osx-arm64
shasum -a 256 -c - <<'HASHES'
54f98508f2399a2f15896a60f09093c352c75c56ca0e16ba76e6d9fbacb14bbc  packages.lock.json
HASHES
dotnet restore -r osx-arm64 --locked-mode
dotnet publish -r osx-arm64 --no-restore -c Release
bin/Release/net11.0/osx-arm64/publish/Replay ../probe.txt
```

### Disposable project

```xml
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net11.0</TargetFramework>
    <LangVersion>15.0</LangVersion>
    <OutputType>Exe</OutputType>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
    <PublishAot>true</PublishAot>
    <TreatWarningsAsErrors>true</TreatWarningsAsErrors>
    <RestorePackagesWithLockFile>true</RestorePackagesWithLockFile>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="Microsoft.Data.Sqlite" Version="11.0.1"/>
  </ItemGroup>
</Project>
```

### Disposable program

The digest guard restricts the input to the exact JVM transcript. It
contains only numeric and single-letter binds. Every question mark in
this particular transcript's SQL is a parameter. The program maps each
occurrence to a [named parameter](https://learn.microsoft.com/en-us/dotnet/standard/data/sqlite/parameters).
String splitting breaks for arbitrary SQL containing quotes or comments.
The product must emit slots during AST traversal, and its
[differential suite](../acceptance/oracle.md) must compare typed cells.

```csharp
using System.Security.Cryptography;
using System;
using Microsoft.Data.Sqlite;
using System.Runtime.CompilerServices;
var bytes = File.ReadAllBytes(args.Single());
if (Convert.ToHexStringLower(SHA256.HashData(bytes)) != "c1bb322c115aebd102ef1fee525dc1b811c4ad0e3c5cae82e5fb5674e0d0b0ba")
    throw new Exception("unexpected probe");
if (RuntimeFeature.IsDynamicCodeSupported) throw new Exception("expected Native AOT");
using var db = new SqliteConnection("Data Source=:memory:");
db.Open();
using var q = db.CreateCommand();
q.CommandText = "select sqlite_version()";
Console.WriteLine($"SQLite={q.ExecuteScalar()} dynamic={RuntimeFeature.IsDynamicCodeSupported}");
q.CommandText = "create table t(id integer primary key,v integer) strict; insert into t values(2,3),(5,3)";
q.ExecuteNonQuery();
using var tx = db.BeginTransaction(deferred: false);
q.Transaction = tx;
tx.Save("n");
q.CommandText = "insert into t values ($p0,$p1) on conflict(id) do update set v=t.v+excluded.v returning id,v";
q.Parameters.AddWithValue("$p0", 2L);
q.Parameters.AddWithValue("$p1", 5L);
using (var r = q.ExecuteReader())
{
    if (!r.Read() || r.GetInt64(0) != 2 || r.GetInt64(1) != 8 || r.Read()) throw new Exception("upsert");
}
tx.Rollback("n");
tx.Release("n");
tx.Commit();
q.Transaction = null;
q.Parameters.Clear();
q.CommandText = "select sum(v) over(order by id) as x, $p0 as x, $p1 as x from t order by id";
q.Parameters.AddWithValue("$p0", 9007199254740993L);
q.Parameters.AddWithValue("$p1", new byte[] { 0, 255 });
using (var rows = q.ExecuteReader())
{
    for (long n = 3; n <= 6; n += 3)
    {
        if (!rows.Read() || rows.GetInt64(0) != n || rows.GetInt64(1) != 9007199254740993L ||
            !rows.GetFieldValue<byte[]>(2).AsSpan().SequenceEqual(new byte[] { 0, 255 })) throw new Exception("result");
        Console.WriteLine($"{rows.GetName(0)}={n} {rows.GetName(1)}={rows[1]} {rows.GetName(2)}={Convert.ToHexString((byte[])rows[2])}");
    }
    if (rows.Read()) throw new Exception("extra");
}
q.Parameters.Clear();
q.CommandText = "drop table t; create table t(id integer primary key,g text not null,v integer);"
    + "insert into t values(1,'A',4),(2,'A',7),(3,'A',7),(4,'B',null),(5,'B',3)";
q.ExecuteNonQuery();
var cases = new List<string>();
foreach (var line in System.Text.Encoding.UTF8.GetString(bytes).Split('\n').Where(l => l.StartsWith("ROW\t", StringComparison.Ordinal)))
{
    var a = line.Split('\t');
    cases.Add(a[1]);
    q.Parameters.Clear();
    if (a[1] == "upsert")
    {
        q.CommandText = "update t set v=8 where id=2";
        if (q.ExecuteNonQuery() != 1) throw new Exception("arrange upsert");
    }
    if (a[1] == "state")
    {
        using var whole = db.BeginTransaction();
        q.Transaction = whole;
        q.CommandText = "insert into t values(6,'C',1)";
        q.ExecuteNonQuery();
        q.CommandText = "insert into t values(1,'C',2)";
        try
        {
            q.ExecuteNonQuery();
            throw new Exception("expected primary key constraint");
        }
        catch (SqliteException e) when (e.SqliteExtendedErrorCode == 1555)
        {
            whole.Rollback();
        }
        q.Transaction = null;
    }
    if (a[1] == "savepoint")
    {
        using var nested = db.BeginTransaction();
        q.Transaction = nested;
        q.CommandText = "insert into t values(6,'C',1)";
        q.ExecuteNonQuery();
        nested.Save("inner");
        q.CommandText = "delete from t where id=2";
        if (q.ExecuteNonQuery() != 1) throw new Exception("delete");
        nested.Rollback("inner");
        nested.Release("inner");
        nested.Commit();
        q.Transaction = null;
    }
    var parts = a[2].Split('?');
    if (parts.Length != a.Length - 3) throw new Exception("arity");
    q.CommandText = parts[0];
    for (int i = 0; i < a.Length - 4; i++)
    {
        var p = "$p" + i;
        q.CommandText += p + parts[i + 1];
        var b = a[i + 4];
        q.Parameters.AddWithValue(p, b[0] == 'i' ? long.Parse(b[1..]) : b[1..]);
    }
    using var result = q.ExecuteReader();
    var actual = new List<string>();
    while (result.Read())
    {
        var row = Enumerable.Range(0, result.FieldCount).Select(i => result.IsDBNull(i) ? "null" : result[i].ToString());
        actual.Add("[" + string.Join(", ", row) + "]");
    }
    if ("[" + string.Join(", ", actual) + "]" != a[3]) throw new Exception(a[1]);
}
var ids = string.Join(" ", cases);
if (ids != "bind top ties seek window cte sets anti nest upsert update delete state savepoint") throw new Exception(ids);
Console.WriteLine(ids);
```
