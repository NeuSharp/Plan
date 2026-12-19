# SQ-DIFF · Differentially test generated complex compositions

Design commit `d25ed734fc328f1e8df027eba347c15dc57ca8f6`

Start dependencies `SQ-ORACLE, SQ-CORE`

Additional acceptance dependencies `SQ-SERVICES, SQ-TX, SQ-SELECT, SQ-PACKAGE`

## Inputs

- [QUERY revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/sql/queries.md)
- [EXPR revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/sql/expressions.md)
- [DML revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/sql/mutations.md)
- [DDL revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/sql/ddl.md)
- [MAP revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/api/mapping.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [oracle](../acceptance/oracle.md).

## Exclusive writes in Kx

- `tests/sqlite/differential/`
- `tests/sqlite/corpus/compositions/`
- `tests/Kx.Sqlite.Tests/Diff/`
- `eng/sqlite/suites/diff/`
- `tests/sqlite/surface/bindings/SQ-DIFF.json`
- `tests/sqlite/corpus/SQ-DIFF/`

## Implementation sequence

1. Build a deterministic generator from the legal receiver graph and fixture schemas. Materialize case descriptors with seeds, not SQL built from Kx. Emit paired Java and C# consumers and independent SQL or metamorphic controls. Preserve expected results separately. Publish the frozen case inputs to SQ-WORKER before local comparison. Close this packet on local evidence and join the independent Worker outputs at SQ-ACCEPT.
2. Execute singly and in compositions across degree boundaries, collations, NULLs, ties, nested window queries, CTEs, grouping, sets, pagination, DML and trigger effects. Compare typed bindings, ordinals, results, affected counts, final schema and classified exceptions.
3. Minimize disagreements without changing their failure category. Preserve the original seed and minimized case. Reject missing profile keys and inject wrong bind order, deduplicated rows and a silently dropped order clause.

## Exit

```sh
python3 eng/sqlite/verify.py --suite differential
```

Zero unexplained differences. The complete portable case set is available as immutable input to the Worker comparison and final closure.
