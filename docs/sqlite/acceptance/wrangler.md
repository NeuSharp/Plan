# Qualify the C# Worker with Wrangler

Run the planned NUKE targets from the Kx root against local D1 **and**
a SQLite-backed Durable Object.

```text
dotnet run --project eng/Kx.Build -- VerifySqlite --suite bridge
dotnet run --project eng/Kx.Build -- VerifySqlite --suite wrangler
```

Only the packaged Worker can establish end-to-end product compatibility.
The [earlier research](../research/wrangler-probe.md) established that
the pinned toolchain and bindings work. Retain those independent controls.

Use the [Kx build rules](https://github.com/NeuSharp/Kx/blob/cc7271ba1f76bded94879bd1c0ef5a6f3ae78ac8/AGENTS.md)
and [product CI contract](../product-ci.md). NUKE owns selection, execution
and reconciliation through the same C# code locally and in CI. The
`bridge` suite first proves guest interop with a disposable app. The
`wrangler` suite repeats the checks against the immutable package set.
Use `--inputs` once for the producer bundle root, `--shard` for a planned
assignment and `--output-dir` for the private report directory. Compare
`--list-cases` with the frozen roster. A `--case-id` run is diagnostic.

## Stage the bridge fixture

| Future Kx path | Implement once |
| --- | --- |
| `tests/sqlite/corpus/` | Shared fixtures, schema snapshots, named scenarios and independent expected observations from the [oracle](oracle.md). Every expanded case has an ID, profile, expected capability and explicit success or rejection result. |
| `tests/sqlite/bridge/` | SQ-BRIDGE owns `Bridge.csproj.in`, its locked tool inputs, local bindings, registration hook and adapter-specific guest tests. |
| `tests/sqlite/worker/` | `Worker.csproj.in`, `wrangler.jsonc`, named request handlers, generated table consumers and the two real adapters. Use the same public DSL builders as the native consumer. Never send SQL from the driver. |
| `tests/sqlite/wrangler/` | Exact `package.json`, `package-lock.json` and independent direct binding fixtures. Keep JavaScript for the Worker host, guest interop and direct binding controls. |
| `eng/Kx.Build/Sqlite/Suites/bridge/` | C# bridge suite and reusable Wrangler process and HTTP helpers. Use the shared `eng/Kx.Build/Sqlite/Runner/` process services. |
| `eng/Kx.Build/Sqlite/Suites/worker/` | C# adapter for `--suite wrangler`. Stage the packaged guest, drive the HTTP protocol, compare expected observations and return evidence to the runner. |
| `eng/Kx.Build.Tests/Sqlite/bridge/`, `eng/Kx.Build.Tests/Sqlite/worker/` | MSTest coverage of build adapters, including process and report failures. Keep portable product assertions in `tests/Kx.Sqlite.Tests/`. |

Track the project templates and reviewed locks. Materialize `Bridge.csproj`
and `Worker.csproj` only in fresh directories outside the checkout.
The [MSBuild discovery checks](https://github.com/NeuSharp/Kx/blob/cc7271ba1f76bded94879bd1c0ef5a6f3ae78ac8/eng/Kx.Build/Projects.cs)
must still account for seven source projects and one shared test project in
the solution. The shared tests directly reference only the six ordinary
SDK projects. Keep the real SharpFlare probes in external fixtures. Check
their evaluated inputs and central package settings as strictly as the
[other external consumers](consumer.md).

SQ-BRIDGE owns three modes of the same bridge template. Choose a mode
during staging, record it with the lock digest in the run inputs and
reject a mix of project and package references to Kx. All modes reference
the pinned `SharpFlare` package and resolve `Kx.Cloudflare.Abstractions`
transitively, exactly once.

| Mode | Direct Kx references | Required evidence |
| --- | --- | --- |
| `source` | Project reference to `Kx.Cloudflare.SharpFlare` | SQ-BRIDGE runs the port operations in a minimal guest with no SQL product or table generator. Compare the observed values and lifetimes to the SQ-PORTS contract. |
| `source-sql` | Same project plus `Kx.Sqlite` and `Kx.Sqlite.Cloudflare` projects | SQ-D1, SQ-DO and SQ-TX each stage a fresh copy. Import only that packet's reviewed test sources from `tests/sqlite/d1/`, `durable/` or `transactions/` under the same root. Register its named cases at the fixture hook and require the declared HTTP inventory. |
| `package` | Package reference to `Kx.Cloudflare.SharpFlare` | SQ-PACKAGE replays the minimal guest with the two platform packages from the sealed feed. Check that the generated bridge and imports come from the package and the graph contains no SQL product. |

Use SQ-CORE's hand-built `CommandPlan` cases through the executor and
transaction strategy for early SQ-D1 and SQ-DO runs. SQ-TX adds public
`DslContext` cases. Require the final packaged Worker to replay those
behaviors through its public API. The two platform-only modes record
binding observations without any SQL package or SQL outcome type.

Resolve source paths from evaluated projects. In the two project modes
explicitly import the bridge targets from the adapter project if project
references do not import those build assets. Require exactly one active
import. In each guest build inspect the MSBuild log for
`SharpFlareBuildWorker` followed by exactly one companion generation
via `AfterTargets="SharpFlareBuildWorker"`. Check the evaluated JsModule
application under this pin. Require `SharpFlareRuntime=netwasm`, `NetWasmGuestFramework=true`,
`_NetWasmWorkerKind=jsexport` and a non-design-time build plus the actual
SDK outputs. `OutputType=Library` is valid for that application. Test
that an ordinary library, design-time build and WASI path do not run
the NetWasm hook. Delete the shim and rename
the upstream target separately in clean negative fixtures. Both must
fail the artifact gate before Wrangler starts. Package runs must use the `buildTransitive/Kx.Cloudflare.SharpFlare.targets`
asset without a local override. A missing asset or shim must fail even
if the same file exists in the checkout. Keep locks in separate
`source/`, `source-sql/` and `package/` directories under the bridge fixture.
SQ-BRIDGE freezes the source lock for its own exit, the source-sql lock
before the first SQL integration and the package lock with SQ-PACKAGE
using a disposable rehearsal feed before candidate verification. Track
each lock in the same change that enables its mode. Repeat the locked
build on the integrated revision. Do not make early source qualification
wait for a final package. Keep direct controls separate from all three
runs. None of these results can replace SQ-WORKER.

## Build one immutable Worker

1. Consume the same six-package candidate as the other suites. Four Kx
   libraries enter the Worker. Require the `net10.0` assets of `Kx.Sqlite`,
   `Kx.Sqlite.Cloudflare` and transitive `Kx.Cloudflare.Abstractions`, plus
   the guest asset of `Kx.Cloudflare.SharpFlare`. Verify the core analyzer
   assets and the adapter's packaged JS bridge. Inspect `obj/project.assets.json`,
   actual compiler inputs, NuGet identities and content hashes. Fail a
   desktop adapter, multiple abstraction versions, missing or duplicate
   exports, workspace substitute, Local, Tool or native provider binary.
   Compare candidate digests with the input manifest and all other
   dependencies with the reviewed host lock.
2. Use Kx SDK 11.0.101, C# 15 and the following Worker settings. Add the
   exact `SharpFlare` 0.2.1 package version plus the candidate package versions
   to the consuming central package file. The [SDK
   targets](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare.Sdk/Sdk/Sdk.targets)
   otherwise add a versioned implicit package reference that causes NU1008.
   Preserve Kx warnings, analyzers and central package management.
3. Lock the resolved NetWasm 0.16.1 toolchain for each build host. Create
   each `packages.<host-rid>.lock.json` by restoring on that host, inspect it
   and commit the locks alongside the template, separating bridge modes
   and the packaged Worker. Include linux-x64 for
   Linux CI and osx-arm64 for the research host. Allow the [candidate
   identity substitution](../product-ci.md#build-one-candidate-set) only
   in the staged lock. Restore locked in a fresh cache. Pin Node 24.23.0,
   npm 11.21.3, Wrangler 4.176.0, Miniflare 5.20261216.0 and workerd
   1.20261216.1. Check the actual executables and installed package graph
   against both suites' pins. Check the [NetWasm toolchain terms](https://www.nuget.org/packages/NetWasm.Sdk/0.16.1/License)
   for the intended use.
4. Build once in a clean directory. Verify the generated manifest lists
   fetch and the named DO, the module begins with Wasm magic bytes, and
   the bundle contains the expected generated mapper and bridge entry
   points. Fingerprint all launch inputs, including the module, shim,
   interop assets, config and schema. Disable Wrangler custom rebuilds,
   file edits and automatic config overrides during the run.

```xml
<Project Sdk="SharpFlare.Sdk/0.2.1">
  <PropertyGroup>
    <TargetFramework>net10.0-netwasm</TargetFramework>
    <LangVersion>15.0</LangVersion>
    <SharpFlareDisableImplicitReference>true</SharpFlareDisableImplicitReference>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="SharpFlare" />
    <PackageReference Include="Kx.Cloudflare.SharpFlare" />
    <PackageReference Include="Kx.Sqlite" />
    <PackageReference Include="Kx.Sqlite.Cloudflare" />
  </ItemGroup>
</Project>
```

## Compose the Worker

Only the Worker entry points see both the SharpFlare implementation
and the SQL adapter. Use the same composition in the `source-sql` runs.
The shared request handlers take a `DslContext` and complete all work
before their borrowed binding expires.

```csharp
// Inside the D1 request handler
using var db = env.GetD1("DB");
using var d1 = SharpFlareBindings.D1(db);
var ctx = CloudflareContexts.D1(d1);
return await RunD1CaseAsync(ctx, caseId);
```

```csharp
// Inside the addressed Durable Object
using var storage = SharpFlareBindings.DurableObject(State.Storage);
var ctx = CloudflareContexts.DurableObject(storage);
async Task AwaitStorageAsync()
{
    _ = await State.Storage.GetRawJsonAsync("barrier");
}
return await RunDurableCaseAsync(ctx, caseId, AwaitStorageAsync);
```

SQ-BRIDGE supplies the test-only `Func<Task>` above at the composition
root. The minimal guest passes it to the async storage callback test.
The SQL guests pass it to the async transaction test. Register the
request, object, callback and before/after events for the actual awaited
host call. Finish every cursor first. In W05 await after the write
and before return or throw. In the BC08 candidate await between reading
and updating the counter. Keep the direct BC08 `txn.get` control
independent. Never expose a storage handle, SDK type or KV operation on
the SQL API or portable binding contract. Reject completed-task and timer
substitutes and an await moved outside the closure.

Require one disposal per owned child, then the wrapper, then the D1
database. The Worker borrows DO storage from its object. Verify a
captured context fails after its wrapper closes. No request-scoped
objects may remain in static state. Reject a consumer passing the raw
SDK value directly into a SQL factory with the intended type mismatch.

## Start and stop a run

Use the [tested bindings](../research/wrangler-probe.md) with name
`sqlite-worker`, local D1 database `probe` bound to `DB`, DO binding
`OBJECTS`, class `WorkerObject`,
`new_sqlite_classes` and compatibility date `2026-12-01`. Point `main` at the
entry generated by the packaged bridge from the SharpFlare shim. Preserve
the DO export and verify each dispatcher uses its owning Wasm session.
For a host-only control Worker, use a different directory and port.
Fail if config selects remote resources, a real account, a development
tunnel or a non-loopback listener. Strip credentials and start from a
directory without environment files. See [Wrangler dev](https://developers.cloudflare.com/workers/wrangler/commands/workers/#dev)
and [D1 local persistence](https://developers.cloudflare.com/d1/best-practices/local-development/).

The C# adapter passes individual arguments directly to child processes.
Follow [Kx Command](https://github.com/NeuSharp/Kx/blob/cc7271ba1f76bded94879bd1c0ef5a6f3ae78ac8/eng/Kx.Build/Command.cs)
for short commands. Use an asynchronously supervised `Process` for the
long-lived server, with redirected output drained throughout the run.
Fail unexpected exits, timeouts and unsuccessful setup or readback commands.

1. Run `npm ci` in the staged `tests/sqlite/wrangler/`. For the earlier
   bridge suite use its own staged npm inputs under `tests/sqlite/bridge/`.
   Resolve
   `bin.wrangler` from the installed Wrangler package manifest and verify
   the entry belongs to that package. Invoke the pinned Node executable
   with this absolute entry path as its first argument for every Wrangler
   command. Keep orchestration and assertions in C#.
2. Use `dotnet restore` on the staged `Worker.csproj` with `--locked-mode`
   and `--lock-file-path` set to the selected host lock. Pass the same
   lock via `NuGetLockFilePath` to the Release build with `--no-restore`.
   Apply the same checks to the bridge fixture in its own staging area.
3. Reserve separate loopback HTTP and inspector ports per process. Create
   a fresh persistence directory `state` with `Directory.CreateTempSubdirectory()`.
   Use the staged Worker directory as the working directory, set
   `WRANGLER_SEND_METRICS=false` and generate a new launch nonce separately
   from the immutable bundle. Append the following C# argument list after
   the entry path.

```csharp
string[] arguments =
[
    "dev", "--config", "wrangler.jsonc", "--local", "--no-latest",
    "--ip", "127.0.0.1", "--port", port.ToString(CultureInfo.InvariantCulture),
    "--inspector-port", inspector.ToString(CultureInfo.InvariantCulture),
    "--no-show-interactive-dev-session", "--persist-to", state.FullName,
    "--var", $"KX_TEST_LAUNCH:{nonce}"
];
```

### HTTP and persistence checks

* Poll `GET /ready` for up to 60 seconds, checking the child is alive. Require
  a compiled C# response containing the expected build ID, schema hash and
  a fresh launch nonce supplied to that process as a local Worker variable.
  Never supply the expected nonce in the request. A previously running
  copy of the same build must fail this check.
  Verify local binding modes. Disable redirects in the C# `HttpClient`.
  Retry only readiness and a confirmed launch-time port collision.
  A test request has a 30-second
  deadline and no automatic replay.
* Use `POST /case/{d1|do}/{id}` with a run ID, seed variant and object name.
  Accept only fixture IDs in the compiled registry. Return a structured
  envelope with case ID, target, variant, bridge path, phase, SQL fingerprint,
  typed bind descriptions, ordered column metadata, tagged cells, affected
  rows, error category and transaction outcome. Record preparation, execution,
  batch submissions, physical statement roles and callback entries at
  their actual boundaries, separately from setup and verification. One
  D1 batch is one dispatch. Do not infer how many statements ran in a
  rejected batch from the number submitted. Reject
  a host-authored result, a missing Wasm dispatch or a mismatched target.
* Use independent databases per parallel shard and unique DO names per
  case. Reset tables explicitly inside a shard. Never run two destructive
  resets against one D1 state. Query post-state in a separate read-only
  request that cannot create tables, seed data or run migrations.
  Reserve the rollback fixture for restart checks before any reset.
  Stop Wrangler and wait for process exit. From the same Worker directory
  run the pinned CLI with `d1 execute probe --local --json`, the same
  `--config` and absolute `--persist-to` path, and `--command` followed by
  `SELECT id,n FROM t ORDER BY id` as one argument. Require a successful
  JSON result and exactly `[(1,2),(2,3)]`. Start again with the
  same state and compare D1 and named DO readbacks. A new empty state
  must lack the fixture. Fail if the empty control also returns seeded rows.
* On every exit, including cancellation, use a C# `finally` block to signal
  the owned child process group, wait five seconds and forcibly stop only
  remaining children from this run. Await shutdown, close streams,
  recheck bundle digests and remove the run's disposable state. Preserve
  a redacted failure summary before cleanup. Never log D1 bookmark values.

## Required assertions

Each row expands to its success, rejection and boundary variants. The
full corpus remains mandatory for each applicable host, beyond these
regressions. Run both the adapter and an independent direct binding control
against independently seeded copies of the same data. Compare [typed results and transaction
effects](oracle.md) alongside the Java rendering. For each [shared control](vectors.json)
record the expected Worker behavior. Include the integer-division transport
case and both SQL transaction-control refusals from the research run.

For all [multi-step controls](edge-cases.md), record the source ID, step
and expected disposition independently on D1 and DO. Replay portable
queries using typed parameters. Adapt owned transaction steps to the legal
host boundary and explicitly test a rejected SQL control. Where an
intermediate transaction state cannot be read, check a second request's
committed state and instrument dispatch and callback traces. A batch
rollback cannot stand in for a successful partial-effect test. Compare
observed host error categories and effects separately from native extended
SQLite codes. Preserve any unsupported distinction as a negative case.
The [local state replay](../research/edge-hosts.md) covers all 32 scripts
with 42 D1 and 38 DO variants. Retain each separate read. Follow the
[local protocol](local.md), [BC01–BC08](../research/binding-controls.md),
[direct SQL and HTTP costs](../research/local-costs.md) and [payload
sweep](../research/transport-controls.md). SQ-WORKER must repeat these on
the package even where the earlier raw binding succeeded.

| Group | Exercise and verdict |
| --- | --- |
| W01 Build and mapping | Load generated tables and a generated nested projection under AOT. Execute a fluent `Select` with aliasing and joins. Compare duplicate labels by ordinal, empty metadata, nullable outer joins, blobs, zero-length blobs and invalid conversions. Verify D1 `raw({columnNames:true})` and DO `columnNames` with `raw()`. Never collapse columns through a dictionary. |
| W02 Query parity | Run the [jOOQ cases](../research/jooq-probe.md) as original C# DSL, including seek with repeated binds, recursive CTE, ties, filtered window, UNION ALL, anti join, nested MULTISET and RETURNING. Also compose recursion, outer join, running sum and ordered correlated JSON as in the probe. Compare ordering, duplicates, SQL NULL, empty nested collections and post-state. Require independently authored expected values for edition-limited transforms. |
| W03 D1 transaction | Seed `t(id INTEGER PRIMARY KEY,n INTEGER NOT NULL)` with `(1,2),(2,3)`. Batch an insert of `(3,9)` then duplicate `(1,0)`. Require a constraint failure, no id 3, and identical state after restart. Repeat with first and last faults, success, mixed reads and writes, and a trigger. For an insert plus mirror trigger distinguish one direct change from two physical changes. Check adjacent `changes()` in the same batch. Reject interactive callbacks, nested scopes and explicit SQL transaction control before dispatch. Confirm zero writes and zero callback invocations. |
| W04 D1 sessions | On `WithSession` exercise first-primary, first-unconstrained and a previously obtained bookmark. Verify a single session per logical flow. With first-primary, check that a bookmark is absent before the first operation and available after success. With an input bookmark, preserve its lower bound. Check read-your-write via session.prepare and session.batch. Keep two sessions isolated. Assert no bookmark or handle escapes a request except an explicitly exported opaque value. A local emulator cannot prove geographic read replication. |
| W05 DO transaction | Exercise a C# callback re-entered from `transactionSync` and separately the asynchronous `storage.transaction` bridge with an awaited same-object storage operation. Require read-after-write, return value, rollback on exception and duplicate key, and durable state on successful exit. Cover sync/sync, async/sync and async/async outer/inner pairs. Start empty. Insert one outer row, catch a failed inner insert and observe count 1. Insert one inner row successfully and commit both scopes for count 2. In a new outer transaction commit another inner insert then abort the outer scope. The count must remain 2. Reject a sync outer with async inner, stale callbacks and cross-object use. Verify transaction handle disposal on each path. |
| W06 DO isolation | Use objects A and B with identical keys and different values. Issue overlapping increments with a fixed total on A, then read both. Assert exact committed count, unchanged B and persistence by name across restart. A failed request cannot leave bridge handles accessible to the next request. |
| W07 Affinity and precision | Test `3/2`, `typeof`, text comparison, `json_array`, nullable sums and integer boundaries at ±(2^53−1), ±2^53, ±(2^53+1) and signed 64-bit endpoints. On Workers compare `(+CAST(? AS INTEGER))` over checked decimal text and the real-valued form with native results. Require lossless transport or the designed precision error for unprotected results. Confirm that `'1'=+CAST(? AS INTEGER)` is false for 1. |
| W08 Limits and capability | Exercise 99, 100 and 101 physical variables and result widths, including expansions that cross a limit only after lowering. Exercise documented UTF-8 byte and nesting limits at n−1, n and n+1 with bounded generated inputs. Check compound terms at 4, 5 and 6, 49/50/51-byte LIKE patterns, and the portable DO 32-argument bound separately from the local 127-argument observation. Test denied functions, TEMP, raw transaction statements and ambiguous multiple statements. Require zero provider calls on a contract rejection, no hidden inlining, no silent batch splitting and a recorded result for each fallback. |
| W09 DDL and optional engines | Verify strict and without-rowid tables, stored columns, partial expression indexes, views, triggers and foreign keys. Test FTS5 MATCH, RTree ranges, JSONB, json_each, UPDATE FROM, right/full joins and windows with exclusion. Record exact host operation probes. A missing expected feature blocks that profile. A designed host exclusion needs its own negative case. |
| W10 Failure semantics | Cancel before dispatch, cut a response after dispatch, force conversion failure after a write and abort a callback. Distinguish a known rollback, committed write and unknown outcome. Require no automatic mutation retry. Reject a stale session, disposed cursor or operation outside its owning request. Reissue a clean request to check state isolation. |

### Controls that distinguish a false pass

* In **W01** compare empty `SELECT 1 AS x,2 AS x WHERE 0` and zero-match
  RETURNING metadata through both ordinal and batch paths. D1 raw has
  a header. D1 object batches have no keys when empty. Require the
  adapter's ordered metadata from the known projection or preflight
  refusal of an unknown shape. Test labels `3`, `1`, `__proto__` and
  `constructor` in that order with distinct values. Verify embedded NUL
  text using `hex` and `octet_length`, separately from empty BLOB and NULL.
* In **W03 and W04** run the same batch on the database and a session. Submit the
  mirror-trigger insert, a same-value matched update and an unmatched
  update with an adjacent count query after each in one D1 batch.
  Require three logical counts `[1,1,0]` from six physical statements
  and check both tables. For a view whose INSTEAD OF INSERT trigger
  inserts one base row, require one RETURNING row but zero direct
  changes. Repeat the count checks inside a DO transaction. In a D1
  session commit one write, then fail a later batch. The earlier write
  must survive. Separately reject an atomic optimistic batch unless a
  stale version can abort the entire batch at the database.
* For **W03 and W05** independently seed `t(id INTEGER PRIMARY KEY,n INTEGER
  UNIQUE)` with `(1,2),(2,3)`. Run `INSERT OR FAIL INTO t VALUES(4,5),(5,2)`.
  Catch outside the SQL call and read again by request. In the pinned
  direct controls DO retains `(4,5)`, D1 and its session retain only
  the seed. Now add an earlier insert of `(3,4)` in the same batch or
  transaction and let the failure escape. Require just the seed on both
  hosts. Repeat with OR ROLLBACK on disposable direct bindings. The pinned
  hosts returned an internal error and the next read showed only the
  seed. Keep that observation separate from a constraint verdict. Verify
  the adapter refuses the unqualified full-rollback path before dispatch.
* In **W05 and W06** observe each failing child's new row **before**
  throwing. Compare exact keys after the child, parent and restart.
  Count a real bridged storage await between the async write and exit.
  A completed task or a timer cannot prove participation in storage.
  Issue overlapping read-modify-write callbacks carrying distinct
  request IDs and verify one committed effect per ID alongside the
  counter total. A single SQL increment alone cannot test callback
  isolation.
* In **W07** insert `9223372036854775807` into a fresh table as checked
  decimal text with the integer marker. Assert exact `RETURNING CAST(id
  AS TEXT)`, direct count 1 and an exact independent text readback.
  Never accept a rounded JS row ID or SharpFlare's fallback zero as the
  identity. Probe `SELECT typeof(1e999),1e999,NULL` and its negative
  counterpart before JSON encoding. Local D1 raw pairs `real` with null.
  A DO raw cursor exposes infinity. A protected nullable REAL projection
  must report precision loss while a genuine SQL NULL passes. Exercise a
  valid finite value in the same projection and a volatile expression
  whose evaluation cannot be duplicated.
* In **W10** inject a lost reply between the real binding and the adapter,
  before the adapter sees confirmation. Allow the real write to finish,
  then drop its reply. Require one dispatch, an unknown outcome and the
  committed effect in a subsequent read. Separately fail mapping after
  confirmed D1 success and inside a DO transaction. Require the D1
  mutation to persist and the DO mutation to roll back. An HTTP client
  timeout alone supplies no evidence of which stage failed. Record
  [service retries and timeout behavior](https://developers.cloudflare.com/d1/best-practices/retry-queries/)
  independently of adapter calls.
* For **W10** replay [P06 variants a–f](../tasks/SQ-PORTS.md#required-traces).
  Register fixture-only port decorators in the composition root before
  the immutable build. Select each by a named case. The lost-reply
  decorator awaits real execution then suppresses both the result and
  confirmation metadata before returning Unconfirmed to the SQL adapter.
  For a decode or cleanup fault keep the actual prior observation.
  Record separately the underlying binding trace, injected phase,
  adapter-visible evidence, SQL outcome and fresh readback. Remove no
  positive host controls. An injected abort cannot prove rollback.
  Check callback counts, exact owner releases and no pending task at
  request exit. Require every variant on the relevant host and reject
  missing, duplicated or relabeled fault evidence.

[Cloudflare D1 batches and sessions](https://developers.cloudflare.com/d1/worker-api/d1-database/),
[prepared statement results](https://developers.cloudflare.com/d1/worker-api/prepared-statements/)
and [DO storage transactions](https://developers.cloudflare.com/durable-objects/api/sqlite-storage-api/)
define the host controls. Run command counts, tracing and rollback checks
through the packaged bridge too. Do not infer Worker capabilities from a
desktop SQLite version.

## Qualify a host upgrade

For the current pin, replay the [managed port cases](../tasks/SQ-PORTS.md)
against the real adapter and prove build rejection of a modified
`kx.cf.sqlite.v1` marker and an incompatible import in separate runs.
Suppress a single optional capability in a test fixture, verify the
dependent operation fails before dispatch and execute an unaffected
operation. Report that fixture separately from positive coverage.
Include the [portable proof](../product-ci.md#portable-proof) with every
host change. Only the pinned SharpFlare implementation is required now.

For a replacement run the [paired trial](local.md#host-upgrade-evidence). Preserve the last passing
host and run a second isolated build with its own locks, toolchain and
bundle hashes. Freeze all five portable archives from the integrated candidate,
query source, schema, inputs and case IDs fixed. Rebuild each guest,
changing only host wiring and packaging. Inspect resolved SDK imports
and selected DLL hashes even if only the target framework changed. A different selected DLL requires asset review. Replay the port
cases and W01–W10 on both builds. For each case compare SQL fingerprints,
bind order, tagged values, effects after restart, failure stages, callback
counts and resource lifetimes. Compare the same [cost controls](local.md)
and review trimming and AOT diagnostics. Requalify changed capabilities
through updated controls before switching the pin. A missing
case or failed replacement leaves the known-good configuration selected.

## Finish

Return the [standard evidence bundle](../product-ci.md#bundle-format) to
the NUKE runner. Require one verdict per full expected key, including
the runner, target, seed, step and variant. Fail on missing,
duplicate, skipped, wrong-target, unknown, timed-out or mismatched results.
Retain build and tool versions, immutable input hashes, environment profile,
case counts by disposition and first failing seeds with redacted traces.
Compare results by deterministic case ID across shards. A passing local
run establishes the Wrangler profile only. Remote quotas, geographic
replication, deployed Worker startup and production latency require separate
evidence before making those claims.
