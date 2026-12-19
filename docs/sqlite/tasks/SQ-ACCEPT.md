# SQ-ACCEPT · Reconcile all evidence and close the SQLite parity ledger

Design commit `d25ed734fc328f1e8df027eba347c15dc57ca8f6`

Start dependencies `SQ-CI, SQ-SURFACE`

Additional acceptance dependencies `SQ-CONSUMER, SQ-WORKER, SQ-DIFF`

## Inputs

- [SCOPE revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/surface/README.md)
- [ARCH revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/contracts/architecture.md)
- [API revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/api/csharp.md)
- [QUERY revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/sql/queries.md)
- [EXPR revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/sql/expressions.md)
- [DML revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/sql/mutations.md)
- [DDL revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/sql/ddl.md)
- [GEN revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/api/codegen.md)
- [MAP revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/api/mapping.md)
- [LOCAL revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/runtime/local.md)
- [CF revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/runtime/cloudflare.md)
- [TX revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/runtime/transactions.md)
- [SERV revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/contracts/services.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [surface](../acceptance/surface.md) and [oracle](../acceptance/oracle.md) and [consumer](../acceptance/consumer.md) and [wrangler](../acceptance/wrangler.md).

## Exclusive writes in Kx

- `eng/sqlite/accept/`
- `tests/sqlite/accept/`
- `tests/Kx.Sqlite.Tests/Accept/`
- `eng/sqlite/suites/accept/`
- `tests/sqlite/surface/bindings/SQ-ACCEPT.json`
- `tests/sqlite/corpus/SQ-ACCEPT/`

## Implementation sequence

1. From a clean integrated source tree run independent suites and retain package, fixture and host digests. Reconcile feature, member, transition, compiler, case and capability reports across all three execution profiles. Re-run surface closure with final assemblies.
2. Reject unresolved dispositions, host skips, missing transition witnesses, unqualified emulations, unreviewed deltas, stale inputs, unexpected warnings and unproved transaction guarantees. Deliberately drop one backend and substitute a stale package to prove the gate detects both.
3. Record exact counts, disagreements, commands and environment in the evidence format. Hand the result to the maintainer without merging or releasing. For a failure retain the smallest reproducer and reopen the unique owner plus affected dependents.

## Exit

```sh
python3 eng/sqlite/verify.py --suite accept
```

Every required key is present and successful for one commit. Negative capabilities have before-I/O evidence. This gate cannot certify remote Cloudflare behavior from a local run.
