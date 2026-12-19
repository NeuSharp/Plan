# SQ-ORACLE · Establish independent Java and SQLite expected outcomes

Design commit `7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc`

Start dependencies `none`

Additional acceptance dependencies `SQ-CI, SQ-SURFACE`

## Inputs

- [SCOPE revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/surface/README.md)
- [QUERY revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/sql/queries.md)
- [EXPR revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/sql/expressions.md)
- [DML revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/sql/mutations.md)
- [TX revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/runtime/transactions.md)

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
2. Import the 37 single-result and [32 multi-step controls](../acceptance/edge-cases.md) by ID. Preserve errors, transaction state, labels, storage classes and post-state per step. Replay the [services fixture](../research/services-probe.md) and create independent witnesses for every manual translation including missing or rejected Java forms. Add explicit assertions for the wrong last row, unsupported locks, commercial transform error and both nullable seek directions. Freeze profiles and outcomes before comparing product output.
3. Add result and exception normalization, seed reset, catalog inspection and a deterministic checksum. Shake the comparator with swapped binds, one missing duplicate and a wrong committed row. Require both replay runs to agree.

## Exit

```sh
python3 eng/sqlite/verify.py --suite oracle
```

Reference checks reproduce all recorded observations including failures. No expected result is derived from Kx output.
