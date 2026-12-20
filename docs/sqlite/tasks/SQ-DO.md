# SQ-DO · Execute object-local commands and callback transactions

Design commit `98f0b7876532362b132cc12b0acb64f40df80789`

Start dependencies `SQ-CORE, SQ-BRIDGE`

Additional acceptance dependencies `SQ-CI`

## Inputs

- [CF revision 4](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/runtime/cloudflare.md)
- [TX revision 3](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/runtime/transactions.md)
- [MAP revision 3](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/api/mapping.md)
- [NUKE revision 1](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/contracts/nuke.md)
- [VERIFY revision 1](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/contracts/local-verification.md)
- [QUAL revision 1](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/contracts/qualifications.md)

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

From Plan print the frozen work for this packet. Apply the [local protocol](../acceptance/local.md) and stage `tests/sqlite/corpus/SQ-DO/local-controls.json` in Kx. This read-only command verifies inputs. The Exit command separately tests the implementation.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-DO
```

Run BC01–BC06 and BC08, the 38 object trajectories and stable versus varying text. Check cursor completion, callback isolation and persistence after restart.

[binding controls](../research/binding-controls.md) · [edge hosts](../research/edge-hosts.md) · [transport controls](../research/transport-controls.md) · [local costs](../research/local-costs.md)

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
dotnet run --project eng/Kx.Build -- VerifySqlite --suite do
```

The correct object alone changes. Both supported callback mechanisms commit and roll back exactly as declared. Direct SQL BEGIN and SAVEPOINT never reach storage.
