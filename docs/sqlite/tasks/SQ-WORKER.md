# SQ-WORKER · Exercise both Cloudflare bindings through the packaged AOT Worker

Design commit `2fcb1e64213602c7bb4c759c9892acbbdc5a6be0`

Start dependencies `SQ-BRIDGE, SQ-ORACLE`

Additional acceptance dependencies `SQ-D1, SQ-DO, SQ-TX, SQ-GEN, SQ-SELECT, SQ-PACKAGE, SQ-CONSUMER, SQ-DIFF`

## Inputs

- [CF revision 6](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/runtime/cloudflare.md)
- [TX revision 4](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/runtime/transactions.md)
- [GEN revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/api/codegen.md)
- [MAP revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/api/mapping.md)
- [NUKE revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/nuke.md)
- [VERIFY revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/local-verification.md)
- [QUAL revision 1](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/qualifications.md)
- [UPGRADE revision 1](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/runtime/upgrades.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [wrangler](../acceptance/wrangler.md).

## Exclusive writes in Kx

- `tests/sqlite/worker/`
- `tests/sqlite/wrangler/`
- `tests/Kx.Sqlite.Tests/Worker/`
- `tests/sqlite/surface/bindings/SQ-WORKER.json`
- `tests/sqlite/corpus/SQ-WORKER/`
- `eng/Kx.Build/Sqlite/Suites/worker/`
- `eng/Kx.Build.Tests/Sqlite/worker/`

## Local controls

Run the [`U09`](../acceptance/local.md#host-upgrade-evidence) baseline and fault controls. Reserve the replacement column for an actual host trial.

From Plan print the frozen work for this packet. Apply the [local protocol](../acceptance/local.md) and stage `tests/sqlite/corpus/SQ-WORKER/local-controls.json` in Kx. This read-only command verifies inputs. The Exit command separately tests the implementation.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-WORKER
```

Replay all raw controls and typed equivalents on each binding. Join trajectories, semantic mutations, payload cells and cost trials to one verified package set and one Wasm digest.

[binding controls](../research/binding-controls.md) · [edge hosts](../research/edge-hosts.md) · [compositions](../research/compositions.md) · [transport controls](../research/transport-controls.md) · [local costs](../research/local-costs.md)

## Implementation sequence

1. Register the `wrangler` suite in `eng/Kx.Build/Sqlite/Suites/worker/`. Reuse SQ-BRIDGE's Wrangler supervisor and HTTP helpers. Stage `tests/sqlite/worker/Worker.csproj.in` as `Worker.csproj` outside Kx. Restore the reviewed host lock and the [four Worker libraries](../acceptance/wrangler.md#build-one-immutable-worker) from the same six-package candidate. Verify a single transitive `Kx.Cloudflare.Abstractions` identity and guest asset selection in `Kx.Cloudflare.SharpFlare`.
2. Wire `SharpFlareBindings` to `CloudflareContexts` only at the [Worker entry points](../acceptance/wrangler.md#compose-the-worker). Map each route to a compiled C# delegate and corpus case. Build once in Release with SharpFlare. Prove the evaluated JsModule guest with the SDK outputs and ordered target trace, even with `OutputType=Library`. Keep query construction, mapping and SQL tests identical to the portable sources for the shared cases.
3. Use the pinned Node runtime for the installed Wrangler CLI. Start local D1 and the SQLite-backed object class with its migration. Verify readiness against the build, schema and launch identity. Execute the shared corpus through C# query construction, both host matrices and all applicable transaction, session, cursor and precision cases. Use fresh state per shard, stable object IDs within cases and independent reads across restart. For W05 verify the fixture's awaited same-object read inside the C# callback. For W10 replay [P06 variants a–f](SQ-PORTS.md#required-traces) with separate actual and injected observations, SQL outcomes, dispatch counts and independent readbacks. Keep JS-only controls separate.
4. Test the adapter under `eng/Kx.Build.Tests/Sqlite/worker/` and managed assertions under `tests/Kx.Sqlite.Tests/Worker/`. Put host-only code in the staged guest. Test a broken route, skipped database, stale build, missing Wasm, incompatible bridge, mixed abstraction versions, incorrect compatibility date and failed SQL. Exercise cancellation and timeout. Stop every owned server and child process and remove disposable state on any outcome. Return the full case and evidence set to the NUKE runner.

## Exit

```sh
dotnet run --project eng/Kx.Build -- VerifySqlite --suite wrangler
```

Both host reports have the same expected case keys as the ledger, actual HTTP outcomes and a matching AOT hash. No deployed credentials or remote mutations are needed.
