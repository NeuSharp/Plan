# Accept a generated C# consumer

The product runner must establish that a package consumer gets the correct generated types, calls the intended overloads, and reads and writes the expected SQLite values after AOT compilation. Follow the exact Design revision recorded in [design-inputs.json](../design-inputs.json), especially `api/csharp.md`, `api/codegen.md`, `api/mapping.md` and `contracts/architecture.md` under `docs/sqlite/`. This is a product test plan. The Plan repository runs Python document checks only.

## Fixture ownership

| Future path under Kx | Contents |
| --- | --- |
| `tests/sqlite/schema/migrations/0001_shop.sql` | DDL below, UTF-8 and LF |
| `tests/sqlite/schema/seed.sql` | Data below, applied after schema creation in each new database |
| `tests/sqlite/schema/shop.kxsqlite.json`, `shop.kxsqlite.options.json` | Checked-in tool output and reviewed generator options |
| `tests/sqlite/schema/edge/` | Independent input sets for DESC keys, ANY, STRICT, WITHOUT ROWID, FTS, view triggers, cycles, quoted names and invalid metadata |
| `tests/sqlite/schema/expected/` | Reviewed public symbol list, nullability, per-file generated SHA-256 and diagnostic cases for the pinned generator |
| `tests/sqlite/consumer/Compile/Compile.csproj` | Multi-target class library containing the positive compile witnesses and generated types |
| `tests/sqlite/consumer/Negative/` | One source or input mutation per case, expected ID and span, excluded from normal solution compilation |
| `tests/sqlite/consumer/Shared/` | Shared `Queries.cs`, `Readers.cs`, `Cases.cs` and `cases.json` for managed, native and Worker consumers. Use public core APIs and inject one context per case. |
| `tests/sqlite/consumer/Managed/Managed.csproj` | net11.0 executable, using the candidate core and local packages |
| `tests/sqlite/native/Native.csproj` | net11.0 Native AOT executable linking the same local harness, query sources and AdditionalFiles |
| `tests/Kx.Sqlite.Tests/Consumer/` | MSTest suites `SnapshotTests`, `GeneratorDriverTests`, `SignatureTests`, `RecordTests`, `ConsumerReportTests` registered with Microsoft.Testing.Platform |

Reference the shared files from the [corpus](oracle.md) and [Worker](wrangler.md) by path and digest. Stage a byte-identical copy when building outside the checkout. Each test lane gets a private database, generated-source directory, NuGet cache, build directory and report. Keep Java artifacts and the schema export tool out of runtime projects.

### 0001_shop.sql

```sql
CREATE TABLE "user"(
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  nick TEXT,
  payload BLOB,
  version INTEGER NOT NULL DEFAULT 1,
  label TEXT GENERATED ALWAYS AS (lower(name)) STORED
) STRICT;
CREATE TABLE item(
  id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES "user"(id), note TEXT
) STRICT;
CREATE TABLE audit(user_id INTEGER NOT NULL, version INTEGER NOT NULL) STRICT;
CREATE TRIGGER user_changed AFTER UPDATE ON "user" BEGIN
  INSERT INTO audit VALUES (NEW.id,NEW.version);
END;
CREATE UNIQUE INDEX by_name ON "user"(lower(name) DESC,version) WHERE nick IS NOT NULL;
CREATE VIEW directory AS SELECT id,name FROM "user";
CREATE TABLE links(a INTEGER, b INTEGER, PRIMARY KEY(b,a)) WITHOUT ROWID;
```

### seed.sql

```sql
INSERT INTO "user"(id,name,nick,payload) VALUES
  (1,'Ada',NULL,X'00FF'),(2,'吴','',X''),(2147483648,'Wide',NULL,NULL);
INSERT INTO item VALUES (10,1,'a'),(11,1,'a'),(12,2,NULL);
```

Set the options namespace to `Demo.Generated`. Enable DTOs and DAOs for eligible objects. Select `version` as the integer counter on `main.user`. Configure foreign keys before loading. In each case verify three users, three items and no audit entries before the first tested operation. Generate a separate database for every mutation.

```json
{
  "namespace": "Demo.Generated",
  "dtos": true,
  "daos": true,
  "versions": [
    { "path": ["main", "user"], "column": "version", "kind": "counter" }
  ]
}
```

## Run the managed consumer gate

Implement `python3 eng/sqlite/verify.py --suite consumer` at the product root. Execute the following sequence after candidate package creation. Caller-provided artifacts must have matching version, commit and digest. Never install a tool globally or publish packages in this suite.

1. Copy the fixture tree, SDK pin, central package management and tool manifest to a clean external directory. Make the candidate feed the only source of `Kx.*` packages and pin exact candidate versions. Disable fallback to project references or workspace binaries. Restore the local tool and verify package sources, analyzer contents and `project.assets.json`. Resolve candidate package hashes in the disposable fixture lock against the pack manifest. Check all third-party versions and hashes against reviewed locks before the locked restore. A dependency drift fails the run.
2. Run the following from the staged root. Keep the pristine snapshot read-only. For the write test, copy that fixture into a distinct directory, remove only its copy of the snapshot and run the export without `--check`. Use the same basename. Compare both outputs byte for byte. Repeat under a second culture and checkout path.
3. Pass both additional files through the packed analyzer. Build once per language version with both targets and nullable warnings as errors. Inspect every file under the compiler's generated output directory. Require identical order, member types and bytes across clean builds. The core consumer references no provider. Run the managed executable with the real local provider and compare to the independent expectations.
4. Run the named MSTest suites in the product checkout. Assert the discovered IDs and complete verdicts. The compiler driver passes negative fixtures to Roslyn separately so a failed positive build cannot count as a successful rejection. Keep the [surface gate](surface.md) responsible for resolving upstream declarations and continuation paths.

```sh
set -eu
dotnet tool restore
cd tests/sqlite
dotnet kx-sqlite snapshot --migrations schema/migrations --out schema/shop.kxsqlite.json --check
dotnet restore consumer/Compile/Compile.csproj --locked-mode
for language in 14 15
do
  dotnet build consumer/Compile/Compile.csproj --no-incremental --no-restore -c Release \
    -p:LangVersion="$language" -p:EmitCompilerGeneratedFiles=true
done
dotnet restore consumer/Managed/Managed.csproj --locked-mode
dotnet run --project consumer/Managed/Managed.csproj -c Release --no-restore -- \
  --cases consumer/Shared/cases.json --out managed.json
```

`Compile.csproj` clears the inherited `TargetFramework` and sets `TargetFrameworks` to `net10.0;net11.0`. Configure each project with explicit `AdditionalFiles` paths to the staged snapshot and options. Keep the generated files under the per-target intermediate path, outside the ordinary compile glob. Capture both language builds separately before replacing any output. Verify the active language version through Roslyn parse options.

## Required evidence by case

Use these IDs as prefixes. SQ-CONSUMER owns the integration sources in the consumer and native trees. The following producers supply cases through their own corpus fragments. SQ-API owns the call sites in C01–C02. SQ-MAPPING owns C03–C10. SQ-SCHEMA owns C11 and the catalog control in C15. SQ-GEN owns C12–C14 and the generated consumer in C15. Expand ranges, both language versions and every target to unique case keys before execution. Include the exact member IDs from the [overload inventory](surface.md) and share the generated projections with the [differential tests](oracle.md).

| ID | Procedure | Required observation |
| --- | --- | --- |
| `C01` | Run the lookup below for 1, then 2147483648 and a missing ID. Test direct, detached, alias and generated DAO forms. | `(1,"Ada")`, `(2147483648,"Wide")` and zero rows. Preserve the 64-bit key. `SelectFrom(User)` yields `UserRecord`, `Select(User)` a nested `Record1<UserRecord>`. |
| `C02` | Generate explicit typed projection, row, field/value overload, mapping delegate, tuple predicate and scalar projection witnesses for degrees 1 through 22 where legal. Add degree 23, dynamic arrays, enumerables and wide tables. | Assert each closed signature and inferred argument in Roslyn. Check order by projecting distinct position markers. Typed `Row(User.Id,User.Name)` has `Row2<long,string>`. The 23-column result has dynamic degree 23 and exact ordinals. |
| `C03` | Project `User.Id` and a nullable lifted item ID with the same label via LEFT JOIN. Order by user then item. Compare ordinal and field reads, duplicate name lookup and a nested optional item. | Four rows `(1,10),(1,11),(2,12),(2147483648,NULL)`. Ambiguous name raises `AmbiguousFieldException`. The last row has no nested item. An all-null selected payload from item 12 remains present. |
| `C04` | Run `Fetch`, `FetchOne`, `FetchOptional`, `FetchSingle`, `FetchAny` and async equivalents over zero, one and two ordered rows. Map `nick` from user 1 and from an empty result. Exercise `FetchValue`, `FetchOptionalValue`, `FetchValues`, `FetchCountLarge`, `FetchExists` and mixed `FetchMany` results. | Enforce the entire Design cardinality table. Excess rows raise `TooManyRowsException` for One, Optional and Single. Empty Single raises `NoDataFoundException`. Optional record distinguishes present-null from absent. A missing integer never reads as zero. |
| `C05` | Project a correlated MULTISET of note ordered by item ID per user, fetch through constructor, generated DTO and custom converter. Test malformed child degree, truncated JSON and a converter failure. | Ordered child values `[["a"],["a"]]`, `[[null]]`, `[]`. Exactly one query. Each malformed case reports its logical and physical position without returning a partial result. |
| `C06` | Read all payloads and nicknames. Mutate a returned blob and reread. Exercise explicit integer, decimal-text, GUID and enum codecs plus an invalid representation. | Separate nonempty bytes, empty bytes and NULL. Preserve empty text, Unicode and SQL NULL. Reject overflow and malformed values. Verify copied buffers survive disposal. |
| `C07` | Fetch user 1 twice at version 1. Change name to Ada2 and store one copy. Attempt a stale store of Ada3. Inspect audit and refresh. | Direct first count 1, second `DataChangedException`, final name Ada2, version 2, label ada2 and exactly one audit entry `(1,2)`. Exercise a failing callback rollback separately on an interactive host. |
| `C08` | Test insert with omitted defaults, explicit null, read-only generated fields, partial refresh, dirty reset, changed key, deletion and composite-key order. Mutate a record inside a transaction then abort. | Compare persisted rows and all original/current/touched bits. `links` key order is b,a. A confirmed rollback restores staged state. An unknown commit outcome prohibits automatic replay. |
| `C09` | Cancel before dispatch, stop enumeration after one row, throw in a mapper, then reuse the connection. Inject a post-write mapping failure. | Pre-cancelled dispatch count zero. Every lease is released once. A subsequent query succeeds. Report the actual commit or rollback outcome on a mapping failure. |
| `C10` | Compare a unique map and grouping using a repeated key, null key, composite key and copied byte keys. | Unique duplicates fail. Ordered groups retain duplicates, one null bucket and content equality for bytes. |

```csharp
using Kx.Sqlite;
using static Demo.Generated.Tables;

static async Task<Result<Record2<long,string>>> Lookup(DslContext ctx, long id) =>
    await ctx.Select(User.Id, User.Name).From(User).Where(User.Id.Eq(id)).FetchAsync();
```

### Drift and negative controls

* `C11` adds `0002_rename.sql` with `ALTER TABLE "user" RENAME COLUMN name TO title` to a copy of the migrations. Expect `--check` exit 2 and identical pre/post snapshot bytes. Export afresh. Require CS1061 at the old `User.Name` access and successful compilation with `User.Title`. Repeat by changing only nullability and then only the declared type in a fresh copy. Verify nullable symbols and the expected compiler error against the old typed result.
* `C12` runs a tracked generator driver twice unchanged and after a single relation change. Assert cache reuse for unrelated per-table outputs. An unrelated code edit changes no generated file. Editing only a converter signature invalidates every consuming projection and keeps unrelated readers stable. Removing an input removes its generated symbols. Repeat with two schemas and conflicting names.
* `C13` constructs one negative fixture for each `KXSG001` through `KXSG009` in order. Use duplicate JSON keys, a missing paired snapshot, a broken FK ordinal, two fields normalizing to one name, two type overrides on one path, a private converter, a partial unique index as an identity, an ambiguous DTO constructor and an incompatible runtime contract. Assert the exact diagnostic span and absence of generated output for that invalid input. Exercise cancellation separately.
* `C14` tests `KXSQL001` through `KXSQL005` with a field inferred as a literal, unlifted non-null item ID after a left join, a statically mismatched dynamic row, interpolated untrusted SQL and an async-void delegate in a sync transaction. Check fixed counterparts. Add a bare nullable `Eq(null)` ambiguity (CS0121), a generated column setter, a two-field scalar subquery and an unfinished JOIN terminal. Check the selected compiler diagnostic and span against the reviewed negative manifest.
* `C15` replays the Design metadata fixture for inline versus table-level DESC primary keys, stored and virtual generated columns, a partial expression index, STRICT ANY and nullable primary keys. Run the documented Java generator control with the two additional pinned JARs. Keep differences in Java identity discovery and integer width visible. Compare the C# results directly to SQLite. Add a view, FTS hidden columns, cycles, a trigger with a quoted semicolon, an invalid migration and a quoted identifier containing a dot.

## Native AOT and Worker handoff

The native lane takes the same staged feed, schema, cases and independently checked expected rows. Pin the RID and matching transitive runtime lock, including the SQLite native library. Use a compatible build host for each RID. Exercise linux-x64 on Linux and osx-arm64 on the research Mac. Set `PublishAot=true`, `TreatWarningsAsErrors=true`, `IlcTreatWarningsAsErrors=true`, `ILLinkTreatWarningsAsErrors=true` and `JsonSerializerIsReflectionEnabledByDefault=false` in the native project. Use [Native AOT warning guidance](https://learn.microsoft.com/en-us/dotnet/core/deploying/native-aot/fixing-warnings) to investigate all managed warnings.

```sh
set -eu
cd tests/sqlite
dotnet restore native/Native.csproj -r "$rid" --locked-mode \
  --lock-file-path "$PWD/native/packages.$rid.lock.json"
dotnet publish native/Native.csproj -r "$rid" -c Release --no-restore \
  -p:NuGetLockFilePath="$PWD/native/packages.$rid.lock.json" -o "$PWD/published"
./published/Native --cases consumer/Shared/cases.json --out native.json
```

Set `rid` explicitly before invoking this block. Inspect the actual executable architecture. Require `RuntimeFeature.IsDynamicCodeSupported == false` and run cases C01–C10, including the highest-degree reader and rollback. Compare typed rows, errors, writes and counts with the managed run and independent answers. Record package hashes, target, output size, SQLite source ID, exit codes and diagnostics. An interpreter fallback, missing reader, missing binary dependency or unexpected diagnostic fails the gate. The [earlier native probe](../research/native-probe.md) is toolchain evidence only.

Send the same public consumer sources and schema identity to the [Wrangler suite](wrangler.md). Keep D1 and Durable Object results separate. Run shared legal cases and register explicit rejection cases for host limitations. Bring back ordered observations using the [oracle comparison rules](oracle.md). Require the complete expected set of case, target and host keys. A skipped test, dropped negative control, stale source hash or a result produced by a development project reference blocks acceptance.
