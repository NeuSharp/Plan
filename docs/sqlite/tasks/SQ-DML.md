# SQ-DML · Implement mutations, conflict behavior and returned records

Design commit `d25ed734fc328f1e8df027eba347c15dc57ca8f6`

Start dependencies `SQ-API`

Additional acceptance dependencies `SQ-EXPR, SQ-SELECT, SQ-LOCAL, SQ-ORACLE`

## Inputs

- [DML revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/sql/mutations.md)
- [QUERY revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/sql/queries.md)
- [MAP revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/api/mapping.md)
- [TX revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/runtime/transactions.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [oracle](../acceptance/oracle.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite/Mutations/`
- `tests/Kx.Sqlite.Tests/Dml/`
- `eng/sqlite/suites/dml/`
- `tests/sqlite/surface/bindings/SQ-DML.json`
- `tests/sqlite/corpus/SQ-DML/`

## Implementation sequence

1. Build insert values, records, set, default and select sources. Add SQLite conflict algorithms, filtered targets and update predicates, excluded values and on-duplicate aliases. Preserve column omission and argument order.
2. Implement row assignment, UPDATE FROM, delete using, key-restricted modifications, eligible merge forms and truncate semantics. Choose a proved stable key on WITHOUT ROWID. Read native RETURNING rows and never identify an updated row through the last inserted key.
3. Test a trigger changing another table, ignored conflicts, an upsert of an older ID, a partial index, a shadowed rowid and a failing second input. Assert results before trigger follow-up, count and persisted state independently.

## Required behavior

| Feature | Decisive check |
| --- | --- |
| `insert` | Explicit null differs from omitted default, compare generated keys and duplicate failures |
| `insertselect` | Disambiguate ON CONFLICT with WHERE on the select, check projection count |
| `upsert` | Update non-last row, ensure false update filter returns no row and no change |
| `conflict` | Check partial statement effects, foreign keys and replacement delete trigger behavior |
| `duplicate` | Do not hide NOT NULL or CHECK failures with overly broad OR IGNORE |
| `update` | Update a composite key table, test a missing source match and reject nondeterministic control fixtures |
| `delete` | Match logical key once, preserve triggers, reject MERGE branches without equivalent conflict behavior |
| `limited` | Use declared composite key on WITHOUT ROWID and a table shadowing rowid, zero limit changes no rows |
| `returning` | UPSERT id 2 with id 5 last, verify returned id 2, trigger timing and direct changed count |

Replay [independent controls](../acceptance/vectors.json) `V-INSERTSELECT, V-UPSERT, V-RETURNING, V-UPDATE, V-DELETE, V-LIMITED`.

## Exit

```sh
python3 eng/sqlite/verify.py --suite dml
```

All affected rows and side effects match direct SQL. The default Java stale-ID counterexample returns the SQLite row in Kx.
