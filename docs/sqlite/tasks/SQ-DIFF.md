# SQ-DIFF · Differentially test generated complex compositions

Design commit `7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc`

Start dependencies `SQ-ORACLE, SQ-CORE`

Additional acceptance dependencies `SQ-SERVICES, SQ-TX, SQ-SELECT, SQ-PACKAGE`

## Inputs

- [QUERY revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/sql/queries.md)
- [EXPR revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/sql/expressions.md)
- [DML revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/sql/mutations.md)
- [DDL revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/sql/ddl.md)
- [MAP revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/api/mapping.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [oracle](../acceptance/oracle.md).

## Exclusive writes in Kx

- `tests/sqlite/differential/`
- `tests/sqlite/corpus/compositions/`
- `tests/Kx.Sqlite.Tests/Diff/`
- `eng/sqlite/suites/diff/`
- `tests/sqlite/surface/bindings/SQ-DIFF.json`
- `tests/sqlite/corpus/SQ-DIFF/`

## Implementation sequence

1. Apply the [composition and mutation thresholds](../acceptance/oracle.md#deterministic-composition-and-mutation-gates). Build a deterministic generator from the legal receiver graph and fixture schemas. Materialize case descriptors with seeds, not SQL built from Kx. Emit paired Java and C# consumers and independent SQL or metamorphic controls. Preserve expected results separately. Publish the frozen case inputs to SQ-WORKER before local comparison. Close this packet on local evidence and join the independent Worker outputs at SQ-ACCEPT.
2. Execute singly and in compositions across degree boundaries, collations, NULLs, ties, nested window queries, CTEs, grouping, sets, pagination, DML and trigger effects. Compare typed bindings, ordinals, results, affected counts, final schema and classified exceptions.
3. Minimize disagreements without changing their failure category. Preserve the original seed and minimized case. Reject missing profile keys and inject wrong bind order, deduplicated rows and a silently dropped order clause.

## Exit

```sh
python3 eng/sqlite/verify.py --suite differential
```

Zero unexplained differences. The complete portable case set is available as immutable input to the Worker comparison and final closure.
