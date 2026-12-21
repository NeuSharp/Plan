# SQ-EXPR · Build typed expressions, functions, aggregates and windows

Design commit `2fcb1e64213602c7bb4c759c9892acbbdc5a6be0`

Start dependencies `SQ-API`

Additional acceptance dependencies `SQ-LOCAL, SQ-ORACLE`

## Inputs

- [EXPR revision 2](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/sql/expressions.md)
- [API revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/api/csharp.md)
- [ARCH revision 6](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/architecture.md)
- [NUKE revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/nuke.md)
- [VERIFY revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/local-verification.md)
- [QUAL revision 1](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/qualifications.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [oracle](../acceptance/oracle.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite/Expressions/`
- `src/Kx.Sqlite/Functions/`
- `src/Kx.Sqlite/Windows/`
- `tests/Kx.Sqlite.Tests/Expr/`
- `tests/sqlite/surface/bindings/SQ-EXPR.json`
- `tests/sqlite/corpus/SQ-EXPR/`
- `eng/Kx.Build/Sqlite/Suites/expr/`
- `eng/Kx.Build.Tests/Sqlite/expr/`

## Local controls

From Plan print the frozen work for this packet. Apply the [local protocol](../acceptance/local.md) and stage `tests/sqlite/corpus/SQ-EXPR/local-controls.json` in Kx. This read-only command verifies inputs. The Exit command separately tests the implementation.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-EXPR
```

Apply each QUAL row under actual and masked profiles. Exercise pow, ranked percentiles, date clamping, JSONB fallback, typed list boundaries and one-evaluation controls.

[local costs](../research/local-costs.md) · [compositions](../research/compositions.md)

## Implementation sequence

1. Expand each expression and function member into typed input roles and native, rewritten or capability-specific lowerings. Implement predicates, quantified comparisons, row logic, NULL rules, operators and mixed-arity overloads. Include custom converters, dates, binary, JSON/JSONB and table functions.
2. Implement aggregate, filter, ordered argument, distinct, window definition, frame and exclusion nodes. Account for SQLite function aliases and build options on each profile. Reject a rewrite that duplicates volatile expressions or changes collation.
3. Generate null truth tables, function argument boundaries, empty and tied partitions, literal escaping, JSON null versus missing, negative numeric inputs and decimal precision cases. Execute against direct controls and publish the per-function profile table.

Before SQ-SELECT lands, embed the actual rendered expression and its ordered binds in a minimal test query, using fixed relation inputs for subqueries. Run the floor and local checks here. Give SQ-SELECT the cases for full query composition and SQ-WORKER the bound probes for both hosted profiles. Keep each hosted result open until its own run.

## Required behavior

| Feature | Decisive check |
| --- | --- |
| `boolean` | Cross true, false, NULL in all binary cases, compare negative operands without losing NULL |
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
| `xor` | Compare all nine truth pairs including NULL and signed widths at minus one and the minimum long |
| `jsonedge` | Round-trip a dotted key and distinguish JSON null, missing member, SQL NULL and a text-looking blob |
| `volatile` | Count calls under repeated operands and reject an unproved rewrite of a non-repeatable argument |

Replay [independent controls](../acceptance/vectors.json) `V-BOOLEAN, V-COMPARISON, V-LISTS, V-PATTERNS, V-ARITHMETIC, V-CAST, V-CASE, V-ROWS, V-JSON, V-JSONTABLE, V-AGGREGATE, V-WINDOW`.

## Registry and qualification work

Build the roster from the assigned manual examples and runtime declarations. Include exposed ancestors, obsolete Field methods, the two rowid accessors, typed CASE and JSON continuations, aggregate filter and order steps, window specifications and all static overloads. Check unsupported manual examples against the pinned classes and SQLite controls. For a topic without a translation example, identify its applicable members and a consumer or an explicit exclusion. For data types in section 3.14 test both column declaration and expression conversion where applicable.

For each function and arity record the operand and output descriptors, required SQLite primitives, input domain, null behavior, determinism, lowering, host evidence and case IDs. Capture the build and host permissions with each result. Qualify a bound call on the floor, the selected local library, D1 and Durable Objects. Probe aliases independently, including pow/power, ceil/ceiling, log/ln/log10, and unary versus scaled truncation. Check actual values and storage classes. A shell extension or a successful function lookup cannot qualify a provider. When a primitive is absent, exercise the rewrite on that profile or verify the permitted capability refusal before I/O.

## Regression cases to add to this packet's corpus

Preserve the observed JVM SQL, bind occurrences and any error stage separately from the expected Kx result. Reuse the fixture and SQL controls in EXPR. Give the following cases stable IDs and register them alongside the shared vectors.

1. Compare `Condition(record)` for (1,NULL) with an explicit NULL entry in a field map. Assert three matches and zero matches respectively on b. Test empty reductions, negated NoCondition, numeric 2, 'Yes', 'ON' and NULL. Cross NOT LIKE ANY and ALL over lists and ordered subqueries. A counting local function must see exactly one evaluation of an operand whose rewrite promises single evaluation.
2. Assert 64 and 1 for the bit count and sign bit of signed 64-bit -1. Compare Acoth(2), Cbrt(-8), Trunc(-12.39,1) and bucket endpoints against independently computed values. Check a zero-width pad, empty Right and Space, UTF-8 lengths, binary position and the exact bytes after concatenation. Exercise malformed TryCast, precision and scale in Digits, calendar units, a 200 ms midnight crossing and current offset storage. Assert Rand range and Uuid version, variant and evaluation scope.
3. On b verify legacy SumOver and VarPopOver on every row, Product and ProductDistinct around 32 and 16, all-zero product, signed bit aggregates and filtered groups without values. Carry the complete distinct key through a nullable outer join. Test ordered custom separators, duplicate inputs, conflicting aggregate and window ordering, sample statistics and pairwise missing values using the centered SQL control. Compare both discrete percentile rules at p=0.3. Keep hypothetical ranks separate from analytic ranks.
4. Check both JSON families with a dotted key beside a nested object, a negative index, JSON null, a missing path, wildcard syntax and independent ON EMPTY, ON ERROR and RETURNING steps. Test a text BLOB, a validated binary document and an invalid BLOB separately. Keep `[null,true,[1,2,3]]` through ABSENT ON NULL and preserve the child limit before omission. Inspect null labels, repeated keys, edits and aggregate order. For JsonTable compare ordinality, type and value of all four control rows, including the empty parent. For multiset compare nested typed rows and dispatch count.

Make each positive case assert the logical result in addition to SQL shape. Fail a profile that silently drops an option, changes a type, loses duplicates or substitutes a negative case for an available lowering.

## Review inputs

Review keys · runtime 5498 · tooling 0 · manual 528 · SHA-256 `fa7ad033621c1a9c1141e7eb7ee55f22ba042a802f413f0edd044d0fd8a1614f`

Use the [pinned review directory](../README.md#1-verify-the-starting-point) and reconcile this initial list with [surface closure](../acceptance/surface.md).

```sh
python3 "$review/eng/surface/queue_index.py" --packet SQ-EXPR
```

Replay [state and error controls](../acceptance/edge-cases.md) `E-EMPTY-FILTER, E-WINDOW-PEERS`.

## Exit

```sh
dotnet run --project eng/Kx.Build -- VerifySqlite --suite expr
```

All assigned eligible overloads compile and return the declared type. Each optional function has a proven implementation or a capability-specific negative case.
