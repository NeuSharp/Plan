# Qualify the C# Worker with Wrangler

The future product command is `python3 eng/sqlite/verify.py --suite wrangler` from
the Kx checkout. Run against local D1 **and** a SQLite-backed Durable Object.
This is an acceptance test of the compiled public packages. The [earlier
research](../research/wrangler-probe.md) established that the toolchain and
bindings work. It cannot count as a package result.

## Build one immutable Worker

| Future Kx path | Implement once |
| --- | --- |
| `tests/sqlite/corpus/` | Shared fixtures, schema snapshots, named scenarios and independent expected observations from the [oracle](oracle.md). Every expanded case has an ID, profile, expected capability and explicit success or rejection result. |
| `tests/sqlite/worker/` | `Worker.csproj`, `wrangler.jsonc`, named request handlers, generated table consumers and the two real adapters. Use the same public DSL builders as the native consumer. Never send SQL from the driver. |
| `tests/sqlite/wrangler/` | Exact `package.json`, `package-lock.json` and `run.mjs` owning process lifetime, the HTTP client, expected case inventory, comparison and evidence. |

1. Restore the candidate core and Cloudflare packages from the isolated
   product feed, including core analyzers and the packaged JS bridge. Verify
   NuGet package identity, content hashes and `obj/project.assets.json`. Core
   must resolve its net10.0 asset, Cloudflare the netwasm asset. Reject
   workspace substitutes, provider binaries, a desktop fake and missing or
   duplicated bridge exports. The package consumer must build outside the
   solution checkout as well.
2. Use the SDK pinned in Kx, C# 15 and the following Worker settings. Add the
   exact `SharpFlare` 0.2.1 package version plus the candidate package versions
   to the consuming central package file. The [SDK
   targets](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare.Sdk/Sdk/Sdk.targets)
   otherwise add a versioned implicit package reference that causes NU1008.
   Preserve Kx warnings, analyzers and central package management.
3. Lock the resolved NetWasm 0.16.1 toolchain for each build host. Create
   each `packages.<host-rid>.lock.json` by restoring on that host, inspect it
   and commit the locks alongside the test project. Include linux-x64 for
   Linux CI and osx-arm64 for the research host. Restore locked on routine
   runs. Pin Node 24.23.0, npm 11.21.3, Wrangler 4.176.0, Miniflare
   5.20261216.0 and workerd 1.20261216.1 through the driver toolchain and
   npm lock. Check the [NetWasm toolchain terms](https://www.nuget.org/packages/NetWasm.Sdk/0.16.1/License)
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
    <PackageReference Include="Kx.Sqlite" />
    <PackageReference Include="Kx.Sqlite.Cloudflare" />
  </ItemGroup>
</Project>
```

## Start and stop a run

Use the [tested bindings](../research/wrangler-probe.md) with name
`sqlite-worker`, D1 binding `DB`, DO binding `OBJECTS`, class `WorkerObject`,
`new_sqlite_classes` and compatibility date `2026-12-01`. Point `main` at the
packaged bridge entry that loads the generated Worker shim. Include the DO
export. For a host-only control Worker, use a different directory and port.
Fail if config selects remote resources, a real account, a development
tunnel or a non-loopback listener. Strip credentials and start from a
directory without environment files. See [Wrangler dev](https://developers.cloudflare.com/workers/wrangler/commands/workers/#dev)
and [D1 local persistence](https://developers.cloudflare.com/d1/best-practices/local-development/).

The wrapper prepares the feed and consumer and runs these steps from the
staged root. Treat any nonzero exit as failure.

```sh
npm ci --prefix tests/sqlite/wrangler
dotnet restore tests/sqlite/worker/Worker.csproj --locked-mode
dotnet build tests/sqlite/worker/Worker.csproj -c Release --no-restore
node tests/sqlite/wrangler/run.mjs
```

In the driver, reserve separate loopback HTTP and inspector ports per
process. Allocate a fresh absolute persistence directory with
`fs.mkdtemp`. Start this child in `tests/sqlite/worker/` with
`WRANGLER_SEND_METRICS=false`. Supply actual values for the three variables.

```sh
../wrangler/node_modules/.bin/wrangler dev --config wrangler.jsonc \
  --local --no-latest --ip 127.0.0.1 --port "$PORT" --inspector-port "$INSPECTOR" \
  --no-show-interactive-dev-session --persist-to "$STATE"
```

* Poll `GET /ready` for up to 60 seconds, checking the child is alive. Require
  a compiled C# response containing the expected build ID and schema hash.
  Verify local binding modes. Refuse redirects. Retry only readiness and a
  confirmed launch-time port collision. A test request has a 30-second
  deadline and no automatic replay.
* Use `POST /case/{d1|do}/{id}` with a run ID, seed variant and object name.
  Accept only fixture IDs in the compiled registry. Return a structured
  envelope with case ID, target, variant, bridge path, phase, SQL fingerprint,
  typed bind descriptions, ordered column metadata, tagged cells, affected
  rows, error category and transaction outcome. Include an execution counter
  incremented at the actual provider boundary, separately from setup. Reject
  a host-authored result, a missing Wasm dispatch or a mismatched target.
* Use independent databases per parallel shard and unique DO names per
  case. Reset tables explicitly inside a shard. Never run two destructive
  resets against one D1 state. Query post-state in a separate request.
  Stop Wrangler, wait for process exit, then cross-check D1 with
  `wrangler d1 execute probe --local --persist-to "$STATE" --command 'SELECT id,n FROM t ORDER BY id' --json`
  for the two-row rollback fixture. Start again with the same state and
  compare both readbacks. A new empty state must lack the fixture.
* On every exit signal the owned child process group, wait five seconds,
  forcibly stop only remaining children from this run, close streams,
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

[Cloudflare D1 batches and sessions](https://developers.cloudflare.com/d1/worker-api/d1-database/),
[prepared statement results](https://developers.cloudflare.com/d1/worker-api/prepared-statements/)
and [DO storage transactions](https://developers.cloudflare.com/durable-objects/api/sqlite-storage-api/)
define the host controls. Run command counts, tracing and rollback checks
through the packaged bridge too. Do not infer Worker capabilities from a
desktop SQLite version.

## Finish

Require one verdict per expanded case, target and seed. Fail on missing,
duplicate, skipped, wrong-target, unknown, timed-out or mismatched results.
Retain build and tool versions, immutable input hashes, environment profile,
case counts by disposition and first failing seeds with redacted traces.
Compare results by deterministic case ID across shards. A passing local
run establishes the Wrangler profile only. Remote quotas, geographic
replication, deployed Worker startup and production latency require separate
evidence before making those claims.
