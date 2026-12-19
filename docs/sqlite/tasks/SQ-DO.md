# SQ-DO · Execute object-local commands and callback transactions

Design commit `d25ed734fc328f1e8df027eba347c15dc57ca8f6`

Start dependencies `SQ-CORE, SQ-BRIDGE`

Additional acceptance dependencies `SQ-CI`

## Inputs

- [CF revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/runtime/cloudflare.md)
- [TX revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/runtime/transactions.md)
- [MAP revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/api/mapping.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [wrangler](../acceptance/wrangler.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite.Cloudflare/Durable/`
- `tests/sqlite/durable/`
- `tests/Kx.Sqlite.Tests/Do/`
- `eng/sqlite/suites/do/`
- `tests/sqlite/surface/bindings/SQ-DO.json`
- `tests/sqlite/corpus/SQ-DO/`

## Implementation sequence

1. Bind CloudflareContexts.DurableObject to one SQLite-backed object context. Consume raw SQL cursors by ordinal, preserve changes and resource counters and forbid cursor escape across an await. Validate capability-specific statement and function limits.
2. Implement provider callbacks for transactionSync and separately qualified async storage.transaction. Keep fresh handles per nesting level. Reject mixed or unsupported nesting before executing the inner delegate. Preserve escaping exceptions until the storage API has rolled back.
3. Execute committed, failed, nested and awaited cases against A and verify persistence via a second request. Repeat against B to prove isolation. Include a write followed by a throwing managed reader delegate (the real mapping failure is repeated in SQ-TX), a nested commit with outer failure and a key violation.

## Required behavior

| Feature | Decisive check |
| --- | --- |
| `durable` | Two object IDs isolate data, drain cursor before callback exits and prevent object handle leakage |

## Exit

```sh
python3 eng/sqlite/verify.py --suite do
```

The correct object alone changes. Both supported callback mechanisms commit and roll back exactly as declared. Direct SQL BEGIN and SAVEPOINT never reach storage.
