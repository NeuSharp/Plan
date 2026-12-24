# SQ-DDL · Implement SQLite schema, maintenance and extension statements

Design commit `39af68a0a210f1db219cc61973c9b991b40e5bfa`

Start dependencies `SQ-API`

Additional acceptance dependencies `SQ-EXPR, SQ-SELECT, SQ-LOCAL, SQ-SCHEMA`

## Inputs

- [DDL revision 2](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/sql/ddl.md)
- [GEN revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/api/codegen.md)
- [QUERY revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/sql/queries.md)
- [NUKE revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/nuke.md)
- [VERIFY revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/local-verification.md)
- [QUAL revision 1](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/qualifications.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [oracle](../acceptance/oracle.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite/Schema/`
- `tests/Kx.Sqlite.Tests/Ddl/`
- `tests/sqlite/surface/bindings/SQ-DDL.json`
- `tests/sqlite/corpus/SQ-DDL/`
- `eng/Kx.Build/Sqlite/Suites/ddl/`
- `eng/Kx.Build.Tests/Sqlite/ddl/`

## Local controls

From Plan print the frozen work for this packet. Apply the [local protocol](../acceptance/local.md) and stage `tests/sqlite/corpus/SQ-DDL/local-controls.json` in Kx. This read-only command verifies inputs. The Exit command separately tests the implementation.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-DDL
```

Replay native and rebuilt changes with sequence preservation, injected copy/rename/index/final-check failures, hidden columns, dependencies and restricted PRAGMAs.

[binding controls](../research/binding-controls.md) · [call controls](../research/call-controls.md)

## Implementation sequence

1. Map table, constraint, CTAS, strict and rowid options, indexes, views, triggers and virtual table definitions to validated nodes. Implement DROP and guarded ALTER operations. Use schema-aware rebuilds only under the documented transactional preconditions.
2. Classify each pragma, attached database, temp object, EXPLAIN and maintenance form by operation and backend. Test module-specific FTS5, RTree and catalog visibility. Confirm effect instead of relying on successful preparation.
3. Replay dependency-heavy migrations into fresh files, compare catalog and data, inject failure before final rename and verify recovery. Check invalid extensions and host-specific denials before dispatch.

Run copy and recovery against SQ-LOCAL transaction primitives and the SQ-SCHEMA fixture. Check catalog, data and sequence state from a fresh connection. SQ-SERVICES replays the same interruptions with the migration journal. Supply module and denial probes to SQ-WORKER for verification on each binding.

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
| `rebuild` | Preserve row identities, deleted AUTOINCREMENT high-water mark, partial indexes, referencing views and trigger order dependencies |

Replay [independent controls](../acceptance/vectors.json) `V-CREATE, V-SCHEMA`.

## Regression cases to add to the ddl suite

Use one disposable database per case and a second connection for visibility and reopen checks. Save the Java declaration, annotation, rendered text or error and a separate SQLite control. For every schema change capture sqlite_source_id(), relevant capabilities and settings, before/after catalog SQL, named PRAGMA fields and data probes. For every failure verify the surviving schema and data, including results after reopening. Keep native SQLite additions distinguishable from OSS spellings.

1. In `ddl-declare`, compare single, collection and variadic declaration forms, named and unnamed constraints and foreign keys at typed degrees 1 through 22 plus dynamic N. Round-trip nullability, default expressions, enum checks, generated flags, collations and conflict policies. Test the three primary-key declarations in DDL against DEFAULT VALUES. Require `(rowid,i)` equal to `(1,NULL)`, `(1,NULL)` and `(1,1)` in that order. Exercise mismatched parent uniqueness, a composite null component, all five referential actions on update and delete and immediate versus deferred checks.
2. In `ddl-copy`, replay both aggregate WithNoData controls. Require zero rows with the wrapper and one zero count with the faulty inner filter. Test the explicit CTAS name list on a, yielding num INT and txt TEXT with three rows or none. Reject mismatched widths. Check defaults, keys and collations independently. Re-run a guarded table creation with an insert and standalone indexes and prove no duplicate copy or unintended index creation.
3. In `ddl-dependent`, test an unnamed descending index with Include and ExcludeNullKeys, a unique variant, an expression, partial predicates and schema-qualified DropIndex.On. Compare index_xinfo key and auxiliary terms. The read-only view of b must expose `[NULL,1,1,1,2]`. Verify INSTEAD OF writes separately. Test DROP TRIGGER twice with IF EXISTS, literal and computed RAISE, ignored UPDATE OF typos, forbidden body syntax and a rollback after a failing trigger.
4. In `ddl-alter`, use the DDL chapter's z table and four version controls. Record each ALTER separately, including named foreign-key drops, CHECK additions, NOT NULL changes, rowid aliases and empty versus populated STORED additions. For the NATURAL JOIN rename compare view rows before and after. Test both legacy_alter_table settings. Inject faults during copy, rename and index recreation, then check dependent SQL, rows, sequence history, journal, foreign-key state and lease cleanup. Preserve refused or unsupported outcomes by operation instead of skipping an entire engine.
5. In `ddl-local`, shadow main.a with temp.a. Two guarded temporary drops must leave main.a untouched. Repeat name resolution with an attached file, verify cleanup on lease return and inspect via a second connection. Compare strict and wr flags and both index terms for aq. Test ignored PRAGMAs, foreign_key_check separately from integrity_check, REINDEX EXPRESSIONS, EXPLAIN on a mutation and reopening a disposable VACUUM INTO copy. Exercise collation replacement and reindexing. Refuse server-only syntax and unsafe extension loading before dispatch.
6. In `ddl-module`, run the FTS5 ranking control plus vocabulary counts, hidden columns, external-content rebuild and token synchronization after update and delete. Cover contentless and contentless-delete changes and an invalid option combination. For each R*Tree variant expect both boundary labels and check integrity, rollback and an active reader conflict. Re-run on module-disabled builds and supply independent per-module fixtures for both Worker hosts.

Require the suite to catch a missing generation expression, a UNIQUE index widened by Include, a deduplicating read-only view and loss of an AUTOINCREMENT high-water mark. A successful prepare or matching object count alone cannot pass.

## Review inputs

Review keys · runtime 1599 · tooling 0 · manual 177 · SHA-256 `9fcb887d91f4c699c842cf1d894352d50eb2c1580cf21c29f1ffe00b77ee18c5`

Use the [pinned review directory](../README.md#1-verify-the-starting-point) and reconcile this initial list with [surface closure](../acceptance/surface.md).

```sh
python3 "$review/eng/surface/queue_index.py" --packet SQ-DDL
```

Replay [state and error controls](../acceptance/edge-cases.md) `E-DDL-ROLLBACK`.

## Exit

```sh
dotnet run --project eng/Kx.Build -- VerifySqlite --suite ddl
```

Recreated tables preserve defaults, constraints, triggers, indexes and data. The snapshot diff is empty after an intended round trip.
