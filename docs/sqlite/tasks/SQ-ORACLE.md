# SQ-ORACLE · Establish independent Java and SQLite expected outcomes

Design commit `d25ed734fc328f1e8df027eba347c15dc57ca8f6`

Start dependencies `none`

Additional acceptance dependencies `SQ-CI, SQ-SURFACE`

## Inputs

- [SCOPE revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/surface/README.md)
- [QUERY revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/sql/queries.md)
- [EXPR revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/sql/expressions.md)
- [DML revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/sql/mutations.md)
- [TX revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/runtime/transactions.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [oracle](../acceptance/oracle.md).

## Exclusive writes in Kx

- `tests/sqlite/oracle/`
- `tests/sqlite/corpus/reference/`
- `tests/Kx.Sqlite.Tests/Oracle/`
- `eng/sqlite/suites/oracle/`
- `tests/sqlite/surface/bindings/SQ-ORACLE.json`
- `tests/sqlite/corpus/SQ-ORACLE/`

## Implementation sequence

1. Reproduce the JVM probe with both returning settings. Convert every observed positive, negative and divergence into a stable case. Seed two fresh databases. Record indexed SQL, values and type metadata before executing the public Java chain and independent SQL separately.
2. Import the Plan controls by ID and retain their independent expected rows. Add explicit assertions for the wrong last row, unsupported locks, commercial transform error and both nullable seek directions. Freeze profiles and outcomes before comparing product output.
3. Add result and exception normalization, seed reset, catalog inspection and a deterministic checksum. Shake the comparator with swapped binds, one missing duplicate and a wrong committed row. Require both replay runs to agree.

## Exit

```sh
python3 eng/sqlite/verify.py --suite oracle
```

Reference checks reproduce all recorded observations including failures. No expected result is derived from Kx output.
