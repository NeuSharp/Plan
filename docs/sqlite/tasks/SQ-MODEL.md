# SQ-MODEL · Provide model editing, settings, diagnostics and mocks

Design commit `d25ed734fc328f1e8df027eba347c15dc57ca8f6`

Start dependencies `SQ-CORE`

Additional acceptance dependencies `SQ-API`

## Inputs

- [SERV revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/contracts/services.md)
- [ARCH revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/contracts/architecture.md)
- [API revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/api/csharp.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [oracle](../acceptance/oracle.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite/Model/`
- `src/Kx.Sqlite/Diagnostics/`
- `tests/Kx.Sqlite.Tests/Model/`
- `eng/sqlite/suites/model/`
- `tests/sqlite/surface/bindings/SQ-MODEL.json`
- `tests/sqlite/corpus/SQ-MODEL/`

## Implementation sequence

1. Implement immutable settings derivation, typed QOM access, edit snapshots, attach/detach and a visitor keyed by node occurrence. Ensure a transformation re-enters validation and restores source spans. Bound replacement recursion.
2. Implement visit, execution, record, migration and transaction listeners, observer-safe redaction, error stage tracking and provider-independent mock outcomes. Preserve primary exceptions across failure in disposal.
3. Use a repeated predicate and change its second occurrence only. Throw at each listener boundary. Compare exact event order on early read, cancellation, nested execution and rollback. Scan captured logs for secret fixture values.

## Required behavior

| Feature | Decisive check |
| --- | --- |
| `qom` | Replace exactly one shared subtree and preserve remaining correlated references and binds |
| `settings` | Check override precedence and balanced events under short circuit, cancellation and mapper failure |
| `mock` | Check no secret values leak and dry run dispatch count is zero |

## Exit

```sh
python3 eng/sqlite/verify.py --suite model
```

No-op edits preserve identity, shared subtrees keep their independent occurrences, and mock observations detect missing binds and unwanted dispatch.
