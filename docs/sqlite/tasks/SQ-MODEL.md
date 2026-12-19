# SQ-MODEL · Provide model editing, settings, diagnostics and mocks

Design commit `7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc`

Start dependencies `SQ-CORE`

Additional acceptance dependencies `SQ-API`

## Inputs

- [SERV revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/contracts/services.md)
- [ARCH revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/contracts/architecture.md)
- [API revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/api/csharp.md)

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
4. Execute all whole-table guard modes after NoCondition removal and after visitor substitution. For listeners A/B, inject faults at start, render, bind, fetch and cleanup. Compare reached events against the exact ordering and redaction rules in SERV.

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
python3 eng/sqlite/verify.py --suite model
```

No-op edits preserve identity, shared subtrees keep their independent occurrences, and mock observations detect missing binds and unwanted dispatch.
