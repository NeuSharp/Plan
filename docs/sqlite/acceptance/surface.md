# Closing the jOOQ overload and fluent-chain inventory

`SQ-SURFACE` builds the inventory gate and assigns work. Each implementation
owner supplies bindings and fixtures for its assigned rows. `SQ-ACCEPT`
runs closure on a clean product build. The commands below specify **future
Kx checks**. Document CI validates the plan and its pinned inputs separately.

```sh
python3 eng/sqlite/verify.py --suite surface --mode inventory
python3 eng/sqlite/verify.py --suite surface --mode closure
```

## 1. Freeze the denominator

From [the Design input pin](../design-inputs.json), verify the exact commit
and content digests before loading `docs/sqlite/surface/api.tsv`, the
accompanying README, `eng/surface/inventory.py` and the feature matrix.
Follow the README to obtain both Maven artifacts. Run the unmodified extractor
once in comparison mode and again with `--details` into a disposable JSONL
file. Compare `entry` to the full TSV row by ID with bijective cardinality.
Production projects never reference either JAR.

Reject any unexpected value in these fixtures for jOOQ OSS 3.21.10.

| Assertion | Expected |
| --- | --- |
| TSV SHA-256 | `27665fa8363f4b40181abfdf62f7fa98f713070b5f44c3415c5052d5dca735aa` |
| Full unique keys and unique short IDs | 25,679 each |
| Type / method / field / constructor counts | 1,632 / 22,237 / 1,446 / 364 |
| Extra hidden base types / methods | 40 / 1,075 |
| Direct support totals for `all` / `sqlite` / `none` / `other` | 6,584 / 1,196 / 16,028 / 1,871 |
| Entries with a generic Signature attribute | 15,978, including 14,334 methods |
| Direct parent edges between jOOQ types | 1,719 with zero unresolved jOOQ parents |
| Declared methods on `impl.DSL` / `DSLContext` | 2,165 / 941 |
| `DSLContext.select` overloads | 24, comprising degrees 1–22, collection and varargs |
| Degree 1, 2, 22 / collection / varargs IDs | `320c263312afb6f4`, `101080ad328e48e3`, `5d2251e8cdeb0de8` / `168ca73443a11d0b` / `72e7d5e8df99eb3c` |

Use UTF-8 and LF. Recompute each short ID from the first 16 lowercase hex
digits of SHA-256 over the tab-joined owner, kind, name and descriptor with
no trailing line break. Keep the full key and the separate generic signature
as change detectors. A return-type-preserving change in generic bounds may
leave the short ID unchanged.

## 2. Divide the work without dropping APIs

In `tests/sqlite/surface/` maintain a reviewed ownership map and separate
binding files per task. Expand group rules into one decision per ID. Reject
overlaps, dangling rules, unknown feature IDs, unknown task IDs and accidental
empty groups. Each declaration has one accountable owner. A consuming chain
can cross any number of ownership boundaries.

1. Partition by the extractor's 19 `family` values. Keep the original family
   in reports. For `dsl` and `context`, route by method and result type into
   the same feature as the corresponding continuation. For example,
   `Dsl.RowNumber` routes to windows and `ctx.WithRecursive` to CTEs.
   A raw name match cannot classify distinct overloads of `eq`.
2. Route `select`, `table`, `expression`, `aggregate`, `dml` and `ddl` by
   declaring step and operation. Assign `records`, `execution`, `types`,
   `conf`, `exception`, `qom` and `migrations` to their corresponding
   service, model or host owners. Review `api`, `impl`, `tools` and `util`
   against the SQLite use case. Explicitly inspect `util.sqlite`.
3. Initialize a record with `id`, `family`, `ownerTask`, `featureIds`,
   `disposition`, `basis`, `csSymbols`, `caseIds`, `aliasOf` and
   `profiles`. Keep source and probe references in `basis`. Record source
   name, parameter types and order, generic arity, null contract, return type,
   extension receiver, sync/async forms and assembly for each C# symbol.
4. Inventory mode checks the denominator, ownership, references, extractor
   fixtures and gate mutation tests. It may report `open` rows by owner.
   It cannot certify parity. The checked-in ownership map is the work queue.
   Emit expanded decisions and counts in the product test output directory.

## 3. Resolve legal continuations

Read class and member `signature`, `parents`, `access` and `annotationTypes`
from the details stream. Use the JVM descriptor when a generic signature
is absent. Inspect parameter and type-use annotations in the pinned artifact.
Keep method type parameters distinct from enclosing type parameters.

* Start with static and attached factories, generated fields and tables, row
  and record inputs, mutable query builders, service and configuration entry
  points. Add public aliases and callbacks as separate consumer roots.
* Enumerate accessible members on each receiver, resolving inherited members
  and overriding, substituting the receiver's type arguments with
  [Types.asMemberOf](https://docs.oracle.com/en/java/javase/25/docs/api/java.compiler/javax/lang/model/util/Types.html).
  Retain the original declaration key and the instantiated callable signature.
  Constructors belong to the declaring type only. Static methods of interfaces
  require their declaring interface.
* Add a directed edge for each legal call to its resulting step, expression,
  record, execution result or error boundary. Generate a shortest valid path
  from a root and a shortest valid continuation to a terminal or observable
  value. Iterate to a fixed point over declared receiver, declaration key,
  degree class and argument role. Keep type substitutions on witnesses.
  Collapse cycles for graph discovery, then test zero, one and repeated
  occurrences where legal. Include a nested subquery, recursive CTE and a
  composition combining joins, windows, post-filtering and pagination.
* Require coverage of every eligible declaration and step transition,
  including paths through inherited declarations. Pair adjacent clause kinds
  where legal and test a forbidden neighbor when the grammar restricts one.
  The graph is finite. Additional generated compositions and depth-limit
  cases exercise the unbounded query language.
* Resolve a compiled Java witness with [Trees.getElement and
  getTypeMirror](https://docs.oracle.com/en/java/javase/25/docs/api/jdk.compiler/com/sun/source/util/Trees.html)
  after `JavacTask.analyze()`. Use the declaration's enclosing binary type,
  its *declared* erased descriptor and the expression's instantiated result.
  Visit receiver, arguments from left to right, then the call. Record the
  resulting `surfaceIds` array on each [oracle case](oracle.md). Preserve
  repetitions. A bytecode invocation can name an inheriting interface.
  Resolving only the receiver's declared members loses valid calls.

### Reproduce the method-resolution control

Using the classpath from the [Java probe](../research/jooq-probe.md), put this
class in `Consumer.java` beside the jars. Run `javac -cp '*' Consumer.java`
and `javap -c -s Consumer`. Run the compiler-tree pass just described over
the same source. The table records the result observed with JDK 25.0.5.1.
This control requires no database.

```java
import org.jooq.*;
class Consumer {
    Result<Record2<Long, String>> read(DSLContext ctx, Table<?> u,
            Field<Long> id, Field<String> name, long key) {
        return ctx.select(id, name).from(u).where(id.eq(key)).fetch();
    }
}
```

| Call in evaluation order | Bytecode receiver | Declaring type and ID | C# witness |
| --- | --- | --- | --- |
| `select(id,name)` | `DSLContext` | `DSLContext` · `101080ad328e48e3` | `Select(User.Id, User.Name)` |
| `from(u)` | `SelectSelectStep` | `SelectFromStep` · `8c53af6192cc83d0` | `From(User)` |
| `id.eq(key)` | `Field` | `Field` · `85d5e18f7e6509df` | `User.Id.Eq(key)` |
| `where(...)` | `SelectJoinStep` | `SelectWhereStep` · `b425f2595f0321ad` | `Where(...)` |
| `fetch()` | `SelectConditionStep` | `ResultQuery` · `6a3ca30b1349e148` | `Fetch()` or awaited `FetchAsync()` |

Assert `Result<Record2<long,string>>` on the C# side. The scalar `eq`
descriptor uses `Object` after erasure. Comparing two fields must select
`e662bca4d302af41`. Add a distinct Java async witness for `2d6fc16470020a8d`.
Do not credit both Java calls for one Java invocation.

## 4. Close each decision with evidence

| Disposition | Required proof |
| --- | --- |
| `direct` | Exact typed spelling and legal continuation, compiled consumer and matching observable behavior. |
| `adapted` | The C# or SQLite design rule, tested typed equivalent, and an explicit explanation of the execution or type difference. Includes SQLite rewrites and JVM resource replacements. |
| `alias` | One resolvable direct or adapted canonical ID, equivalent semantics and a witness for the alias itself. Reject cycles, lost spelling or lossy overload collapse. |
| `non-sqlite` | Pinned dialect evidence and a negative fixture or proof of a different database-only type. A working documented or probed SQLite form forbids this disposition. |
| `external` | Specific Java platform or internal implementation detail with evidence that no required user-visible SQLite operation is lost. Record a replacement ID for any migrated observable behavior. |
| `shadowed` | Compiler or visibility proof that the declaration contributes no distinct consumer operation. Link the actual overriding ID when applicable. |
| `open` | Missing proof, unassigned behavior, unsupported required operation or unresolved conflict. Blocks closure. |

A family-wide exclusion, missing annotation or commercial-only Java rewrite
failure cannot settle SQLite applicability. For example, `c971f9c09ee3e126`
requires an independent QUALIFY rewrite witness. `7c7edf22f7eecc5b` requires
a row-lock rejection. `7964d3af2d14bcbe` requires separate transaction
evidence even though it has no support annotation.

For each applicable member keep `profiles` for local SQLite, D1 and Durable
Object SQLite. Each entry records one of `execute`, `reject-before-io` or
`host-independent`, its reason and measured case IDs. Test portable behavior
on every capable host. Require a referenced host contract, negative result
and zero dispatches for each unavailable path. A render-only test suffices
only for a pure rendering operation. An exception stub cannot close an
executable SQLite query. A provider limitation never removes an upstream ID.

## 5. Compile, run and enforce

Build independent positive and negative consumers against the candidate
packages. Use the framework and language matrix in the pinned C# contract.
Inspect [Roslyn symbols and inferred types](https://learn.microsoft.com/en-us/dotnet/csharp/roslyn-sdk/get-started/semantic-analysis)
including reduced extension methods, generic arguments and nullable
annotations. Require zero unexpected diagnostics. Assert expected diagnostic
ID and source span for a negative. A failure in fixture setup fails the suite.

* Compile degree 1 through 22 and dynamic 23+, typed values versus fields,
  Java varargs versus collections, generated aliases, scalar subqueries,
  nullable outer projections, `RecordN` mapping and repeated fluent steps.
* Include ordinary `join(TableLike)` (`19e5c2f1d7e003ff`). Its
  `SelectOnStep` has no inheritance path to `ResultQuery`. Reject a direct
  fetch there. Add `on(Condition)` (`88579585ce2f8657`) and require a legal
  fetch. Keep optional path joins separate.
* Reject equalities with incompatible types, projection degree mismatch,
  missing required clauses and unsafe templates. Test a typed SQL NULL and
  ambiguous untyped null separately. Check value, field and subquery forms
  bind distinct symbols even when the generated SQL happens to match.
* For supported SQL carry each witness into [differential tests](oracle.md)
  and the applicable [Worker runs](wrangler.md). Compare results, binds,
  effects, rollback and error stage. For non-SQL API members assert the
  corresponding state, event order, disposal or generated consumer type.
* Mutate a copy of the inputs to remove a member, change a bound while
  preserving erasure, duplicate an ID, alter a parent edge, redirect a
  scalar to the field overload, orphan an alias, omit a provider or replace
  a passing assertion by a skip. Each mutation must fail the corresponding
  gate. Positive controls must still pass.

Closure requires **25,679 unique final dispositions**, a matching reverse
index from cases to decisions and zero unowned rows, open decisions, invalid
exclusions, missing symbols, uncovered eligible transitions, skipped required
cases or unexplained semantic differences. Report counts by disposition,
support state, family, task and host alongside the source and package
digests. A percentage alone cannot satisfy this gate.
