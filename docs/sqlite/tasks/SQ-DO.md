# SQ-DO · Execute object-local commands and callback transactions

Design commit `f86d7d44d802ed1d065c278e46ec28f15628ce0d`

Start dependencies `SQ-CORE, SQ-BRIDGE`

Additional acceptance dependencies `SQ-CI`

## Inputs

- [CF revision 2](https://github.com/NeuSharp/Design/blob/f86d7d44d802ed1d065c278e46ec28f15628ce0d/docs/sqlite/runtime/cloudflare.md)
- [TX revision 2](https://github.com/NeuSharp/Design/blob/f86d7d44d802ed1d065c278e46ec28f15628ce0d/docs/sqlite/runtime/transactions.md)
- [MAP revision 2](https://github.com/NeuSharp/Design/blob/f86d7d44d802ed1d065c278e46ec28f15628ce0d/docs/sqlite/api/mapping.md)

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
4. Run standalone OR FAIL and a failed transaction separately. From a second request after restarting the Worker inspect the same object and a control ID. Force callback suspension and verify the active token cannot cross scopes.

## Required behavior

| Feature | Decisive check |
| --- | --- |
| `durable` | Two object IDs isolate data, drain cursor before callback exits and prevent object handle leakage |
| `objectscope` | Test two object IDs, restart persistence and a callback escaping its transaction on suspension |

## Exit

```sh
python3 eng/sqlite/verify.py --suite do
```

The correct object alone changes. Both supported callback mechanisms commit and roll back exactly as declared. Direct SQL BEGIN and SAVEPOINT never reach storage.
