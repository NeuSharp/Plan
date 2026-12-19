# SQ-EXPR · Build typed expressions, functions, aggregates and windows

Design commit `d25ed734fc328f1e8df027eba347c15dc57ca8f6`

Start dependencies `SQ-API`

Additional acceptance dependencies `SQ-LOCAL, SQ-ORACLE`

## Inputs

- [EXPR revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/sql/expressions.md)
- [API revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/api/csharp.md)
- [ARCH revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/contracts/architecture.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [oracle](../acceptance/oracle.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite/Expressions/`
- `src/Kx.Sqlite/Functions/`
- `src/Kx.Sqlite/Windows/`
- `tests/Kx.Sqlite.Tests/Expr/`
- `eng/sqlite/suites/expr/`
- `tests/sqlite/surface/bindings/SQ-EXPR.json`
- `tests/sqlite/corpus/SQ-EXPR/`

## Implementation sequence

1. Expand each expression and function member into typed input roles and native, rewritten or capability-specific lowerings. Implement predicates, quantified comparisons, row logic, NULL rules, operators and mixed-arity overloads. Include custom converters, dates, binary, JSON/JSONB and table functions.
2. Implement aggregate, filter, ordered argument, distinct, window definition, frame and exclusion nodes. Account for SQLite function aliases and build options on each profile. Reject a rewrite that duplicates volatile expressions or changes collation.
3. Generate null truth tables, function argument boundaries, empty and tied partitions, literal escaping, JSON null versus missing, negative numeric inputs and decimal precision cases. Execute against direct controls and publish the per-function profile table.

## Required behavior

| Feature | Decisive check |
| --- | --- |
| `boolean` | Cross true, false, NULL in all binary cases, check XOR via equivalent expansion |
| `optional` | Omit empty dynamic predicate, distinguish true and false predicates in negated groups |
| `comparison` | Check NULL versus NULL and bytewise versus NOCASE comparison, maintain operator precedence |
| `range` | Empty set, all NULL and mixed NULL and false require distinct results |
| `lists` | Test empty list, list containing NULL and duplicate values, hit bind limit after expansion |
| `patterns` | Search literal percent, underscore and escape, preserve Unicode and SQLite ASCII-only folding |
| `regexp` | Require a qualified local function, reject unavailable pattern engines without LIKE substitution |
| `arithmetic` | Check 5/2, divide by zero, overflow promotion, signed shift and NULL propagation |
| `case` | Skipped CASE arm must not evaluate, compare mixed-type result storage classes |
| `cast` | Distinguish SQL CAST from a read conversion, reject a lossy codec before a write |
| `scalar` | Run full function roster including embedded zero blobs and version-gated newer core functions |
| `math` | Compare pow to power spelling on each host, domain NULL and absolute tolerance |
| `date` | Use fixed UTC instants, leap day and month boundary, preserve precision policy |
| `rows` | A partially NULL row is neither all-null nor all-not-null, check lexicographic ordering |
| `json` | Distinguish missing, JSON null and SQL NULL, path escaping, array order and JSONB blob |
| `jsontable` | Expand a correlated array with an empty parent and null element, keep parent via left join |
| `aggregate` | Separate empty input, all-null and duplicates, compare count star with count field |
| `synthetic` | Require formula tests against independent controls, singleton, duplicates and all-null partitions |
| `percentile` | Test available module or proved ranked rewrite on even and odd groups, reject unsupported combinations |
| `window` | Compare ROWS, RANGE, GROUPS and EXCLUDE on tied keys, test frame-dependent last value |

Replay [independent controls](../acceptance/vectors.json) `V-BOOLEAN, V-COMPARISON, V-LISTS, V-PATTERNS, V-ARITHMETIC, V-CAST, V-CASE, V-ROWS, V-JSON, V-JSONTABLE, V-AGGREGATE, V-WINDOW`.

## Exit

```sh
python3 eng/sqlite/verify.py --suite expr
```

All assigned eligible overloads compile and return the declared type. Each optional function has a proven implementation or a capability-specific negative case.
