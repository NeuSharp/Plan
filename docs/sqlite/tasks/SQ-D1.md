# SQ-D1 · Execute prepared commands, atomic batches and sessions on D1

Design commit `7bf0635d69f874d2d14e07ab4a8568dd630b81da`

Start dependencies `SQ-CORE, SQ-BRIDGE`

Additional acceptance dependencies `SQ-CI`

## Inputs

- [CF revision 3](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/runtime/cloudflare.md)
- [TX revision 2](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/runtime/transactions.md)
- [MAP revision 2](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/api/mapping.md)
- [NUKE revision 1](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/contracts/nuke.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [wrangler](../acceptance/wrangler.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite.Cloudflare/D1/`
- `tests/sqlite/d1/`
- `tests/Kx.Sqlite.Tests/D1/`
- `tests/sqlite/surface/bindings/SQ-D1.json`
- `tests/sqlite/corpus/SQ-D1/`
- `eng/Kx.Build/Sqlite/Suites/d1/`
- `eng/Kx.Build.Tests/Sqlite/d1/`

## Implementation sequence

1. Implement CloudflareContexts.D1 through bound prepared statements. Use the bridge for raw ordinal results and session affinity. Adapt integer, REAL, NULL and BLOB slots, bound SQL size and physical counts before dispatch. Keep reading and writing metadata distinct.
2. Implement ordered session and database batches. Retain bookmarks only in the caller's session. Use direct changed counts for optimistic checks. Keep RETURNING results separate from changes and billing. Reject interactive callbacks and direct transaction statements before invoking the user.
3. Run real Worker cases for duplicate aliases, trigger-inclusive metadata, 100/101 bind counts, duplicate-key rollback and post-failure reread. Confirm a session can see its own write and never infer transaction isolation from a bookmark.
4. Check partial-write conflict policies against standalone D1, a session and an atomic batch. Re-read committed keys after every error. Reject settings the measured host cannot preserve. Test a failed reply without advancing the saved bookmark.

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
