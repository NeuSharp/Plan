# SQ-LOCAL · Implement the Microsoft.Data.Sqlite executor

Design commit `7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc`

Start dependencies `SQ-CORE`

Additional acceptance dependencies `SQ-CI`

## Inputs

- [LOCAL revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/runtime/local.md)
- [ARCH revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/contracts/architecture.md)
- [TX revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/runtime/transactions.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [oracle](../acceptance/oracle.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite.Local/Execution/`
- `src/Kx.Sqlite.Local/SqliteContexts.cs`
- `tests/sqlite/local/`
- `tests/Kx.Sqlite.Tests/Local/`
- `eng/sqlite/suites/local/`
- `tests/sqlite/surface/bindings/SQ-LOCAL.json`
- `tests/sqlite/corpus/SQ-LOCAL/`

## Implementation sequence

1. Bind a validated borrowed open connection or existing transaction. Discover actual engine and optional module capabilities. Implement exclusive leases, local parameter formatting, typed bind and reader paths, disposal and extended errors. Return neutral cells before generated mapping.
2. Provide transaction primitives to SQ-TX, including savepoint release, external ownership and terminal invalidation. Route registered UDFs and collations through explicit local capabilities and register no global defaults.
3. Run the [minimum SQLite control](../product-ci.md#minimum-sqlite-control) first. Test in memory and in a temporary file with two connections. Force lock contention, timeout, cancelled reads, stale lease, duplicate labels, BLOBs and int64 boundaries. Reopen independently to inspect effects and remove all files after disposal.

## Required behavior

| Feature | Decisive check |
| --- | --- |
| `provider` | Preserve int64 extrema, BLOBS, duplicate aliases and ownership after exceptions |
| `completion` | Yield a RETURNING row before final busy failure and reject reuse after engine-driven rollback |

## Review inputs

Review keys · runtime 531 · tooling 0 · manual 4 · SHA-256 `1a545604c7d04ad19f9d0ce2a0df3fd63d0cd56f757b95bff88fb788d4cf2e87`

Use the [pinned review directory](../README.md#1-verify-the-starting-point) and reconcile this initial list with [surface closure](../acceptance/surface.md).

```sh
python3 "$review/eng/surface/queue_index.py" --packet SQ-LOCAL
```

Replay [state and error controls](../acceptance/edge-cases.md) `E-STRICT-LOSS, E-STRICT-ANY`.

## Exit

```sh
python3 eng/sqlite/verify.py --suite local
```

Every reader and lease closes exactly once. External connections and transactions survive child completion and an interrupted write has a recorded outcome.
