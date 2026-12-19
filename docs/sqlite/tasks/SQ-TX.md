# SQ-TX · Compose transaction scopes, result callbacks and batch APIs

Design commit `7bf0635d69f874d2d14e07ab4a8568dd630b81da`

Start dependencies `SQ-CORE`

Additional acceptance dependencies `SQ-LOCAL, SQ-D1, SQ-DO, SQ-DML, SQ-MAPPING`

## Inputs

- [TX revision 2](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/runtime/transactions.md)
- [LOCAL revision 2](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/runtime/local.md)
- [CF revision 3](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/runtime/cloudflare.md)
- [NUKE revision 1](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/contracts/nuke.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [wrangler](../acceptance/wrangler.md) and [oracle](../acceptance/oracle.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite/Transactions/`
- `tests/sqlite/transactions/`
- `tests/Kx.Sqlite.Tests/Tx/`
- `tests/sqlite/surface/bindings/SQ-TX.json`
- `tests/sqlite/corpus/SQ-TX/`
- `eng/Kx.Build/Sqlite/Suites/tx/`
- `eng/Kx.Build.Tests/Sqlite/tx/`

## Implementation sequence

1. Implement the transaction strategy interface, callback-bound context, nested ownership state machine, begin/commit/rollback statements on local, savepoint lifecycle and fixed plan batches. Prevent root reuse or child escape. Preflight the whole batch and expose per-input outcomes.
2. Connect provider primitives without owning provider files. Test a two-account transfer requiring a result-dependent decision, two writers, inner rollback, outer rollback, mapper failure and lost response. D1 must reject the transfer callback before the first invocation.
3. Exercise fixed, repeated-bind and record batches with duplicates, early and late failure and cancellation. Verify rollback through independently obtained handles. Correlate listener order with the provider completion state.
4. Port every local state transition using the real provider. Inject COMMIT busy and deferred constraint failures separately. For each host retain independent read-back, owner identity and certainty even when the provider reports a generic error.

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
