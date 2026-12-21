# SQ-SELECT · Compose nested SELECT, CTE, grouping, set and pagination queries

Design commit `2fcb1e64213602c7bb4c759c9892acbbdc5a6be0`

Start dependencies `SQ-API`

Additional acceptance dependencies `SQ-EXPR, SQ-LOCAL, SQ-ORACLE`

## Inputs

- [QUERY revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/sql/queries.md)
- [EXPR revision 2](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/sql/expressions.md)
- [ARCH revision 6](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/architecture.md)
- [API revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/api/csharp.md)
- [NUKE revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/nuke.md)
- [VERIFY revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/local-verification.md)
- [QUAL revision 1](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/qualifications.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [oracle](../acceptance/oracle.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite/Select/`
- `src/Kx.Sqlite/Relations/`
- `tests/Kx.Sqlite.Tests/Select/`
- `tests/sqlite/surface/bindings/SQ-SELECT.json`
- `tests/sqlite/corpus/SQ-SELECT/`
- `eng/Kx.Build/Sqlite/Suites/select/`
- `eng/Kx.Build.Tests/Sqlite/select/`

## Local controls

From Plan print the frozen work for this packet. Apply the [local protocol](../acceptance/local.md) and stage `tests/sqlite/corpus/SQ-SELECT/local-controls.json` in Kx. This read-only command verifies inputs. The Exit command separately tests the implementation.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-SELECT
```

Keep DISTINCT ON winners inside the derived relation, seek outside it and apply the final limit last. Retain the missing-anchor failure and all 32 alternative cases.

[compositions jvm](../research/compositions-jvm.md) · [compositions](../research/compositions.md) · [call controls](../research/call-controls.md)

## Implementation sequence

1. Implement projection flattening, table scopes, join trees, implicit paths, correlated subqueries, VALUES, CTE anchors and recursive references. Complete the step grammar and explicit mutable construction. Guard against illegal sibling captures and arity mismatch.
2. Lower inner blocks first. In each block resolve grouping and HAVING, windows, QUALIFY, DISTINCT or DISTINCT ON, compound operations, seek and final pagination. Apply arm-local limits inside their operands. Build nested collections from the completed child projection. Preserve collations, multiplicity, private fields and volatile expression counts.
3. Reproduce every QUERY fixture. Run nullable seek grids and property-based page walks in both directions. Exercise full join plus anti join, empty child list plus NULL child, recursive traversal plus ordered JSON, CTE with grouped rank and per-arm set limits.

Replay the SQ-EXPR cases through the real query builder. Supply table, key and path metadata by hand and compare positional cells and nested payloads with local controls. Pass those same shapes to SQ-MAPPING for typed reads and SQ-GEN for generated path resolution.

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
| `readonly` | Keep duplicate 2 and one NULL in the five-row control and reject using the marked relation as a write target |
| `into` | Create a table from a bound source, inspect alias and rows, deny as a read on a read-only executor |
| `recursive` | Check termination with a cycle, depth bound and sibling ties, distinguish UNION from UNION ALL |

Replay [independent controls](../acceptance/vectors.json) `V-JOIN, V-SEMI, V-SUBQUERY, V-CTE, V-COMPOUND, V-BAG, V-POSTWINDOW, V-ORDERING, V-SEEK, V-TIES, V-NESTED`.

## Additional corpus cases

Implement these checks inside the select suite on the QUERY fixture. Record the declared member, source and final column ordinals, bind occurrences, host profile and independently expected outcome. Keep each adverse Java observation alongside its C# control.

1. **Construction and effects.** Compare attached, detached, WITH-prefixed and mutable forms where declared. Exercise single-use enumerables, empty lists, optional parts and a builder mutated after composition. The mixed AND/OR builder in QUERY must yield id 3 and binds `[1,1,2,2,1]`. Removing an optional join removes its predicate and binds. Reject surviving references to that occurrence. Require all five x values with `WithReadOnly`, including both 2s. For `Into` and `SetInto` verify a single schema command, z values 1 and 2 in snap, no inherited PK and zero dispatch with a read-only executor.
2. **Shape and paths.** Compare a partially renamed derived table, an alias around a whole join, repeated labels, nested nullable fields and a star exclusion with and without metadata. Test qualified rowid access under shadowing and reject an inaccessible locator. Join an INTEGER child 1 to TEXT keys '1' and '01'. Ordinary equality matches both, FK navigation matches only '1'. Exercise mandatory, nullable and inverse paths, explicit overrides and a shared prefix. Reject default implicit fanout. Compare correlated counts `[3,1,0]`, EXISTS and ordered Multiset. Verify the filtered FULL JOIN and merged USING key outputs from QUERY.
3. **Subqueries and sets.** Compare scalar and multi-column null tests for no rows, mixed nulls and multiple rows with one all-non-null match. Round-trip typed empty tables, records and `[2,NULL,2]` with ordinals. Run the recursive queue with both priorities, offset and duplicate policies. Test acyclic forward references and both materialization hints. Reject mutual recursion, a nested self-reference, inconsistent recursive operators and a recursive aggregate. Right-nested EXCEPT of three one-row constants yields one row, left-nested yields zero. Test explicit DISTINCT synonyms, a trailing VALUES arm and a collation-sensitive bag rewrite.
4. **Grouping and windows.** Require seven grouped rows for duplicate (p) sets plus the empty set and four with `GroupByDistinct`. Compare all four frame exclusions, a legal empty frame and a framed base copied illegally. Test an aggregate feeding a window and reject a window in HAVING. With rank over descending x per p, QUALIFY rank > 1 then DISTINCT ON p retains only (1,1). Number all rows by descending x, keep the first four, then apply DISTINCT x, descending order, offset 2 and limit 1. Require 1.
5. **Ordering and pagination.** Check ordinal remapping and the custom rank bind trace. With n and id ascending, skip n via `NoField` in the cursor and seek past id 1. Expect ids `[3,2]` with one bind. Repeat with all positions skipped and a typed null in place of the first marker. For tied values 'A','a','b' under NOCASE, limit 1 WITH TIES retains both spellings of a. A private sequence may order peers without changing their rank.
6. **Failure boundaries.** For incomplete dynamic joins, wrong cursor degree, seek plus offset, invalid frame endpoints, unsupported sampling or lock syntax and expansion over budget, require validation failure before I/O. For a data-dependent non-integral SQLite LIMIT capture the actual engine error. Require a separate successful control adjacent to each negative case.

## Review inputs

Review keys · runtime 2272 · tooling 0 · manual 119 · SHA-256 `9b9c36f4a275ce749dc9fb280e46d508e06ee418893cd3641b663f0c622173b7`

Use the [pinned review directory](../README.md#1-verify-the-starting-point) and reconcile this initial list with [surface closure](../acceptance/surface.md).

```sh
python3 "$review/eng/surface/queue_index.py" --packet SQ-SELECT
```

Replay [state and error controls](../acceptance/edge-cases.md) `E-GROUPING-NULL, E-SEEK-NULL-LAST, E-SEEK-BEFORE, E-TIES-BOUNDARY, E-BAG-NULL`.

## Exit

```sh
dotnet run --project eng/Kx.Build -- VerifySqlite --suite select
```

Matches independently ordered rows and counted bags. Unsupported locking and unprovable correlated rewrites fail before I/O without silently changing semantics.
