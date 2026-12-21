# SQ-DML · Implement mutations, conflict behavior and returned records

Design commit `2fcb1e64213602c7bb4c759c9892acbbdc5a6be0`

Start dependencies `SQ-API`

Additional acceptance dependencies `SQ-EXPR, SQ-SELECT, SQ-LOCAL, SQ-ORACLE`

## Inputs

- [DML revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/sql/mutations.md)
- [QUERY revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/sql/queries.md)
- [MAP revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/api/mapping.md)
- [TX revision 4](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/runtime/transactions.md)
- [NUKE revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/nuke.md)
- [VERIFY revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/local-verification.md)
- [QUAL revision 1](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/qualifications.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [oracle](../acceptance/oracle.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite/Mutations/`
- `tests/Kx.Sqlite.Tests/Dml/`
- `tests/sqlite/surface/bindings/SQ-DML.json`
- `tests/sqlite/corpus/SQ-DML/`
- `eng/Kx.Build/Sqlite/Suites/dml/`
- `eng/Kx.Build.Tests/Sqlite/dml/`

## Local controls

From Plan print the frozen work for this packet. Apply the [local protocol](../acceptance/local.md) and stage `tests/sqlite/corpus/SQ-DML/local-controls.json` in Kx. This read-only command verifies inputs. The Exit command separately tests the implementation.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-DML
```

Retain the empty INSERT SELECT result and repeated-key limited-delete controls. Verify direct values and subsequent trigger effects against distinct victim IDs.

[compositions jvm](../research/compositions-jvm.md) · [edge hosts](../research/edge-hosts.md)

## Implementation sequence

1. Build insert values, records, set, default and select sources. Add SQLite conflict algorithms, filtered targets and update predicates, excluded values and on-duplicate aliases. Preserve column omission and argument order.
2. Implement row assignment, UPDATE FROM, delete using, key-restricted modifications, eligible merge forms and truncate semantics. Choose a proved stable key on WITHOUT ROWID. Read native RETURNING rows and never identify an updated row through the last inserted key.
3. Test a trigger changing another table, ignored conflicts, an upsert of an older ID, a partial index, a shadowed rowid and a failing second input. Assert results before trigger follow-up, count and persisted state independently.

Use hand-written fixtures implementing the SQ-API record contracts with explicit original, current and touched values. Check returned cells by ordinal and use SQ-LOCAL transaction primitives for the failure cases. Hand the same inputs to SQ-MAPPING for record lifecycle, SQ-TX for fixed batches and SQ-WORKER for per-binding read-back.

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
| `delta` | Check preimage, RETURNING and post-trigger state independently and reject a non-equivalent nested capture |
| `joinwrite` | Join two sources to one target and prove target cardinality, trigger count and which source values are deterministic |

Replay [independent controls](../acceptance/vectors.json) `V-INSERTSELECT, V-UPSERT, V-RETURNING, V-UPDATE, V-DELETE, V-LIMITED`.

## Regression cases to add to the dml suite

Build the following case groups in the owned corpus. Use the DML chapter's a/b and u fixtures, resetting before each independent operation. Retain the Java caller, annotation, rendered SQL and binds, or the construction/render error. Independently capture the direct SQLite result, affected count, trigger log, remaining rows and transaction state. Exercise the equivalent C# caller against that control. Capture parameterized and inlined behavior separately. Do not adopt a divergent Java result as the expected SQLite outcome.

1. In `dml-source`, compile attached, detached, WITH and mutable entry points on their legal receivers. Compare degree 1 through 22 and a dynamic 23-column source. Cover rows, positional records, dirty records, maps, record collections, repeated NewRecord, explicit null and default expressions. On u the second omitted note must yield 'memo'. SetNull must yield NULL. Test known versus unavailable default metadata, generated targets, arity errors and stale data after reusing a query. Execute a compound ordered and limited INSERT SELECT followed by UPSERT.
2. In `dml-conflict`, assert all four excluded assignment lists from DML on u. Include the uk name, Constraint and UniqueKey forms plus an unresolved key. Check assignment effects via UPDATE OF mail. Replay the partial-index control with binds `[4,'aa',1]` and `[4,'bb',1]`, expecting zero changes and one change respectively. Run both ordered conflict actions, a repeated proposed key and the failing DO UPDATE under OR IGNORE. Verify the first candidate also rolled back in the last case.
3. In `dml-algorithm`, run the five local conflict algorithms in DML on fresh transactions and compare the prior insert, affected ids, direct counts and open transaction status before cleanup. Toggle recursive_triggers, verify a replacement delete and cascade, and fail a deferred commit. Supply the same cases for Worker qualification with legal host scopes. Record fresh-request state for FAIL and ROLLBACK independently on each binding. Do not infer a partial write or rollback from exception text.
4. In `dml-target`, update one row with `SET (p,x)=(SELECT 7,9 WHERE tick(1))` using a local non-deterministic counted function that returns its argument. Require one call, a tuple swap preserving duplicates and a zero-row source assigning NULLs in separate cases. Compile-fail a second Set after a row Set. Compare repeated scalar setters, row maps, context execute helpers, fluent and mutable conditions, join and FROM assignments, DELETE USING and aliases. On b's three matches for id 1, LIMIT 2 must still select ids 1 and 2. Test empty USING, outer joins, key changes, shadowed rowid names, tuple membership, nullable keys and ORDER BY without LIMIT.
5. In `dml-merge`, exercise both truncate aliases with one and multiple targets. A single AUTOINCREMENT row 7 must fire a delete trigger and the next default id must be 8. Do not ignore an unsupported modifier. Record standard and deprecated MERGE routes separately from record and batch merge. Prove the restricted key rewrite returns ids 1 and 4. Reject duplicate sources, incompatible BEFORE INSERT effects and BY SOURCE deletion for this rewrite before any dispatch.
6. In `dml-results`, compare default OSS and native RETURNING settings. Test zero, one and many rows, qualified stars, identity and duplicate labels, alias scope, inaccessible FROM fields, generated values, repeated keys and the difference between first and single result. Capture the view control returning 'x' with zero direct changes and stored 'X'. Record FTS5 rowid separately from actual stored identity. Exercise all nine delta-table factories as projections and nested consumers. Require the OLD, NEW and FINAL distinctions from DML or a tested unsupported decision before writing.

Run the suite with a provider spy for every refused case. Require zero mutation dispatches and unchanged content. Include deliberate faulty renderers that inline the update predicate's value into the wrong WHERE, apply LIMIT to duplicate joined rows or replace a returned id by the previous insert id. Each must fail its case.

## Review inputs

Review keys · runtime 1386 · tooling 0 · manual 35 · SHA-256 `553845801d11f72ade34f6d21eeb1a632006e2ae19c51f5cd65ba6d798b7725a`

Use the [pinned review directory](../README.md#1-verify-the-starting-point) and reconcile this initial list with [surface closure](../acceptance/surface.md).

```sh
python3 "$review/eng/surface/queue_index.py" --packet SQ-DML
```

Replay [state and error controls](../acceptance/edge-cases.md) `E-OR-FAIL, E-OR-ABORT, E-OR-ROLLBACK, E-OR-IGNORE, E-REPLACE, E-UPSERT-ABORT, E-AFTER-INSERT, E-AFTER-UPDATE, E-UPSERT-ID, E-FK-FAIL, E-NOT-NULL-CHECK, E-SKIPPED-RETURNING, E-DELETE-CASCADE`.

## Exit

```sh
dotnet run --project eng/Kx.Build -- VerifySqlite --suite dml
```

All affected rows and side effects match direct SQL. The default Java stale-ID counterexample returns the SQLite row in Kx.
