# SQ-DDL · Implement SQLite schema, maintenance and extension statements

Design commit `d25ed734fc328f1e8df027eba347c15dc57ca8f6`

Start dependencies `SQ-API`

Additional acceptance dependencies `SQ-EXPR, SQ-SELECT, SQ-LOCAL, SQ-SCHEMA`

## Inputs

- [DDL revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/sql/ddl.md)
- [GEN revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/api/codegen.md)
- [QUERY revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/sql/queries.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [oracle](../acceptance/oracle.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite/Schema/`
- `tests/Kx.Sqlite.Tests/Ddl/`
- `eng/sqlite/suites/ddl/`
- `tests/sqlite/surface/bindings/SQ-DDL.json`
- `tests/sqlite/corpus/SQ-DDL/`

## Implementation sequence

1. Map table, constraint, CTAS, strict and rowid options, indexes, views, triggers and virtual table definitions to validated nodes. Implement DROP and guarded ALTER operations. Use schema-aware rebuilds only under the documented transactional preconditions.
2. Classify each pragma, attached database, temp object, EXPLAIN and maintenance form by operation and backend. Test module-specific FTS5, RTree and catalog visibility. Confirm effect instead of relying on successful preparation.
3. Replay dependency-heavy migrations into fresh files, compare catalog and data, inject failure before final rename and verify recovery. Check invalid extensions and host-specific denials before dispatch.

## Required behavior

| Feature | Decisive check |
| --- | --- |
| `create` | Reject wrong storage type, inspect composite primary keys and declared affinity after CTAS |
| `index` | Exercise partial uniqueness on both sides of predicate, compare index_xinfo |
| `schema` | Trigger body with internal semicolons, abort leaves exact side effects, enforce view dependencies |
| `alter` | Probe version-specific syntax, verify indexes, triggers, foreign keys and rollback after copy failure |
| `virtual` | Tokenize trigram, test a missing token and boundary intersection and verify underlying data |
| `temp` | Local visibility ends with connection, refuse unqualified Worker use |
| `attach` | Isolated disposable local database only, no cross-database transaction claim |
| `maintenance` | Check operation-specific permissions, transaction exclusions and high-level plan properties |
| `pragma` | Read back actual setting, reject an ignored assignment, whitelist Worker forms individually |
| `extension` | Local explicit opt-in and connection lifetime, no Worker dynamic loading |

Replay [independent controls](../acceptance/vectors.json) `V-CREATE, V-SCHEMA`.

## Exit

```sh
python3 eng/sqlite/verify.py --suite ddl
```

Recreated tables preserve defaults, constraints, triggers, indexes and data. The snapshot diff is empty after an intended round trip.
