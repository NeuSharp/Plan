# SQ-DIFF · Differentially test generated complex compositions

Design commit `39af68a0a210f1db219cc61973c9b991b40e5bfa`

Start dependencies `SQ-ORACLE, SQ-CORE`

Additional acceptance dependencies `SQ-SERVICES, SQ-TX, SQ-SELECT, SQ-PACKAGE`

## Inputs

- [QUERY revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/sql/queries.md)
- [EXPR revision 2](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/sql/expressions.md)
- [DML revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/sql/mutations.md)
- [DDL revision 2](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/sql/ddl.md)
- [MAP revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/api/mapping.md)
- [NUKE revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/nuke.md)
- [VERIFY revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/local-verification.md)
- [QUAL revision 1](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/qualifications.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [oracle](../acceptance/oracle.md).

## Exclusive writes in Kx

- `tests/sqlite/differential/`
- `tests/sqlite/corpus/compositions/`
- `tests/Kx.Sqlite.Tests/Diff/`
- `tests/sqlite/surface/bindings/SQ-DIFF.json`
- `tests/sqlite/corpus/SQ-DIFF/`
- `eng/Kx.Build/Sqlite/Suites/diff/`
- `eng/Kx.Build.Tests/Sqlite/diff/`

## Local controls

From Plan print the frozen work for this packet. Apply the [local protocol](../acceptance/local.md) and stage `tests/sqlite/corpus/SQ-DIFF/local-controls.json` in Kx. This read-only command verifies inputs. The Exit command separately tests the implementation.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-DIFF
```

Generate the 256 frozen descriptors and specified wrong rewrites, then cover feasible axis pairs. Save the minimized counterexample per template and exact post-state.

[compositions](../research/compositions.md) · [compositions jvm](../research/compositions-jvm.md)

## Implementation sequence

1. Apply the [composition and mutation thresholds](../acceptance/oracle.md#deterministic-composition-and-mutation-gates). Build a deterministic C# generator from the legal receiver graph and fixture schemas. Materialize typed descriptors with seeds before rendering any product SQL. Emit paired Java and C# consumers and independent SQL or metamorphic controls. Preserve expected results separately. Supply the frozen inputs to SQ-WORKER before local comparison. Close this packet on local evidence and join the independent Worker outputs at SQ-ACCEPT.
2. Register `VerifySqlite --suite differential` with the `eng/Kx.Build/Sqlite/Suites/diff/` adapter. Verify the oracle bundle and candidate package digests, stage consumers outside the checkout and launch them through the shared C# runner. Execute singly and in compositions across degree boundaries, collations, NULLs, ties, nested window queries, CTEs, grouping, sets, pagination, DML and trigger effects. Compare typed bindings, ordinals, results, affected counts, final schema and classified exceptions.
3. Minimize disagreements without changing their failure category. Preserve the seed, original descriptor and minimized case. Test wrong bind order, deduplicated rows, dropped ordering, stale producer hashes and missing profile keys in `eng/Kx.Build.Tests/Sqlite/diff/`. Require deterministic case enumeration and disjoint shard coverage. Use `--case-id` for diagnosis and rerun the full suite before acceptance.

## Exit

```sh
dotnet run --project eng/Kx.Build -- VerifySqlite --suite differential
```

Zero unexplained differences. The complete portable case set is available as immutable input to the Worker comparison and final closure.
