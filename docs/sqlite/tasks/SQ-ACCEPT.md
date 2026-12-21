# SQ-ACCEPT · Reconcile all evidence and close the SQLite parity ledger

Design commit `39af68a0a210f1db219cc61973c9b991b40e5bfa`

Start dependencies `SQ-CI, SQ-SURFACE`

Additional acceptance dependencies `SQ-CONSUMER, SQ-WORKER, SQ-DIFF`

## Inputs

- [SCOPE revision 2](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/surface/README.md)
- [ARCH revision 6](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/architecture.md)
- [API revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/api/csharp.md)
- [QUERY revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/sql/queries.md)
- [EXPR revision 2](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/sql/expressions.md)
- [DML revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/sql/mutations.md)
- [DDL revision 2](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/sql/ddl.md)
- [GEN revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/api/codegen.md)
- [MAP revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/api/mapping.md)
- [LOCAL revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/runtime/local.md)
- [CF revision 6](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/runtime/cloudflare.md)
- [TX revision 4](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/runtime/transactions.md)
- [SERV revision 2](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/services.md)
- [NUKE revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/nuke.md)
- [VERIFY revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/local-verification.md)
- [QUAL revision 1](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/qualifications.md)
- [UPGRADE revision 1](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/runtime/upgrades.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [surface](../acceptance/surface.md) and [oracle](../acceptance/oracle.md) and [consumer](../acceptance/consumer.md) and [wrangler](../acceptance/wrangler.md).

## Exclusive writes in Kx

- `tests/sqlite/accept/`
- `tests/Kx.Sqlite.Tests/Accept/`
- `tests/sqlite/surface/bindings/SQ-ACCEPT.json`
- `tests/sqlite/corpus/SQ-ACCEPT/`
- `eng/Kx.Build/Sqlite/Acceptance/`
- `eng/Kx.Build/Sqlite/Suites/accept/`
- `eng/Kx.Build.Tests/Sqlite/accept/`

## Local controls

Run the [`U10`](../acceptance/local.md#host-upgrade-evidence) baseline and fault controls. Reserve the replacement column for an actual host trial.

From Plan print the frozen work for this packet. Apply the [local protocol](../acceptance/local.md) and stage `tests/sqlite/corpus/SQ-ACCEPT/local-controls.json` in Kx. This read-only command verifies inputs. The Exit command separately tests the implementation.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-ACCEPT
```

Reconcile every host cell, conditional branch, comparison and expanded key. Make each corruption independently fail. Keep unmeasured cloud behavior outside the local result.

[Product CI](../product-ci.md) · [call controls](../research/call-controls.md) · [edge hosts](../research/edge-hosts.md) · [compositions](../research/compositions.md) · [local costs](../research/local-costs.md)

## Implementation sequence

1. Implement the C# reconciliation checker under `eng/Kx.Build/Sqlite/Acceptance/` and the `accept` adapter in `eng/Kx.Build/Sqlite/Suites/accept/`. Begin with synthetic pass and fail bundles in `eng/Kx.Build.Tests/Sqlite/accept/`. Verify that `VerifySqlite --suite all --list-cases` plans all required suites, modes, hosts and variants. Fail an attempt to qualify a filtered run.
2. After the acceptance dependencies arrive, use the shared NUKE runner on one clean integrated revision. Run the planned shards with private output directories and preserve source, package, fixture and host digests. Execute surface closure against the final assemblies and consumer evidence. Collect immutable outputs under a single bundle root. Use `VerifySqlite --suite all --inputs <root>` for full reconciliation. The coordinator verifies existing observations without rerunning the independent consumers. Keep acceptance separate from its own inputs.
3. Reconcile feature, member, transition, compiler, case and capability reports across all three execution profiles. Check exact set equality for 31,732 baseline keys plus additions, each translated example and all 69 local scenarios with every required step and profile outcome. A first owner, unexecuted case or sole renderer observation cannot close a query.
4. Reject unresolved dispositions, host skips, missing transition witnesses, unqualified emulations, unreviewed deltas, stale inputs, unexpected warnings and unproved transaction guarantees. Deliberately drop one backend, duplicate a shard and substitute a stale package in separate runs. Verify each reaches its intended failure.
5. Join the SQ-PORTS managed traces, binding replay and portable result for the same source revision. Require 27 packet owners, 117 behavior comparisons and ten infrastructure comparisons. Validate the independent portable manifest and full six-package manifest separately. Replace one real binding report with a fake, leak a SharpFlare reference into the SQL adapter, and pass the five-package manifest as the final candidate in separate tests. Each must fail at the intended boundary. Do not award evidence for a future compiler or WebSocket product.
   Reconcile the U01–U09 baseline and fault keys with the portable job and final candidate. Use U10 self-tests to reject identical package hashes with changed selected DLLs, a shadow consumer symbol, an adapter trial substituted for a release rehearsal and a missing real route. Check the declared disposition independently. A future host-only claim requires a complete paired run.

6. Record exact counts, disagreements, commands and environment in the evidence format. Hand the result to the maintainer without merging or releasing. For a failure retain the smallest reproducer and reopen the unique owner plus affected dependents.

## Exit

```sh
dotnet run --project eng/Kx.Build -- VerifySqlite --suite accept
```

Every required key is present and successful for one commit. Negative capabilities have before-I/O evidence. This gate cannot certify remote Cloudflare behavior from a local run.
