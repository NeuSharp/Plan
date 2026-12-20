# SQLite state and error controls

Run from Plan with Python 3.11+ and SQLite 3.45.0+. The [32 scenarios](edge-cases.json) check 117 ordered steps on the SQLite library linked to Python. They complement the [37 single-result controls](vectors.json). These are independent local SQL expectations. [Direct Worker trajectories](../research/edge-hosts.md) supply the two local host controls and fresh reads. Product acceptance still needs compiled C# calls, provider traces and the corresponding [host decisions](wrangler.md).

```sh
python3 eng/ci/edges.py
python3 -m unittest discover -s eng/ci/tests -p 'test_edges.py'
```

## What each comparison catches

| Case IDs, all beginning with `E-` | Expected observation |
| --- | --- |
| `OR-FAIL`, `OR-ABORT`, `OR-ROLLBACK`, `OR-IGNORE` | Begin with committed id 1. In a transaction insert 90, then attempt 2, 1, 3 in one statement. FAIL leaves 1, 2, 90. ABORT leaves 1, 90. ROLLBACK leaves only 1 and ends the transaction. IGNORE continues to 3, leaving 1, 2, 3, 90. Only IGNORE avoids extended error 1555. Roll back any open transaction and verify 1 remains. |
| `REPLACE`, `UPSERT-ABORT`, `UPSERT-ID` | A replacement changes identity and counts one direct write. A conflicting DO UPDATE aborts the statement even with outer OR IGNORE. An updated row's returned id can differ from the last inserted rowid. |
| `AFTER-INSERT`, `AFTER-UPDATE`, `SKIPPED-RETURNING`, `DELETE-CASCADE` | Compare RETURNING to a later read after the trigger runs. Distinguish direct and total changes, zero-row RETURNING metadata and cascade effects. |
| `FK-ROLLBACK`, `FK-REPAIR`, `FK-RELEASE`, `FK-FAIL` | Failed deferred COMMIT leaves a transaction available for rollback or repair. Releasing a nested savepoint may succeed while releasing the outer one fails. An immediate FK violation undoes the whole statement under OR FAIL. |
| `SAVEPOINT-SHADOW`, `CHILD-COMMIT`, `DDL-ROLLBACK`, `TRIGGER-ABORT` | Repeated savepoint names select the nearest live scope. An outer rollback undoes a released child and schema edits. A trigger can abort only the current statement. |
| `NOT-NULL-CHECK`, `STRICT-LOSS`, `STRICT-ANY` | Differentiate constraint subcodes and verify lossless INTEGER conversion versus preservation of numeric-looking TEXT in STRICT ANY. |
| `REPEAT-SLOTS`, `DUPLICATE-ALIASES`, `EMPTY-ALIASES` | Verify numbered slots, literals and comments, null, blob, empty blob, wide integer, exact ordered labels and types even when names repeat. Preserve column metadata for empty results. |
| `GROUPING-NULL`, `SEEK-NULL-LAST`, `SEEK-BEFORE`, `EMPTY-FILTER`, `TIES-BOUNDARY`, `WINDOW-PEERS`, `BAG-NULL` | Distinguish subtotal NULL from stored NULL, test both sides of a page boundary, return ties, distinguish RANGE peers from ROWS prefixes and preserve NULL multiplicity under bag subtraction. |

## Replay contract

The [checker](../../../eng/ci/edges.py) reads a closed JSON object with `schema_version` 1, `fixtures` keyed by name and `cases`. Each unique `id` has one `feature` from [Design inputs](../design-inputs.json), a fixture name and ordered `steps`. Every case starts on a new in-memory connection in SQLite autocommit mode with foreign keys explicitly enabled and verified. Fixture strings execute once in order without open transactions or result columns. Each step then specifies all six fields.

| Field | Meaning |
| --- | --- |
| `sql`, `binds` | One SQLite statement, parameters supplied by slot number. A repeated numbered slot uses a single input. |
| `columns`, `rows` | Exact column names by ordinal and a sequence of rows, both empty for a command with no result. JSON null, integer, finite real, string and `{"blob":"00ff"}` denote the five storage classes. Blob bytes use lowercase hexadecimal. Booleans are invalid. Compare floating-point values exactly, including signed zero. |
| `error` | JSON null requires success. A number requires the exact extended SQLite constraint code with primary code 19. Syntax, authorization, resource and setup failures always fail the check. |
| `inTransaction` | Boolean sampled after the cursor closes, including after a failed statement. Finish every case outside a transaction. |

The CLI limits the file to 128 KiB. Each scenario allows 8 setup statements, 16 checked steps, 32 bind slots, 32 columns, 64 rows per result and about 100,000 virtual machine instructions. SQLite also bounds statement length, value size, page count, expression depth and trigger depth. The authorizer denies ATTACH, DETACH and PRAGMA in both fixture and case SQL. Run the [damage tests](../../../eng/ci/tests/test_edges.py) when changing this protocol.

## Transfer to product tests

Use the case ID and one-based step number as stable witnesses in the [oracle](oracle.md). Build the equivalent Kx chain from the same logical inputs. Map numbered SQLite slots to the correct physical occurrences and compare the actual ordered trace. Complete each result before checking subsequent counts or state. When an error occurs, preserve the failed operation, then inspect the same connection before any automatic cleanup. Record any rollback by the enclosing Kx callback as a separate observation. The local statement's surviving rows and the final callback outcome can differ.

Use each host's legal transaction mechanism. Keep raw control denials separate from positive batch or callback cases. On D1 and Durable Objects verify visible state again in a separate request. Compare native error details only where exposed. A forbidden operation needs an explicit decision and dispatch count. No replay may substitute an expected result for an unavailable host observation.
