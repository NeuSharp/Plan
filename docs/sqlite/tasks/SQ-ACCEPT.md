# SQ-ACCEPT · Reconcile all evidence and close the SQLite parity ledger

Design commit `7bf0635d69f874d2d14e07ab4a8568dd630b81da`

Start dependencies `SQ-CI, SQ-SURFACE`

Additional acceptance dependencies `SQ-CONSUMER, SQ-WORKER, SQ-DIFF`

## Inputs

- [SCOPE revision 2](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/surface/README.md)
- [ARCH revision 3](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/contracts/architecture.md)
- [API revision 2](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/api/csharp.md)
- [QUERY revision 2](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/sql/queries.md)
- [EXPR revision 2](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/sql/expressions.md)
- [DML revision 2](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/sql/mutations.md)
- [DDL revision 2](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/sql/ddl.md)
- [GEN revision 3](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/api/codegen.md)
- [MAP revision 2](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/api/mapping.md)
- [LOCAL revision 2](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/runtime/local.md)
- [CF revision 3](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/runtime/cloudflare.md)
- [TX revision 2](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/runtime/transactions.md)
- [SERV revision 2](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/contracts/services.md)
- [NUKE revision 1](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/contracts/nuke.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [surface](../acceptance/surface.md) and [oracle](../acceptance/oracle.md) and [consumer](../acceptance/consumer.md) and [wrangler](../acceptance/wrangler.md).

## Exclusive writes in Kx

- `tests/sqlite/accept/`
- `tests/Kx.Sqlite.Tests/Accept/`
- `tests/sqlite/surface/bindings/SQ-ACCEPT.json`
- `tests/sqlite/corpus/SQ-ACCEPT/`
- `eng/Kx.Build/Sqlite/Acceptance/`
- `eng/Kx.Build/Sqlite/Suites/accept/`
- `eng/Kx.Build.Tests/Sqlite/accept/`

## Implementation sequence

1. Implement the C# reconciliation checker under `eng/Kx.Build/Sqlite/Acceptance/` and the `accept` adapter in `eng/Kx.Build/Sqlite/Suites/accept/`. Begin with synthetic pass and fail bundles in `eng/Kx.Build.Tests/Sqlite/accept/`. Verify that `VerifySqlite --suite all --list-cases` plans all required suites, modes, hosts and variants. Fail an attempt to qualify a filtered run.
2. After the acceptance dependencies arrive, use the shared NUKE runner on one clean integrated revision. Run the planned shards with private output directories and preserve source, package, fixture and host digests. Execute surface closure against the final assemblies and consumer evidence. Collect immutable outputs under a single bundle root. Use `VerifySqlite --suite all --inputs <root>` for full reconciliation. The coordinator verifies existing observations without rerunning the independent consumers. Keep acceptance separate from its own inputs.
3. Reconcile feature, member, transition, compiler, case and capability reports across all three execution profiles. Check exact set equality for 31,732 baseline keys plus additions, each translated example and all 69 local scenarios with every required step and profile outcome. A first owner, unexecuted case or sole renderer observation cannot close a query.
4. Reject unresolved dispositions, host skips, missing transition witnesses, unqualified emulations, unreviewed deltas, stale inputs, unexpected warnings and unproved transaction guarantees. Deliberately drop one backend, duplicate a shard and substitute a stale package in separate runs. Verify each reaches its intended failure.
5. Record exact counts, disagreements, commands and environment in the evidence format. Hand the result to the maintainer without merging or releasing. For a failure retain the smallest reproducer and reopen the unique owner plus affected dependents.

## Exit

```sh
dotnet run --project eng/Kx.Build -- VerifySqlite --suite accept
```

Every required key is present and successful for one commit. Negative capabilities have before-I/O evidence. This gate cannot certify remote Cloudflare behavior from a local run.
