# SQ-DO · Execute object-local commands and callback transactions

Design commit `2fcb1e64213602c7bb4c759c9892acbbdc5a6be0`

Start dependencies `SQ-CORE, SQ-PORTS`

Additional acceptance dependencies `SQ-CI, SQ-BRIDGE`

## Inputs

- [CF revision 6](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/runtime/cloudflare.md)
- [TX revision 4](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/runtime/transactions.md)
- [MAP revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/api/mapping.md)
- [NUKE revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/nuke.md)
- [VERIFY revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/local-verification.md)
- [QUAL revision 1](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/qualifications.md)
- [UPGRADE revision 1](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/runtime/upgrades.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [wrangler](../acceptance/wrangler.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite.Cloudflare/Durable/`
- `tests/sqlite/durable/`
- `tests/Kx.Sqlite.Tests/Do/`
- `tests/sqlite/surface/bindings/SQ-DO.json`
- `tests/sqlite/corpus/SQ-DO/`
- `eng/Kx.Build/Sqlite/Suites/do/`
- `eng/Kx.Build.Tests/Sqlite/do/`

## Local controls

Run the [`U06`](../acceptance/local.md#host-upgrade-evidence) baseline and fault controls. Reserve the replacement column for an actual host trial.

From Plan print the frozen work for this packet. Apply the [local protocol](../acceptance/local.md) and stage `tests/sqlite/corpus/SQ-DO/local-controls.json` in Kx. This read-only command verifies inputs. The Exit command separately tests the implementation.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-DO
```

Run BC01–BC06 and BC08, the 38 object trajectories and stable versus varying text. Check cursor completion, callback isolation and persistence after restart.

[binding controls](../research/binding-controls.md) · [edge hosts](../research/edge-hosts.md) · [transport controls](../research/transport-controls.md) · [local costs](../research/local-costs.md)

## Implementation sequence

1. In the Durable directory of `Kx.Sqlite.Cloudflare`, contribute `CloudflareContexts.DurableObject(IDurableSqlStorage storage)` to the public static partial class shared with SQ-D1. Return a `DslContext` borrowing one object's storage. Reference only core and `Kx.Cloudflare.Abstractions`. Implement SQ-CORE's `IExecutor` strategy and use its hand-built `CommandPlan` fixtures before SQ-TX exists. Run one unchanged executor against both [SQ-PORTS](SQ-PORTS.md) doubles while SQ-BRIDGE develops the adapter. Compare SQL, bind order, tagged results, failures and disposal counts. Reject expired leases and missing capabilities before storage access.
2. Validate host limits and require RawOrdinals for every Exec. Consume `IDurableSqlCursor` by ordinal, copy retained cells, collect counters after exhaustion and dispose before suspending. A late cursor fault must propagate without returning partial rows. Read direct changes on the same lease. Map `CloudflareFailure` to the SQL stage, category and outcome. Never depend on a JS cursor, SDK handle or Wasm callback token here.
3. Use `TransactionSync` and `TransactionAsync` as distinct storage capabilities. Issue a fresh SQL scope over the supplied child port per nesting level. Return `SyncExit.Completed` only after successful sync work. Await the async body before closing the child. Keep results in the managed frame until successful storage exit. Exercise sync/sync, async/sync and qualified async/async. Reject a sync outer with async inner before invoking the inner delegate. Propagate managed failures through the closure and preserve the original exception after rollback. Keep host callback dispatch and token cleanup with SQ-BRIDGE.
4. Once SQ-BRIDGE passes, stage this packet's `tests/sqlite/durable/` cases in the [source-sql fixture](../acceptance/wrangler.md#stage-the-bridge-fixture). Execute committed, failed, nested and awaited cases against A and verify persistence via a second request. Repeat against B to prove isolation. Include a write followed by a throwing managed reader delegate (the real mapping failure is repeated in SQ-TX), a nested commit with outer failure and a key violation.
5. Run standalone OR FAIL and a failed transaction separately. From a second request after restarting the Worker inspect the same object and a control ID. Use the fixture's [same-object await](../acceptance/wrangler.md#compose-the-worker) inside the async callback and reject stale, late or cross-object callbacks. Replay [P04–P06](SQ-PORTS.md#required-traces) with the TX outcome map. Test pending child completion followed by outer failure, confirmed callback abort and uncertain unwind. Keep the D1 decode case with SQ-D1. Supply the same descriptors and expected effects for packaged W05, W06, W07 and W10.

## Required behavior

| Feature | Decisive check |
| --- | --- |
| `durable` | Two object IDs isolate data, drain cursor before callback exits and prevent object handle leakage |
| `objectscope` | Test two object IDs, restart persistence and a callback escaping its transaction on suspension |

## Exit

```sh
dotnet run --project eng/Kx.Build -- VerifySqlite --suite do
```

The correct object alone changes. Both supported callback mechanisms commit and roll back exactly as declared. Direct SQL BEGIN and SAVEPOINT never reach storage.
