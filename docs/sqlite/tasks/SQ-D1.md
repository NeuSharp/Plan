# SQ-D1 · Execute prepared commands, atomic batches and sessions on D1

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

- `src/Kx.Sqlite.Cloudflare/D1/`
- `tests/sqlite/d1/`
- `tests/Kx.Sqlite.Tests/D1/`
- `tests/sqlite/surface/bindings/SQ-D1.json`
- `tests/sqlite/corpus/SQ-D1/`
- `eng/Kx.Build/Sqlite/Suites/d1/`
- `eng/Kx.Build.Tests/Sqlite/d1/`

## Local controls

Run the [`U05`](../acceptance/local.md#host-upgrade-evidence) baseline and fault controls. Reserve the replacement column for an actual host trial.

From Plan print the frozen work for this packet. Apply the [local protocol](../acceptance/local.md) and stage `tests/sqlite/corpus/SQ-D1/local-controls.json` in Kx. This read-only command verifies inputs. The Exit command separately tests the implementation.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-D1
```

Compare fixed, reuse, raw, rawreuse and batch. Execute BC01–BC07 and the 42 D1 trajectories. Reject dependence on server compilation or remote bookmarks.

[binding controls](../research/binding-controls.md) · [edge hosts](../research/edge-hosts.md) · [transport controls](../research/transport-controls.md) · [local costs](../research/local-costs.md)

## Implementation sequence

1. In the D1 directory of `Kx.Sqlite.Cloudflare`, contribute `CloudflareContexts.D1(ID1Database database)` to the public static partial class shared with SQ-DO. Return a `DslContext` over an executor borrowing the port. Consume only core and `Kx.Cloudflare.Abstractions`. Implement SQ-CORE's `IExecutor` strategy for fixed batches and unavailable interactive transactions. Start with its hand-built `CommandPlan` fixture in parallel with SQ-BRIDGE and SQ-TX. Run one unchanged executor against both [SQ-PORTS](SQ-PORTS.md) doubles. Compare SQL, bind order, tagged results, failures and disposal counts. Prove a missing capability, expired lease or illegal callback yields zero prepares, writes and user callbacks.
2. Lower the immutable plan to typed cells and physical statements. Apply the integer and REAL markers, NULL and BLOB codecs, SQL byte and bind budgets before dispatch. Read raw results by ordinal. Map `CloudflareFailure` from physical position and stage to logical entry and TX outcome. Use unique safe physical names for keyed batch rows. Fail a missing key separately from NULL. Reject unprovable shape or alias rewrites before dispatch. Never inspect an SDK handle or serialize a JS object in this project.
3. Keep database and session commands on the exact `ID1Commands` owner. Rebind from the unbound statement. Dispose all derived statements after completion, then the unbound statement and any owned session. Reject nested session creation and overlap. Retain only confirmed opaque bookmarks in the caller's flow. Discard an uncertain session. Use adjacent direct counts for optimistic checks. Keep RETURNING, changes and billing separate. Reject interactive callbacks and explicit transaction SQL before user code runs.
4. Once SQ-BRIDGE passes, stage this packet's `tests/sqlite/d1/` cases in the [source-sql fixture](../acceptance/wrangler.md#stage-the-bridge-fixture). Keep SDK calls in the fixture's composition root. Run duplicate aliases, trigger-inclusive metadata, 100/101 bind counts, duplicate-key rollback and post-failure reread under Wrangler. Confirm a session can see its own write and never infer transaction isolation from a bookmark.
5. Check partial-write conflict policies against standalone D1, a session and an atomic batch. Re-read committed keys after every error. Reject settings the measured host cannot preserve. Replay [P01–P03 and P06](SQ-PORTS.md#required-traces) for both owners. Distinguish a confirmed atomic abort, conversion fault after success and a dropped reply. Verify no replay or publication of an unconfirmed bookmark. Keep nested DO cases with SQ-DO. Supply the same descriptors and expected effects for packaged W03, W04, W07 and W10.

## Required behavior

| Feature | Decisive check |
| --- | --- |
| `d1` | Read your write through a session, compare direct changes with trigger-inclusive telemetry |
| `session` | Require bookmark progression only on confirmed responses and no leaking a session across requests |

## Exit

```sh
dotnet run --project eng/Kx.Build -- VerifySqlite --suite d1
```

HTTP evidence shows an atomic fixed batch and preserved result shape. Errors after dispatch never trigger unconditional replay.
