# SQ-TX · Compose transaction scopes, result callbacks and batch APIs

Design commit `27e69111ccb108d48d5b69e37b7b8e5b9f190861`

Start dependencies `SQ-CORE`

Additional acceptance dependencies `SQ-LOCAL, SQ-D1, SQ-DO, SQ-DML, SQ-MAPPING`

## Inputs

- [TX revision 3](https://github.com/NeuSharp/Design/blob/27e69111ccb108d48d5b69e37b7b8e5b9f190861/docs/sqlite/runtime/transactions.md)
- [LOCAL revision 3](https://github.com/NeuSharp/Design/blob/27e69111ccb108d48d5b69e37b7b8e5b9f190861/docs/sqlite/runtime/local.md)
- [CF revision 5](https://github.com/NeuSharp/Design/blob/27e69111ccb108d48d5b69e37b7b8e5b9f190861/docs/sqlite/runtime/cloudflare.md)
- [NUKE revision 2](https://github.com/NeuSharp/Design/blob/27e69111ccb108d48d5b69e37b7b8e5b9f190861/docs/sqlite/contracts/nuke.md)
- [VERIFY revision 2](https://github.com/NeuSharp/Design/blob/27e69111ccb108d48d5b69e37b7b8e5b9f190861/docs/sqlite/contracts/local-verification.md)
- [QUAL revision 1](https://github.com/NeuSharp/Design/blob/27e69111ccb108d48d5b69e37b7b8e5b9f190861/docs/sqlite/contracts/qualifications.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [wrangler](../acceptance/wrangler.md) and [oracle](../acceptance/oracle.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite/Transactions/`
- `tests/sqlite/transactions/`
- `tests/Kx.Sqlite.Tests/Tx/`
- `tests/sqlite/surface/bindings/SQ-TX.json`
- `tests/sqlite/corpus/SQ-TX/`
- `eng/Kx.Build/Sqlite/Suites/tx/`
- `eng/Kx.Build.Tests/Sqlite/tx/`

## Local controls

From Plan print the frozen work for this packet. Apply the [local protocol](../acceptance/local.md) and stage `tests/sqlite/corpus/SQ-TX/local-controls.json` in Kx. This read-only command verifies inputs. The Exit command separately tests the implementation.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-TX
```

Execute NC-NEST and NC-LOCK, BC05–BC08 and the relevant raw rejection, batch and callback variants. Separate failed settlement from unknown outcome and fresh readback.

[command controls](../research/command-controls.md) · [binding controls](../research/binding-controls.md) · [edge hosts](../research/edge-hosts.md)

## Implementation sequence

1. Implement the transaction strategy interface, callback-bound context, nested ownership state machine and fixed plan batches in core. Request begin, commit, rollback and savepoint operations through executor capabilities. SQ-LOCAL owns local SQL control statements, SQ-D1 owns fixed batch policy and SQ-DO maps callbacks into the storage ports. Prevent root reuse or child escape. Preflight the whole batch and expose per-input outcomes.
2. Connect provider primitives without owning provider files. Test a two-account transfer requiring a result-dependent decision, two writers, inner rollback, outer rollback, mapper failure and lost response. D1 must reject the transfer callback before the first invocation.
3. Exercise fixed, repeated-bind and record batches with duplicates, early and late failure and cancellation. Verify rollback through independently obtained handles. Correlate listener order with the provider completion state.
4. Port every local state transition using the real provider. Inject COMMIT busy and deferred constraint failures separately. For each host retain independent read-back, owner identity and certainty even when the provider reports a generic error.
5. Keep core and local transaction tests runnable with no SharpFlare SDK. Test the SQL callback ownership model against faulting executors first. For acceptance stage `tests/sqlite/transactions/` through the [source-sql fixture](../acceptance/wrangler.md#stage-the-bridge-fixture) after SQ-D1 and SQ-DO. Verify real rollback on escaping managed failures, zero dispatch on rejected callbacks and no retries after lost replies. Keep the bridge's raw token checks separate from SQL scope tests. Hand the cases to SQ-WORKER for package replay.

## Required behavior

| Feature | Decisive check |
| --- | --- |
| `transaction` | Rollback on mapper error, reject D1 before callback, qualify distinct DO sync and async bridges |
| `savepoint` | Inner failure then outer commit, inner success then outer failure, prohibit raw savepoint on DO |
| `control` | Local connection must remain pinned, never send SQL transaction control to Workers |
| `batch` | Fail middle member, verify fresh read and zero surviving partial writes |
| `isolation` | Separate independent sessions and snapshots, no retry of uncertain commit |
| `partial` | Re-read effects of OR FAIL and OR ROLLBACK on each host including prior writes and actual open transaction state |

Replay [independent controls](../acceptance/vectors.json) `V-SAVEPOINT, V-TRANSACTION`.

## Review inputs

Review keys · runtime 209 · tooling 0 · manual 10 · SHA-256 `665b91ef766a61599b7e288f637ae2448c428919550fe2c639093db8b2d2890f`

Use the [pinned review directory](../README.md#1-verify-the-starting-point) and reconcile this initial list with [surface closure](../acceptance/surface.md).

```sh
python3 "$review/eng/surface/queue_index.py" --packet SQ-TX
```

Replay [state and error controls](../acceptance/edge-cases.md) `E-FK-ROLLBACK, E-FK-REPAIR, E-FK-RELEASE, E-SAVEPOINT-SHADOW, E-CHILD-COMMIT, E-TRIGGER-ABORT`.

## Exit

```sh
dotnet run --project eng/Kx.Build -- VerifySqlite --suite tx
```

Every supported success and failure path has a fresh-read witness. Illegal combinations dispatch nothing. A lost commit response remains unknown without an unsafe retry.
