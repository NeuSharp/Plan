# Frozen SQLite composition controls

Run `python3 eng/ci/compositions.py` at the Plan root. This independent
[Python check](../../../eng/ci/compositions.py) reads [256 answers](compositions.json),
rebuilds the entire input set before the first database call and executes
control, fault and clean control on **three fresh databases per descriptor**.
Every required answer must match the closed-form row model as well as SQLite.
The checker has no golden update mode. Case files contribute data only. The
checker executes its own fixed SQL with generated parameters.

## Reproduce the descriptors

The initial [coverage budget](../acceptance/oracle.md#deterministic-composition-and-mutation-gates)
uses zero-based template numbers in the order below. Visit depths 1, 2,
4 and 8 in order, then samples 0 through 7 at each depth. For each seed
`(template * 4 + depthIndex) * 8 + sample` use the first eight bytes of the
SHA-256 of UTF-8 `kx-sqlite/v1/<seed>/<draw>` as an **unsigned** big-endian
number. Use invariant decimal without padding. Draw 0 selects `base`, draw 1
`take`, draw 2 `gap` and draw 3 `step`. Each index is that draw modulo the
number of choices for the named field in the JSON file. Use this explicit
order even if the reader reorders JSON object keys. IDs are
`compose.<templateName>.<depth>.<sample>`. Preserve every draw even when
a particular template consumes only some of them.

Let H = base + gap and L = base − gap. The parent `p(id,n)` has rows
`(1,base), (2,H), (3,L), (4,NULL), (90+sample,seed)`. The last row is a
unique unmatched parent and a sentinel against cross-case contamination.
The child `b(id,p,x)` has rows `(1,1,H), (2,1,H), (3,1,L), (4,2,H),
(5,2,NULL), (6,3,L), (7,4,NULL)`. All fields are SQLite INTEGER. Both
tables have an INTEGER PRIMARY KEY on id. Wrap the indicated source in
exactly `depth` derived tables, each `SELECT * FROM <source> AS d<i>`
starting at 0, then alias the outside as t. Preserve this shape before
lowering. Keep the recursive self-reference and write target outside those
wrappers. Use `program(case)` in the checker for exact SQL, alias scope,
physical parameters, setup order and post-state query.

| # and source | Required observable | Change exactly one rule in `program(case, True)` |
| --- | --- | --- |
| 0 correlated · p | Left join children and count values ≥ base by correlated parent. Preserve the unmatched sentinel with NULL child and count zero. | Use an inner join. The sentinel disappears. |
| 1 cycle · p | Start at parent 1. Walk 1→2, 1→3, 2→4, 3→4 and 4→1, guarding visits on the current path. Project id + base and level. Both paths to 4 survive at level 2. | Apply DISTINCT to the final projection, losing one path. |
| 2 sets · b | Union all ascending and descending slices by child id. Limit each arm independently to take, then order by x. Expect two H, take−1 L and take−1 NULL. | Use UNION. Repeated H collapses. |
| 3 qualify · b | Count children per parent. Compute total 7 and rank groups by count descending and parent ascending. Keep row numbers ≤ take. Hide the rank. | Use a strict upper bound and lose the last group. |
| 4 seek · b | DISTINCT ON parent keeps the greatest x with NULL last, breaking ties by smallest id. Order winners by x descending NULL last, parent and id ascending. Seek **after** (H,1,1), then limit. Expect parents 2,3 and optionally 4. | Admit the anchor via inclusive parent comparison. |
| 5 multiset · p | Read the list of singleton x rows by child id for each parent. Preserve both H rows for parent 1, a singleton SQL NULL for parent 4 and an empty list for the sentinel. | Deduplicate child x values before aggregation. |
| 6 upsert · p | INSERT SELECT targets id 2, incrementing n by step on conflict. AFTER UPDATE adds 100 once. RETURNING gives H + step, stored value H + step + 100. | Add 100 to the projection. Stored state remains correct while the returned value is wrong. |
| 7 delete · b | Delete the first take distinct joined **targets** by parent id. Compare RETURNING as a bag. Parent 1 has three matches. | Drop DISTINCT before limiting. Only id 1 is deleted. Both bag and state must differ. |

Check column labels, row sequence, value classes and a separate
`SELECT id,n FROM p ORDER BY id`. Sort only the RETURNING bags for the
comparison. A fault must **execute** with unchanged labels and change rows.
Only the delete fault may change the final parent state. SQL failures,
an incorrect fixture or a non-running fault fail the check. Compare nested
cells by typed sequence in Kx. The JSON text in template 5 is the SQLite
control's exact representation. Template 4 can omit a final id comparison
in the control SQL because a single known winner with parent 1 and score H
has id 1. The general DSL must still compare the complete cursor.

## Local observations on 2026-12-20

| Executor | Observed result |
| --- | --- |
| Python 3.15.3 SQLite 3.55.0, macOS arm64 | 256 exact controls, 256 fault detections and 256 clean replays |
| [Minimum amalgamation](../product-ci.md#minimum-sqlite-control) SQLite 3.45.0, macOS arm64 C API | Same outcomes. Source ID starts `1066602b2b1976fe`. |
| SQLite 3.53.4 from NuGet SQLite 3.53.4, osx-arm64 native asset, C API | Same outcomes. Source ID starts `bf7c7f30031888f4`. |
| Wrangler local D1, direct JS | 256 controls and 256 faults, repeated on a second empty store |
| Wrangler local SQLite Durable Object, direct JS | 256 controls and 256 faults, repeated on a second empty store |
| [jOOQ OSS 3.21.10 on SQLite 3.55.0](compositions-jvm.md) | 128 default chains matched, 32 failed to render, 96 gave different results. All 128 alternate controls matched. Repeated the 384 observations twice. |

For each C API control open `:memory:`, prepare each statement in order
with `sqlite3_prepare_v2`, bind logical integers via `sqlite3_bind_int64`,
read column names and all cells by ordinal, step to DONE, finalize and
read back the parent table. Require INTEGER, NULL or TEXT as specified.
Close the database before the next case. A native library comparison does
not establish C# provider, Linux or AOT coverage.

For the two local Worker paths follow [the direct binding setup](binding-controls.md)
with Wrangler 4.176.0, Miniflare 5.20261216.0, workerd 1.20261216.1 and
compatibility date 2026-12-01. Keep the generated statements in the
throwaway Worker, addressed by index only. For each seed in order send
one local HTTP request per variant, clean first. Use D1 `batch` to drop
b, drop p (both IF EXISTS) and apply the setup statements. Then use
`prepare`, bind when nonempty, `raw({columnNames:true})` and a separate
`raw()` for the post-state. For DO use a fresh object named by case ID
plus `.fault` on fault variants, drain each setup via `sql.exec` and read
`columnNames` and `raw()` on the two queries. Repeat both lanes on fresh
persistence. The 2,048 case requests matched by label, value and state.
JavaScript Number does not establish INTEGER versus REAL. These are
independent controls. No Kx consumer, SharpFlare execution or remote
resource was used for these two paths.

## Fixed cross-checks and handoff

Use compact UTF-8 JSON with recursively sorted keys, no spaces or trailing
newline, in ascending seed order. This corpus uses ASCII strings, small
integers and null. The SHA-256 digests are reproducibility checks for the
reference inputs and values only.

| JSON list, one element per seed | Observed digest |
| --- | --- |
| Descriptor without `expected` | `2fb71b143f4fa8e3e50d690dbca9b1fdcf5f4c6c80014a2b3333ce354ca46464` |
| `[program(case),program(case,True)]` | `6763791b0aa6290aef80ad0e4f4091647f963f0a6d21ba8f6a0b06abe9ffb7b5` |
| `[id,control,fault]` with `columns`, `rows` and `after` on each observation | `0c89dc0aefffc65a03e4fd1383e876c67242b6a08012816a1bb838fdfe51a63b` on all three local SQLite versions and both direct binding lanes |

1. SQ-ORACLE freezes the SQL/model and JVM variants in its reference
   bundle. Reproduce every intentional difference, including the missing
   seek binds. No generated query is its own expected answer.
2. SQ-DIFF implements the typed C# builder and descriptor generator under
   its assigned scope, verifies the seed set and publishes descriptors to
   SQ-WORKER before running comparisons. Positive Kx cases use the original
   fluent spelling. Route the alternate SQL and Java paths as controls only.
3. SQ-WORKER executes the original typed calls through both packaged AOT
   guest lanes. SQ-ACCEPT joins all three product profiles by case and
   variant. Keep the eight SQL faults separate from the nine general
   [harness mutations](../acceptance/oracle.md#expansion-order-and-required-controls),
   receiver coverage, legal pair witnesses and additional limit controls.
   A new product SQL spelling need not match a reference statement's hash.
   The observed results, effects and declared bind semantics must agree.
