# SQ-LOCAL · Implement the Microsoft.Data.Sqlite executor

Design commit `d25ed734fc328f1e8df027eba347c15dc57ca8f6`

Start dependencies `SQ-CORE`

Additional acceptance dependencies `SQ-CI`

## Inputs

- [LOCAL revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/runtime/local.md)
- [ARCH revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/contracts/architecture.md)
- [TX revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/runtime/transactions.md)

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
3. Test in memory and in a temporary file with two connections. Force lock contention, timeout, cancelled reads, stale lease, duplicate labels, BLOBs and int64 boundaries. Reopen independently to inspect effects and remove all files after disposal.

## Required behavior

| Feature | Decisive check |
| --- | --- |
| `provider` | Preserve int64 extrema, BLOBS, duplicate aliases and ownership after exceptions |

## Exit

```sh
python3 eng/sqlite/verify.py --suite local
```

Every reader and lease closes exactly once. External connections and transactions survive child completion and an interrupted write has a recorded outcome.
