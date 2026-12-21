# Closing the jOOQ overload and fluent-chain inventory

`SQ-SURFACE` builds the inventory gate and assigns work. Each implementation
owner supplies bindings and fixtures for its assigned rows. `SQ-ACCEPT`
runs closure on a clean product build. The commands below specify **future
Kx checks**. Document CI validates the plan and its pinned inputs separately.

```text
dotnet run --project eng/Kx.Build -- VerifySqlite --suite surface --mode inventory
dotnet run --project eng/Kx.Build -- VerifySqlite --suite surface --mode closure
```

Register both modes in the C# adapter at
`eng/Kx.Build/Sqlite/Suites/surface/`. Keep adapter tests under
`eng/Kx.Build.Tests/Sqlite/surface/` and the compiler and product witnesses
under the assigned test paths. The [NUKE project](https://github.com/NeuSharp/Kx/blob/cc7271ba1f76bded94879bd1c0ef5a6f3ae78ac8/eng/Kx.Build/Kx.Build.csproj)
uses the shared runner in `eng/Kx.Build/Sqlite/Runner/` for both local and
CI checks once implemented. Preserve [Kx selection rules](https://github.com/NeuSharp/Kx/blob/cc7271ba1f76bded94879bd1c0ef5a6f3ae78ac8/eng/Kx.Build/Selection.cs)
for affected projects, shared changes and Markdown-only edits.

Start from the [measured call controls](../research/call-controls.md) and
[their data](../research/call-controls.json). Import that JSON alongside the
review queues into `tests/sqlite/surface/inventory/` with SHA-256
`bb8f43abbfd028675ae26d03e971b03324937cb1500d0149e00c0823520a5d5d`.
SQ-SURFACE owns the IDs, compiler trace and owner joins. SQ-ORACLE owns the
independent results. A feature owner should receive a pre-expanded queue,
including relevant manual keys and counterexamples. No discovery of a
substitute reference library, renderer or benchmark is required.

## 1. Freeze the denominator

**Prepare or update the baseline in Plan and Design.** Verify the exact
[Design input pin](../design-inputs.json) and content digests. Follow the
verified `docs/sqlite/surface/README.md` to obtain the binary and source
artifacts for all three modules plus the manual. Use the unmodified
`eng/surface/inventory.py` in comparison mode and emit `--details` into
disposable JSONL files. Compare each runtime `entry` to the full TSV row
by ID with bijective cardinality. Use the tooling and manual comparisons
below for the other catalogs. Record the extractor, source, catalog,
details and queue digests in the reviewed import.

**Check the frozen baseline in Kx.** Import the pinned machine-readable
catalogs, feature matrix, initial routing rows and checksums into
`tests/sqlite/surface/inventory/`. Have C# verify them against the review
manifest. Use the JDK fixture in `tests/sqlite/surface/resolver/` to
reproduce descriptors, signatures, inheritance and annotations from the
verified artifacts. Match normalized detail fingerprints to the reviewed
extractor output and compare the exact key set. Keep downloads and transient
details in isolated storage. Ordinary NUKE checks consume the frozen
inputs without a sibling checkout, live manual lookup or Python runner.
Production projects never reference these JARs.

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

Use the same C# normalization for the reviewed import and the JDK output.
Key each detail by module and full declaration. Store a per-key SHA-256
of a compact UTF-8 JSON array containing the access mask, raw signature,
ordered parents, ordinal-sorted annotation types and declared dialects
in source order. Preserve null for an absent signature or omitted dialect
list. Use the pinned SDK's default System.Text.Json encoding without a
trailing newline. Compare all TSV columns separately, including the
tooling catalog's own `shape_sha256`. Fail duplicate input keys before
building a dictionary. A verified baseline change is the only operation
that replaces these fingerprints.

### Tooling and manual controls

During baseline preparation use the [pinned review directory](../README.md#1-verify-the-starting-point). Its SCOPE chapter lists the reproduction commands and exact hashes. Run Design's `baselines.py` in comparison mode. If the publisher has changed the page, keep the checked-in keys, record the difference and obtain the matching snapshot or review a new pin. Fail affected comparisons until reconciled. A changing upstream page is never a reason to remove a task.

| Key set | Required evidence |
| --- | --- |
| `tooling` | Recompute 3,739 meta and 980 codegen entries. Compare the detail stream from `inventory.py --module … --details`, including access, generic bounds, parents and the generator's hidden base. Check changed inputs, configuration resolution, generated artifacts, compiler and consumer observations. Inspect documented subclass extension hooks too. |
| `manual` with positive ordinal | Recompute 695 Java/SQLite pairs from the guide. Keep OSS and other-edition badges separate. Require 385 + 5 SQL examples and 227 + 78 unsupported labels. Record the correct version group, hashes, resolved Java symbol IDs, settings and the first failing stage. Compile and execute the original shape where available. Reconstruct independent cases without copying unavailable code. Check independent controls for working alternatives, unsupported behavior and any edition discrepancy. |
| `manual` with zero ordinal | Inspect all 639 headings without dialect tables. Extract controls from the prose, settings, non-tabulated examples and API links. Check the surrounding text in the other 642 headings too. A topic may map to several operations. Require linked cases or a reviewed exclusion specific to that topic. |

For each manual key store `catalog`, `anchor`, `example`, `edition`, `sourceHashes`, `javaStage`, `runtimeIds`, `toolingIds`, `featureIds`, `caseIds` and `decision`. For example, `ln-function:1` selects the SQLite 3.40+ group at the floor. Run a known positive input and a domain error and probe optional math support on each host. For `drop-trigger-statement:1` the page badge is insufficient grounds for exclusion. Execute independently against a real trigger, verify later inserts have no trigger effect and include a missing-object failure. A positive working SQLite shape anywhere reopens a contradictory exclusion. Cross-check the introduction, examples outside chapters 3–5, release changes, protected extension points, generated API and host extensions for extra spellings. Assign each additional observation a stable `extra:<source>:<path>` key, a source pin and the same proof requirements. Keep additions separate from the baseline total.

## 2. Divide the work without dropping APIs

In `tests/sqlite/surface/` maintain a reviewed ownership map and separate
binding files per task. Expand group rules into one decision per ID. Reject
overlaps, dangling rules, unknown feature IDs, unknown task IDs and accidental
empty groups. Each declaration has one accountable owner. A consuming chain
can cross any number of ownership boundaries.

1. Import the TSV output of Design's `queue_index.py --all` produced during baseline preparation. In the C# adapter recompute per-owner row counts and the `catalog TAB key TAB marker LF` digest in source order against the pinned values from `design-inputs.json`. Persist the initial list unchanged. Review all routing exceptions in the SQ-SURFACE map before splitting work. An exception carries original key, initial owner, final owner, rationale, evidence and the transferred case IDs. Expand once, reject reassignment loops and duplicates and ensure the new packet owns its binding file. Partition runtime rows by the extractor's 19 `family` values. Keep the original family
   in reports. For `dsl` and `context`, route by method and result type into
   the same feature as the corresponding continuation. For example,
   `Dsl.RowNumber` routes to windows and `ctx.WithRecursive` to CTEs.
   A raw name match cannot classify distinct overloads of `eq`.
2. Route `select`, `table`, `expression`, `aggregate`, `dml` and `ddl` by
   declaring step and operation. Assign `records`, `execution`, `types`,
   `conf`, `exception`, `qom` and `migrations` to their corresponding
   service, model or host owners. Review `api`, `impl`, `tools` and `util`
   against the SQLite use case. Explicitly inspect `util.sqlite`.
3. Initialize a record with `catalog`, `id`, `family`, `ownerTask`, `featureIds`,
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

### Deterministic expansion and handoff

1. Reproduce the 14 queue fingerprints, 257,588 receiver/method projections,
   35 overridden hidden declarations and 92 overlap witnesses using the
   [local procedure](../research/call-controls.md). Keep the 31,732 declaration,
   tooling and manual keys separate from projections. An extra way to call a
   member adds an obligation to its existing row. Never divide successful
   calls by the number of baseline keys.
2. Attach a projected method to the queue of its **declaration** until an
   explicit transfer. Resolve the 695 positive-ordinal rows by
   `manual:<anchor>:<ordinal>`, preserving the order and multiplicity of
   `ids` from the control. Build the reverse index from each ID to all
   calling examples. The published marker, observed OSS output and each
   raw engine outcome are distinct fields. The 639 headings without a
   dialect table keep separate owners and require independent behavior
   witnesses. An empty source trace cannot close a manual item.
3. For each eligible receiver, sort candidate declaration IDs ordinally.
   Give each positional type variable an independent slot. Use alternating
   long/string projections of degrees 1–22, the dynamic 23-item control,
   then a heterogeneous control with distinct generated fields per position.
   Repeat with equal types and different labels to catch positional swaps.
   Use a generated record and an alias in constrained table slots. Exercise
   scalar, field, single-column query, quantified query and typed NULL for
   comparisons. Include arrays, single-use sequences, expanded arguments,
   repeated values, zero and one rest argument wherever legal. Keep a
   compiler-negative case for each illegal neighbor and rejected inference.
4. Compute shortest paths by breadth-first traversal in both directions.
   Sort roots and equal-length paths by qualified receiver, declaration ID,
   degree and role in ordinal order. Preserve substitutions on each edge.
   Keep one executable witness per distinct legal transition and its role,
   even when another witness shares the same underlying declaration or SQL.
   Materialize a key for each eligible adjacent pair and prohibited neighbor.
   For legal loops retain paths of lengths 0, 1 and 2 plus the composition
   corpus. Missing prefixes, missing terminals and substituted generics
   with no equivalent C# role stay open.
5. Emit a sorted per-owner roster of keys, projected edges, compiler cases,
   manual references, controls and required profile results in the suite
   artifact. Before closure remove one receiver, delete a duplicate trace
   occurrence, swap an overlapping ID, merge two equal-name overloads,
   change a projected descriptor and substitute a guide success for an OSS
   error in six separate copies. Each mutation must trigger its own mismatch.
   Rerun against the unchanged inputs to exclude compiler or fixture failure.

### Reproduce the method-resolution control

Using the classpath from the [Java probe](../research/jooq-probe.md), put this
class in a staged `Consumer.java`. From C# invoke `javac` with `-cp`,
the explicit verified binary classpath, `-d`, a private class directory
and the source path as separate arguments. Invoke `javap` with that
directory on its classpath and arguments `-c`, `-s`, `Consumer`. Run the
compiler-tree pass described above over the same source. Keep JVM tools
as independent consumer controls. The table records the result observed
with JDK 25.0.5.1. This control requires no database.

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

Use [product evidence](../product-ci.md) to keep inventory and closure
results distinct. Inventory may finish before any product assembly exists.
Closure requires the final candidate assemblies, verified source and package
digests and complete dependent evidence. Supply a single `--inputs` bundle
root when using staged producers and a private `--output-dir` for results.
Compare the roster from `--list-cases` to the disjoint union of planned
`--shard` outputs. A filtered `--case-id` run cannot certify closure.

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

Mutate the tooling signature while preserving erasure, remove one positive manual example, misroute the SQLite version, change the edition, delete a topic, assign a second owner and drop a supported path behind an unsupported marker. Require every injected error to fail. Join `surfaceIds` for runtime declarations and `reviewKeys` for all catalogs in the result manifest. Use `api:<id>`, `tooling:<id>`, `manual:<anchor>:<ordinal>` or the registered extra key. Keep each ordered JVM call trace separately.

Closure requires **31,732 unique baseline dispositions** (25,679 runtime, 4,719 tooling and 1,334 manual), all additional keys, a matching reverse
index from cases to decisions and zero unowned rows, open decisions, invalid
exclusions, missing symbols, uncovered eligible transitions, skipped required
cases or unexplained semantic differences. Report counts by disposition,
support state, family, task and host alongside the source and package
digests. A percentage alone cannot satisfy this gate.
