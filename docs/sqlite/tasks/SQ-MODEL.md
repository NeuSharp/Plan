# SQ-MODEL · Provide model editing, settings, diagnostics and mocks

Design commit `39af68a0a210f1db219cc61973c9b991b40e5bfa`

Start dependencies `SQ-CORE`

Additional acceptance dependencies `SQ-API`

## Inputs

- [SERV revision 2](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/services.md)
- [ARCH revision 6](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/architecture.md)
- [API revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/api/csharp.md)
- [NUKE revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/nuke.md)
- [VERIFY revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/local-verification.md)
- [QUAL revision 1](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/qualifications.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [oracle](../acceptance/oracle.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite/Model/`
- `src/Kx.Sqlite/Diagnostics/`
- `tests/Kx.Sqlite.Tests/Model/`
- `tests/sqlite/surface/bindings/SQ-MODEL.json`
- `tests/sqlite/corpus/SQ-MODEL/`
- `eng/Kx.Build/Sqlite/Suites/model/`
- `eng/Kx.Build.Tests/Sqlite/model/`

## Local controls

From Plan print the frozen work for this packet. Apply the [local protocol](../acceptance/local.md) and stage `tests/sqlite/corpus/SQ-MODEL/local-controls.json` in Kx. This read-only command verifies inputs. The Exit command separately tests the implementation.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-MODEL
```

Run immutable branch and event traces with listener mutation and exception injection. Keep actual host results out of the mock evidence lane.

[services probe](../research/services-probe.md)

## Implementation sequence

1. Implement immutable settings derivation, typed QOM access, edit snapshots, attach/detach and a visitor keyed by node occurrence. Ensure a transformation re-enters validation and restores source spans. Bound replacement recursion.
2. Implement visit, execution, record, migration and transaction listeners, observer-safe redaction, error stage tracking and provider-independent mock outcomes. Preserve primary exceptions across failure in disposal.
3. Use a repeated predicate and change its second occurrence only. Throw at each listener boundary. Compare exact event order on early read, cancellation, nested execution and rollback. Scan captured logs for secret fixture values.
4. Execute all whole-table guard modes after NoCondition removal and after visitor substitution. For listeners A/B, inject faults at start, render, bind, fetch and cleanup. Compare reached events against the exact ordering and redaction rules in SERV.

Drive the listener and guard checks with minimal test nodes, a counting executor and scripted scope transitions. Publish guard traces for SQ-MAPPING to replay on real SQ-DML mutations and listener traces for SQ-TX to replay on actual rollback.

## Required behavior

| Feature | Decisive check |
| --- | --- |
| `qom` | Replace exactly one shared subtree and preserve remaining correlated references and binds |
| `settings` | Check override precedence and balanced events under short circuit, cancellation and mapper failure |
| `mock` | Check no secret values leak and dry run dispatch count is zero |
| `guards` | Remove the last optional predicate, verify log or throw as configured and recheck after query substitution |
| `events` | Inject a primary failure and cleanup fault, require one unwind, one disposal, redaction and original cause |

## Review inputs

Review keys · runtime 4886 · tooling 0 · manual 168 · SHA-256 `ee20710d711174f30d50c0c376b9a8eee835c6d79d0a280f8bc80a5b1a3b8127`

Use the [pinned review directory](../README.md#1-verify-the-starting-point) and reconcile this initial list with [surface closure](../acceptance/surface.md).

```sh
python3 "$review/eng/surface/queue_index.py" --packet SQ-MODEL
```

## Exit

```sh
dotnet run --project eng/Kx.Build -- VerifySqlite --suite model
```

No-op edits preserve identity, shared subtrees keep their independent occurrences, and mock observations detect missing binds and unwanted dispatch.
