# SQ-SELECT · Compose nested SELECT, CTE, grouping, set and pagination queries

Design commit `d25ed734fc328f1e8df027eba347c15dc57ca8f6`

Start dependencies `SQ-API`

Additional acceptance dependencies `SQ-EXPR, SQ-LOCAL, SQ-ORACLE`

## Inputs

- [QUERY revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/sql/queries.md)
- [EXPR revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/sql/expressions.md)
- [ARCH revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/contracts/architecture.md)
- [API revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/api/csharp.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [oracle](../acceptance/oracle.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite/Select/`
- `src/Kx.Sqlite/Relations/`
- `tests/Kx.Sqlite.Tests/Select/`
- `eng/sqlite/suites/select/`
- `tests/sqlite/surface/bindings/SQ-SELECT.json`
- `tests/sqlite/corpus/SQ-SELECT/`

## Implementation sequence

1. Implement projection flattening, table scopes, join trees, implicit paths, correlated subqueries, VALUES, CTE anchors and recursive references. Complete the step grammar and explicit mutable construction. Guard against illegal sibling captures and arity mismatch.
2. Implement distinct-per-group, grouped queries, named windows, QUALIFY, set operation nesting and bag rewrites, seek, offset, ties and nested collections in the stated order. Preserve collations, multiplicity, private fields and volatile expression counts.
3. Reproduce every QUERY fixture. Run nullable seek grids and property-based page walks in both directions. Exercise full join plus anti join, empty child list plus NULL child, recursive traversal plus ordered JSON, CTE with grouped rank and per-arm set limits.

## Required behavior

| Feature | Decisive check |
| --- | --- |
| `select` | Verify empty projection resolution and ordinal order for repeated field names |
| `shape` | Hide private rewrite columns, preserve nullable nested records and duplicate labels |
| `join` | Preserve both orphan sides and suppress duplicate USING keys only in unqualified star |
| `path` | Composite key and ambiguous foreign keys, preserve empty parent after filtering child |
| `semi` | Prevent fanout and NULL poisoning, include division by the empty set |
| `subquery` | Compare zero rows, ordered first of many and invalid sibling capture |
| `values` | Alias all columns, test negative step, stop at boundary, reject a zero step |
| `cte` | Build a bounded tree walk with duplicate paths, check recursive arm restrictions and CTE shadowing |
| `compound` | Wrap per-operand limits and mixed operation precedence, retain duplicate NULL in UNION ALL |
| `bag` | Subtract and intersect multiplicities including NULL via ranked occurrences |
| `grouping` | Separate real NULL keys from subtotal NULL, check duplicate grouping sets and term budget |
| `postwindow` | Filter ranks before final limit and compare independent SQL even where OSS refuses transformation |
| `ordering` | Offset alone must retain every remaining row, nulls sort as requested |
| `seek` | Walk tied, nullable keys with a unique tie breaker both directions without gaps |
| `ties` | Rank on user keys only, retain boundary peers and empty input, compare independent reference |
| `nested` | Round-trip ordered child duplicates, empty array, nullable record and typed BLOB |
| `apply` | Accept proved correlated scalar or table-function equivalents, reject unlowerable fanout |
| `locking` | An unavailable SQLite row lock must fail before execution, never quietly drop the clause |

Replay [independent controls](../acceptance/vectors.json) `V-JOIN, V-SEMI, V-SUBQUERY, V-CTE, V-COMPOUND, V-BAG, V-POSTWINDOW, V-ORDERING, V-SEEK, V-TIES, V-NESTED`.

## Exit

```sh
python3 eng/sqlite/verify.py --suite select
```

Matches independently ordered rows and counted bags. Unsupported locking and unprovable correlated rewrites fail before I/O without silently changing semantics.
