# Accept a generated C# consumer

The product runner must establish that a package consumer gets the correct generated types, calls the intended overloads, and reads and writes the expected SQLite values after AOT compilation. Follow the exact Design revision recorded in [design-inputs.json](../design-inputs.json), especially `api/csharp.md`, `api/codegen.md`, `api/mapping.md` and `contracts/architecture.md` under `docs/sqlite/`. This is a product test plan. The Plan repository runs Python document checks only.

## Fixture ownership

At the [reviewed Kx revision](https://github.com/NeuSharp/Kx/blob/cc7271ba1f76bded94879bd1c0ef5a6f3ae78ac8/AGENTS.md)
NUKE and C# own build automation. Keep all seven source projects and the shared test project in the solution.
The shared test project directly references the six portable sources, including
`Kx.Cloudflare.Abstractions` and `Kx.Sqlite.Cloudflare`. It never references
`Kx.Cloudflare.SharpFlare`. Compile the concrete runtime only in the full
graph and exercise it through the [staged host](wrangler.md). Follow the [discovery
rules](../product-ci.md#project-discovery-and-selection) for the independent
consumer apps. Track their `.csproj.in` templates and reviewed locks.
The C# adapter copies the templates to a disposable root outside the
checkout and removes only the final `.in` suffix there. Never add a staged
project to the solution or to release selection.

| Future path under Kx | Contents |
| --- | --- |
| `tests/sqlite/schema/migrations/0001_shop.sql` | DDL below, UTF-8 and LF |
| `tests/sqlite/schema/seed.sql` | Data below, applied after schema creation in each new database |
| `tests/sqlite/schema/shop.kxsqlite.json`, `shop.kxsqlite.options.json` | Checked-in tool output and reviewed generator options |
| `tests/sqlite/schema/edge/` | Independent input sets for DESC keys, ANY, STRICT, WITHOUT ROWID, FTS, view triggers, cycles, quoted names and invalid metadata |
| `tests/sqlite/schema/expected/` | SQ-SCHEMA freezes the expected public symbols, nullability and diagnostic inputs first. During SQ-GEN integration the same owner adds independently reproduced per-file generated SHA-256 values. |
| `tests/sqlite/consumer/Compile/Compile.csproj.in` | Multi-target class library containing the positive compile witnesses and generated types |
| `tests/sqlite/consumer/Negative/` | One source or input mutation per case, expected ID and span, excluded from normal solution compilation |
| `tests/sqlite/consumer/Shared/` | Shared `Queries.cs`, `Readers.cs`, `Cases.cs` and `cases.json` for managed, native and Worker consumers. Use public core APIs and inject one context per case. |
| `tests/sqlite/consumer/Managed/Managed.csproj.in` | net11.0 executable, using the candidate core and local packages |
| `tests/sqlite/native/Native.csproj.in` | net11.0 Native AOT executable linking the same local harness, query sources and AdditionalFiles |
| `tests/Kx.Sqlite.Tests/Consumer/` | MSTest suites `SnapshotTests`, `GeneratorDriverTests`, `SignatureTests`, `RecordTests`, `ConsumerReportTests` registered with Microsoft.Testing.Platform |
| `eng/Kx.Build/Sqlite/Suites/consumer/` | C# suite adapter for staging, tool and compiler invocations, execution and evidence |
| `eng/Kx.Build.Tests/Sqlite/consumer/` | MSTest coverage of adapter behavior, including lock mismatches, stale artifacts and missing diagnostics |

Reference the shared files from the [corpus](oracle.md) and [Worker](wrangler.md) by path and digest. Stage a byte-identical copy when building outside the checkout. Each test lane gets a private database, generated-source directory, NuGet cache, build directory and report. Keep Java artifacts and the schema export tool out of runtime projects.

### Prove the assembly boundary

Run [SQ-PORTS](../tasks/SQ-PORTS.md) first against managed bindings. When the SQL executors exist, inject the same test doubles via `CloudflareContexts.D1` and `CloudflareContexts.DurableObject`. Stage the digest-checked `tests/Kx.Sqlite.Tests/Ports/Doubles/` sources without referencing the test assembly, MSTest or workspace binaries. In a clean package consumer, reference core and the SQL adapter, with the abstractions resolved transitively. Compile the generated query sources unchanged. Fail if evaluation or restore attempts to resolve any SharpFlare or NetWasm SDK or package ID, if the consumer must mention an SDK type, or if a bridge build target runs. Record the resolved closure and public symbols. Repeat with the real implementation through the Worker fixture. The five-package portable rehearsal and the six-package integrated candidate have separate manifests. Only the latter provides final product evidence.

### Verify symbol origin

A signature stub or `contract-only` compilation may help SQ-API develop in isolation. Exclude all such references from final Roslyn, installed consumer, surface and AOT verdicts. For each successful consumer, map the selected production symbol through its defining assembly and metadata reference to the verified package asset, TFM, file hash and module MVID. Follow type forwarding to the definition. Check the corresponding runtime input independently. Reject a same-named source declaration, mock reference, alias or local extension that hides the intended production member. Add a fixture that compiles with that substitution and require the origin check to fail.

Generated table, record, DTO and DAO declarations may originate in the consumer compilation only with the expected generator or tool identity, frozen schema/configuration digests, output file hashes and the expected references to production members. Test a hand-written substitute and a stale generated file independently. Keep legitimate user-defined extension cases separate from evidence for a shipped overload.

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

Set the options namespace to `Demo.Generated`. Enable interfaces, DTOs and DAOs for eligible objects. Select `version` as the integer counter on `main.user`. Configure foreign keys before loading. In each shop case verify three users, three items and no audit entries before the first tested operation. Generate a separate database for every mutation. Use independent databases and namespaces for the edge schemas.

```json
{
  "namespace": "Demo.Generated",
  "interfaces": true,
  "dtos": true,
  "daos": true,
  "versions": [
    { "path": ["main", "user"], "column": "version", "kind": "counter" }
  ]
}
```

## Run the managed consumer gate

Implement `dotnet run --project eng/Kx.Build -- VerifySqlite --suite consumer`
at the Kx root. Use the [same NUKE runner](../product-ci.md#runner-and-evidence)
locally and in CI. For a planned shard supply one bundle root with
`--inputs`, the assigned `--shard` and a private `--output-dir`. Compare
`--list-cases` with the reviewed roster. Reserve a separate `--case-id`
run for diagnosis. The full suite runs
after candidate package creation. Require the recorded version, commit
and digest for each input. Never install a tool globally or publish packages.

1. Stage the fixture tree, SDK 11.0.101 pin, Kx build settings, central package management and verified local tool manifest. Follow the [candidate feed checks](../product-ci.md#build-one-candidate-set). Pin exact candidate versions, map `Kx.*` only to the verified feed and exclude workspace binaries and project references. Restore the local tool. Compare `project.assets.json`, analyzer contents and disposable candidate lock substitutions with the pack manifest. Check third-party versions and content hashes against reviewed locks. Complete a locked restore in a fresh cache. Any unapproved dependency change fails the run.
2. Keep the pristine snapshot read-only. Check it with the staged tool. For the write test, copy that fixture into a distinct directory, remove only its copy of the snapshot and run the export without `--check`. Use the same basename. Compare both outputs byte for byte. Repeat under a second culture and checkout path.
3. Pass both additional files through the packed analyzer. Build once per language version with both targets and nullable warnings as errors. Inspect every file under the compiler's generated output directory. Require identical order, member types and bytes across clean builds. The core consumer references no provider. Run the managed executable with the real local provider and compare to the independent expectations.
4. Run the named MSTest suites in the shared project using the [test discovery protocol](../product-ci.md#bootstrap-and-test-discovery). Assert the discovered IDs and complete verdicts. The compiler driver passes negative fixtures to Roslyn separately so a failed positive build cannot count as a successful rejection. Keep the [surface gate](surface.md) responsible for resolving upstream declarations and continuation paths.

Use `eng/Kx.Build/Sqlite/Runner/` and the
[Kx argument-list convention](https://github.com/NeuSharp/Kx/blob/cc7271ba1f76bded94879bd1c0ef5a6f3ae78ac8/eng/Kx.Build/Command.cs)
to launch each tool directly. The following are arguments to `dotnet`.
Resolve each path against the staged `tests/sqlite/` directory unless
specified otherwise. Keep the toolchain identity, exit code and redacted
diagnostics for each stage. Only designated negative cases may expect a
nonzero exit.

| Stage | Arguments and checks |
| --- | --- |
| Tool | Use `tool restore` at the staged root with its explicit NuGet configuration. Run `kx-sqlite snapshot --migrations schema/migrations --out schema/shop.kxsqlite.json --check` in the fixture directory. |
| Compile | Use `restore consumer/Compile/Compile.csproj --locked-mode`. For each of C# 14 and 15 pass `build consumer/Compile/Compile.csproj --no-incremental --no-restore -c Release -p:EmitCompilerGeneratedFiles=true` and a separate `-p:LangVersion=14.0` or `-p:LangVersion=15.0` argument. |
| Managed | Use `restore consumer/Managed/Managed.csproj --locked-mode`, then `run --project consumer/Managed/Managed.csproj -c Release --no-restore --` with `--cases` and the shared `cases.json` path, then `--out` and a private `managed.json` path. Validate the report even when the process exits zero. |

`Compile.csproj` clears the inherited `TargetFramework` and sets `TargetFrameworks` to `net10.0;net11.0`. Configure each project with explicit `AdditionalFiles` paths to the staged snapshot and options. Keep the generated files under the per-target intermediate path, outside the ordinary compile glob. Capture both language builds separately before replacing any output. Verify the active language version through Roslyn parse options.

Require a public-symbol comparison independent of generated text hashes. Read the assembly and Roslyn semantic model. Record containing type, inherited role, full parameter list including ref kinds and cancellation, generic constraints, nullable annotations, explicit interface implementations and getter/setter accessibility. Assert `UserRecord` implements `IUser` and `Record6<long,string,string?,byte[]?,long,string?>`. Check the last slot's nullable read, its absent setter and writable slots on the same class. `UserDto` must implement `IFromRecord<UserDto>`. Require `UserDao`, `ItemDao` and `LinksDao`, with no DAO for the unkeyed audit table or directory view. Assert that `Indexes` preserves both key terms of by_name in order and excludes the auxiliary rowid from the unique key. Check that a new alias returns a concrete table with distinct field objects, a shared underlying definition and correct SQL qualification.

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
| `C07` | Enable `ExecuteWithOptimisticLocking` explicitly. Fetch user 1 twice at version 1. Change name to Ada2 and store one copy. Attempt a stale store of Ada3. Inspect audit and refresh. | Direct first count 1, second `DataChangedException`, final name Ada2, version 2, label ada2 and exactly one audit entry `(1,2)`. Exercise a failing callback rollback separately on an interactive host. |
| `C08` | Test insert with omitted defaults, explicit null, read-only generated fields, partial refresh, dirty reset, changed key, deletion and composite-key order. Mutate a record inside a transaction then abort. | Compare persisted rows and all original/current/touched bits. `links` key order is b,a. A confirmed rollback restores staged state. An unknown commit outcome prohibits automatic replay. |
| `C09` | Cancel before dispatch, stop enumeration after one row, throw in a mapper, then reuse the connection. Inject a post-write mapping failure. | Pre-cancelled dispatch count zero. Every lease is released once. A subsequent query succeeds. Report the actual commit or rollback outcome on a mapping failure. |
| `C10` | Compare a unique map and grouping using a repeated key, null key, composite key and copied byte keys. | Unique duplicates fail. Ordered groups retain duplicates, one null bucket and content equality for bytes. |

```csharp
using Kx.Sqlite;
using static Demo.Generated.Tables;

static async Task<Result<Record2<long,string>>> Lookup(DslContext ctx, long id) =>
    await ctx.Select(User.Id, User.Name).From(User).Where(User.Id.Eq(id)).FetchAsync();
```

### Required subcases

Expand each row into independent case keys using the existing owner and prefix. Bind every witness to its actual receiver and overload in the [surface report](surface.md). Freeze expected rows, errors, operation counts and event order before running the candidate. Preserve explicit differences from Java behavior in the [oracle](oracle.md).

| Prefix | Additional tests and decisive assertions |
| --- | --- |
| `C01.dao` | Use `new UserDao(ctx)`. Verify three rows, 64-bit count, by-ID success and optional miss, empty IN list, duplicate IN arguments and both open and closed inclusive ranges. `FetchRangeOfId(null,2)` yields IDs 1 and 2. Two null bounds yield all three. Compare as bags. Exercise single and collection writes with duplicate failures and atomicity as requested. Verify `LinksKey(7,3)` targets b=7,a=3 beside a row with the values reversed. |
| `C01.path` | Verify `Item.User()` after aliasing both ends. For item 10 fetch Ada and for user 1 fetch children 10 and 11. `FetchChild` must fail on both matches. Request children for users 1,1,2 in one statement and receive three rows. Empty input yields no dispatch. Add a null FK and preserve the item with absent parent on the optional path. Verify rebinding a parent copies its key with one atomic edit. |
| `C02.roles` | Assert `Select(User.Id).Select(User.Name)` is dynamic degree two. `Select(User,User.Asterisk())` has seven logical items. `Select(Row(User.Id,User.Name),User)` has two nested items. Test `Row` with field arrays and lists as dynamic input and a byte array as one scalar. Enumerate a one-shot input exactly once. Validate a generated positional record as input to `Records.Mapping`. |
| `C02.context` | Compile and run table plus 0–22 conditions and source-free field tuples with and without a final token. Wrap the enumerable variant around the same predicates. Verify `FetchSingleAsync(User, User.Id.Eq(1L), User.Name.Eq("Ada"), ct)` returns `Task<UserRecord>`. Replacing the last predicate with a false condition yields `NoDataFoundException`. Use `Val(1L)` and two constant predicates to obtain `Task<Record3<long,bool?,bool?>>`. Exercise the degree families for NewRecord, NewResult, Into, Coerce, Mapping and null wrappers. |
| `C03.presence` | Independently run the SQL below. Project the equivalent optional keyless child containing only v. It is present with a null cell only for user 2. The application never sees the sentinel. Also test an all-null field list, a repeated field object and duplicate labels where the first value is null. Row dictionary conversion rejects duplicate labels for either ordering. |
| `C04.selectors` | Exercise all 14 overloads per declared fetch cardinality across field, index, simple and qualified names, target types, converters and delegates. Include optional scalar NULL, mapper returning null, and a missing non-null value type. A user mapper runs once on the One success and zero times on absent or excess results. Use `FetchByExample` with only Nick set to null (three matches) then empty text (one). |
| `C04.execution` | Check SELECT Execute count, GetResult before execution, after successful buffering, after failure and on another branch. Coerce changes the reader and preserves SQL. Verify an empty row set, zero update count and subsequent nonempty row set in both views of FetchMany. Check failure indexing under the selected exception policy. A two-row UPDATE RETURNING consumed through FetchOne must finish even on cardinality error. Verify the committed or rolled-back rows independently. |
| `C05.mapper` | Exercise an opted-in partial DTO with an attributed constructor, renamed member and init-only property, an explicit third-party mapper, generated inverse mapping and nested `ConvertFrom` over `Records.Mapping`. Check null wrapper callback counts over all-null, mixed and non-null inputs. Reject a fake key built from a computed ID alias on active record update. |
| `C06.storage` | Verify converter calls in both directions, pass-through vs explicit handling of NULL, a one-way converter in the wrong direction and a tagged SQL NULL distinct from JSON text null. Repeat for Int64 maximum, a finite REAL, overflow to infinity, negative zero and empty blob. Use Worker transport controls for precision and null disambiguation. |
| `C07.lock` | Repeat with guarded Delete and Merge after a concurrent delete. Neither recreates the row. Use an unversioned NOCASE column changed only in case and a tagged value changed only in storage class. Both stale writes fail. Reject incomplete originals and an overflowing counter before dispatch. Verify version maintenance with locking disabled separately. |
| `C08.state` | Assert equal non-key assignment is touched and unmodified, equal clean key stays clean, clearing Touched accepts an edit, and Reset restores that baseline. Change a loaded key with updatable keys off then on in separate cases. Verify insertion vs update by original key. Test delete then store, Copy, partial store, partial refresh, dirty tracking by modification, explicit empty field list, all unchanged-update modes, unkeyed insert and context Execute helpers leaving record state untouched. |
| `C08.scope` | Publish a generated ID in an outer transaction, change it in a savepoint and abort that savepoint. Check the outer image, then abort the parent and check the original unset ID. Repeat after inner success and outer abort. For unknown outcome inject a lost reply after a confirmed independent database write and verify the instance rejects replay. |
| `C09.cursor` | Read user IDs ascending. Repeated HasNext leaves ID 1 pending. FetchNext(0) returns empty. FetchNext(2) gives 1,2. FetchNextOptional gives 2147483648 then None. Confirm automatic close and idempotent disposal. Test an exact boundary, a mapper failure on a later row, overlapping consumers and an early close. Verify buffered delivery on D1 and pre-dispatch failure for a mandatory live cursor there. |
| `C10.collect` | Check map and grouping overloads for composite selectors and value projections. Compare IntoGroups and IntoResultGroups using a null key. Verify insertion, replacement and incompatible shape failures on NewResult, stable in-place sorting and null order. Collect hierarchy nodes (ID,parent) `(1,2),(2,4),(3,4)`. Expect roots 2,3 with child 1 under 2. Duplicate keys and cycles fail before linking. |

```sql
WITH payload(v) AS (VALUES(NULL))
SELECT u.id,p.v,p.present FROM "user" AS u
LEFT JOIN (SELECT v,1 AS present FROM payload) AS p ON u.id=2
ORDER BY u.id;
```

Local SQLite 3.54.0 with this shop DDL returned `(1,NULL,NULL),(2,NULL,1),(2147483648,NULL,NULL)`. The four C03 join rows and all three ordered C05 JSON results were also checked directly. These are SQL controls. The C# package must independently produce the corresponding values.

### Drift and negative controls

* `C11` adds `0002_rename.sql` with `ALTER TABLE "user" RENAME COLUMN name TO title` to a copy of the migrations. Expect `--check` exit 2 and identical pre/post snapshot bytes. Export afresh. Require CS1061 at the old `User.Name` access and successful compilation with `User.Title`. Repeat by changing only nullability and then only the declared type in a fresh copy. Verify nullable symbols and the expected compiler error against the old typed result.
* `C12` runs a tracked generator driver twice unchanged and after a single relation change. Assert cache reuse for unrelated per-table outputs. An unrelated code edit changes no generated file. Editing only a converter signature invalidates every consuming projection and keeps unrelated readers stable. Removing an input removes its generated symbols. Repeat with two schemas and conflicting names.
* `C13` constructs one negative fixture for each `KXSG001` through `KXSG009` in order. Use duplicate JSON keys, a missing paired snapshot, a broken FK ordinal, two fields normalizing to one name, two type overrides on one path, a private converter, a partial unique index as an identity, an ambiguous DTO constructor and an incompatible runtime contract. Assert the exact diagnostic span and absence of generated output for that invalid input. Exercise cancellation separately.
* `C14` tests `KXSQL001` through `KXSQL005` with a field inferred as a literal, unlifted non-null item ID after a left join, a statically mismatched dynamic row, interpolated untrusted SQL and an async-void delegate in a sync transaction. Check fixed counterparts. Add a bare nullable `Eq(null)` ambiguity (CS0121), a generated column setter, a two-field scalar subquery and an unfinished JOIN terminal. Check the selected compiler diagnostic and span against the reviewed negative manifest.
* `C15` replays the Design metadata fixture for inline versus table-level DESC primary keys, stored and virtual generated columns, a partial expression index, STRICT ANY and nullable primary keys. Run the documented Java generator control with the two additional pinned JARs. Keep differences in Java identity discovery and integer width visible. Compare the C# results directly to SQLite. Add a view, FTS hidden columns, cycles, a trigger with a quoted semicolon, an invalid migration and a quoted identifier containing a dot.

For C11 include a comment-only edit (different source digest), an options-only edit (unchanged snapshot, different generation identity), an incomplete transaction, an export from a read-only database and a failure during extraction. Compare the database-mode `sources=[]` to the migration-mode ordered file hashes separately from the same logical catalog. Never write the reviewed snapshot on failure. For C12 track incremental run reasons and affected hint names. Changing a parent key invalidates dependent paths and the aggregate descriptor. A converter body edit alone leaves generated bytes unchanged. For C13 put non-ASCII characters before an offending token to test UTF-16 spans. For C14 add an invalid SelectFrom-to-Join transition, field array overload capture and an erased async callback. Distinguish compiler diagnostics from analyzer diagnostics and prove dynamic checks by separately passing nonconstant invalid shapes to a counting executor.

Expand C12 against the separate tooling and manual inventories. Check two matching forced-type rules of different priority, two tied rules, exclusions, nullable-only matching and an exact override. Verify a context converter sees only the current configuration on both read and write. Project the optional Profile group over name and nick. Require two ordered child slots, unchanged flat star and atomic assignment failure on one invalid component. Test an explicit FK rename, a key-name collision, a schema large enough to split initializer batches and removal of a referenced column. Save the changed symbol list and route any new generated consumer through the AOT lane.

### C15 reference comparison

Use the second Java fixture and settings in the pinned Design `api/codegen.md` as an independent database. Retain the complete generated file list, decoded public signatures and compiler output. Compile ordinary Java successes separately from the deliberately ambiguous `ctx.fetchValue(SINGLE)`. Require all of the following.

1. Check both SQLite FK IDs on ticket. Observe the single generated Java relationship and require separate C# path names `PersonByPersonId` and `PersonByOwnerId`. Ticket 11 returns Ada and Lin in that projection order. Parameterless OnKey between these tables must reject ambiguity. Test a self-link, composite FK in permuted order, implicit parent PK list, case-mismatched SQL reference and collating-sequence mismatch on an empty schema.
2. Add parent TEXT keys `'1'` and `'01'` with an INTEGER child 1. Require one match to `'1'` through generated navigation and both through ordinary SQL equality. For the typed equality witness use client-only Coerce on the operand and verify no SQL CAST was emitted. Include aliases, optional parent and bulk children. Record the independently prepared SQL.
3. Require the explicit Java scalar lookup and C# `ctx.FetchValueAsync(Single)` to return `"a"`. The C# call has type `Task<string?>`. Repeat with the table cast to `ISelectField<SingleRecord>` and require `Task<SingleRecord?>`. Verify the covariant single-column SelectFrom as a scalar predicate operand. Add a non-null INTEGER single-column table for the `long` to `long?` lift.
4. Run the editing, cursor, grouping and ambiguous-name observations in Design `api/mapping.md`. Reuse C04 and C08–C10 as the binding families. Check the recorded Java null-key exception and lossy duplicate-label map independently of the stricter C# outcomes. Run C15's generated consumers on the ordinary host matrix. Keep generation and Java compilation in the build lane.

## Native AOT and Worker handoff

The native lane takes the same staged feed, schema, cases and independently checked expected rows. Pin the RID and matching transitive runtime lock, including the SQLite native library. Use a compatible build host for each RID. Exercise linux-x64 on Linux and osx-arm64 on the research Mac. Set `PublishAot=true`, `TreatWarningsAsErrors=true`, `IlcTreatWarningsAsErrors=true`, `ILLinkTreatWarningsAsErrors=true` and `JsonSerializerIsReflectionEnabledByDefault=false` in the native project. Use [Native AOT warning guidance](https://learn.microsoft.com/en-us/dotnet/core/deploying/native-aot/fixing-warnings) to investigate all managed warnings.

The C# adapter executes three child processes on each assigned host.

1. Restore `native/Native.csproj` with `dotnet restore`, explicit `-r` and RID, `--locked-mode` and `--lock-file-path` pointing to the absolute staged `native/packages.<rid>.lock.json`.
2. Use `dotnet publish` on the same project and RID with `-c Release --no-restore`, set the `NuGetLockFilePath` MSBuild property to that same path and pass an empty private output directory with `-o`.
3. Launch the resulting `Native` executable directly with `--cases` pointing to the shared case file and `--out` pointing to a separate `native.json`. Fail on a missing, stale or incomplete report.

Inspect the actual executable architecture. Require `RuntimeFeature.IsDynamicCodeSupported == false` and `JsonSerializer.IsReflectionEnabledByDefault == false`. Run all C01–C10 subcases and the C15 runtime consumers, including the highest-degree reader, degree 23, converted DTO, DAO, path and rollback. Exercise serialization of generated types through explicit token readers or a separately compiled JSON context. Do not assume one generator sees another's output in the same pass. Compare typed rows, errors, writes and counts with the managed run and independent answers. Record package hashes, target, output size, SQLite source ID, exit codes and diagnostics in the [evidence bundle](../product-ci.md#bundle-format). An interpreter fallback, missing reader, missing binary dependency or unexpected diagnostic fails the gate. The [earlier native probe](../research/native-probe.md) is toolchain evidence only.

Send the same public consumer sources and schema identity to the [Wrangler suite](wrangler.md). Keep D1 and Durable Object results separate. Run shared legal cases and register explicit rejection cases for host limitations. Bring back ordered observations using the [oracle comparison rules](oracle.md). Require the complete expected set of case, target and host keys. A skipped test, dropped negative control, stale source hash or a result produced by a development project reference blocks acceptance.
