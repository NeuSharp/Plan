# Cross-language and SQLite acceptance

Use three independent inputs for each SQLite-capable behavior. The public
Java chain establishes API shape and the observed jOOQ profile. Handwritten
SQL or an explicit expected outcome establishes semantics. A C# consumer
compiled against Kx must construct and execute the equivalent chain on each
applicable host. Matching SQL text alone proves neither bind order nor the
result. The [upsert discrepancy](../research/jooq-probe.md) is a concrete
reason to separate these checks.

## Which testing model to use

| Reference | Adopt | Boundary |
| --- | --- | --- |
| [jOOQ 3.21 Quality Assurance](https://www.jooq.org/doc/3.21/manual/reference/quality-assurance/) | Test QueryPart rendering and binding in isolation, then execute against a real database. Diff generated code and compile realistic consumers. | The upstream manual describes more than 10,000 integration queries over many dialects. A query count cannot substitute for SQLite coverage. Author fixtures against the public artifact. Do not depend on access to the upstream integration suite. |
| [SQLite testing](https://sqlite.org/testing.html) and [sqllogictest](https://sqlite.org/sqllogictest/doc/trunk/about.wiki) | Keep a deterministic corpus of independently authored answers, replay it and reduce failing generated cases. | sqllogictest concentrates on result correctness. Add explicit binding, mapping, schema, locking, transaction, cancellation and host tests. Running SQLite's own engine tests does not qualify the C# renderer. |
| [Native AOT guidance](https://learn.microsoft.com/en-us/dotnet/core/deploying/native-aot/fixing-warnings) | Publish real consumers. Fail managed AOT and trimming diagnostics and execute the published artifacts. | A native local run and a Worker WebAssembly run exercise different binaries. Require both. |

## Future product runner

These are **Kx implementation requirements**. Implement both suites in the
existing NUKE project using the shared C# runner at
`eng/Kx.Build/Sqlite/Runner/`. Use the same targets in local checks and CI.
Plan's Python documentation CI does not download JARs, execute product code
or publish artifacts. The product commands below run from the Kx root once
[SQ-CI](../tasks/SQ-CI.md) has registered the adapters.

```text
dotnet run --project eng/Kx.Build -- VerifySqlite --suite oracle
dotnet run --project eng/Kx.Build -- VerifySqlite --suite differential
```

| NUKE suite | C# adapter under `eng/Kx.Build/Sqlite/Suites/` | Adapter tests under `eng/Kx.Build.Tests/Sqlite/` | Independent input |
| --- | --- | --- | --- |
| `oracle` | `oracle/` | `oracle/` | Java fixtures, handwritten SQLite, expected traces |
| `differential` | `diff/` | `diff/` | Frozen reference bundle, generated cases and candidate package feed |

1. Under `tests/sqlite/oracle/` pin JDK 25 and the five Maven coordinates
   and hashes in the [JVM probe](../research/jooq-probe.md). Add the two
   pinned generation JARs for codegen cases. Resolve into an isolated test
   cache. Launch the JDK tools from C# with separate argument tokens.
   Compile Java sources with the exact classpath. Keep source archives off
   that classpath and exclude machine-wide Java dependencies.
   Use default jOOQ OSS 3.21.10 settings for profile `default`. Profile
   `native-returning` changes only
   `FetchTriggerValuesAfterReturning.NEVER`. Record all settings overrides,
   drivers, engine source IDs and enabled extensions. Keep Java entirely
   outside consumer packages and Worker builds.
2. Put synthetic seed SQL, expected outcomes, stable case descriptors and
   reviewed reference traces in `tests/sqlite/corpus/`. Group them by
   fixture and case ID. Keep Java and C# consumer source in the appropriate
   test projects. Both construct queries through their public APIs. Never
   feed the Java output SQL back into the C# system under test as a substitute
   for invoking the corresponding C# API.
3. In `oracle`, validate references and unique case IDs, run the JVM driver,
   run independently authored SQL on a second database, compare against
   checked-in expectations and report a diff. Preserve the Java and direct
   SQLite executors as separate controls. Neither calls the product renderer
   or mapper. Record exception stage even on render failure. Run both
   controls twice and fail unstable output after stripping only timestamps,
   temp paths and elapsed times. Do not modify expected files in this mode.
4. In `differential`, verify the oracle inputs and candidate package hashes.
   Freeze portable case descriptors for [SQ-WORKER](wrangler.md) before
   executing local comparisons. Compile independent package consumers in
   disposable directories, run Kx on clean SQLite and compare the traces
   below. This suite closes on its local keys. SQ-ACCEPT joins those reports
   with distinct D1 and Durable Object observations against the same inputs.
   Every missing, duplicated, unexpected, skipped or inconclusive required
   result fails its gate. A capability refusal passes only as its own
   explicitly negative case.
5. For a changed pin, diff old and new traces side by side. Investigate
   differences before committing a new expectation. Include the reason,
   reference source, affected case and member IDs, and a permanent regression
   case. A run that produced an updated golden cannot approve it.

Use the [product evidence contract](../product-ci.md) for all comparisons.
The shared runner owns case selection, producer verification and verdicts.
`--inputs` accepts one read-only bundle root containing all needed producers.
Give each writer a private empty `--output-dir`. Enumerate expected keys
with `--list-cases` and run the planned `--shard` assignments. A
`--case-id lookup.user.eq-long` replay is diagnostic only. Capture driver
exit, diagnostics and exact trace bytes separately. The existing
[Command helper](https://github.com/NeuSharp/Kx/blob/cc7271ba1f76bded94879bd1c0ef5a6f3ae78ac8/eng/Kx.Build/Command.cs)
trims terminal newlines on captured stdout. Use a dedicated evidence file
for byte comparisons and reject missing, malformed or incomplete traces
even on a successful child exit.

## Test isolation and comparison

Seed a fresh database for each standalone case. A scenario may share state
**only** across its own ordered steps. Use a unique file/database/object per
parallel lane. For engine comparisons set the same foreign-key policy, seed,
locale, clock inputs and collation and record the effective values. Probe
actual features at startup, including the requested modules. Pin both the
minimum supported SQLite profile and the local package build. Record the
workerd version and compatibility date when SQLite identity queries are denied.
Record those denials, then test actual capabilities. When engines differ,
execute the independent SQL on each target and label host differences.

| Layer | Required observations | Failure example |
| --- | --- | --- |
| Public API | Compile both chains, resolve declaring overloads, assert projection types and nullability, evaluate argument enumerables once, inspect emitted diagnostics for negatives. | A field binds as an object value, an incomplete join exposes fetch or a two-field projection silently falls back to a dynamic record. |
| Render | Preserve raw SQL and per-implementation golden. Tokenize for quote style, insignificant whitespace and keyword case when comparing equivalent grammar. Compare projection ordinals, identifier segments, grouping and parameter locations. | A quoted dot splits into two names, a comment changes a slot, a rewrite leaks its rank column. |
| Bind and execute | Collect indexed SQL and values, [execution listener events](https://www.jooq.org/doc/3.21/manual/sql-execution/execute-listeners/) and JDBC statement binds. Capture actual C# command plans and provider calls. Compare logical input, physical occurrences after lowering, value, type, statement, dispatch count and transaction owner. | A repeated parameter disappears, an upsert fetches another row or a statement executes after preflight refused its batch. |
| Data | Preserve duplicate labels, column order, row count, multiplicity, SQLite value classes where observable and mapped values. Record raw cells and decoded records separately. | SQL NULL becomes zero, an empty nested result becomes NULL, duplicate rows collapse or `2^53+1` rounds on a Worker. |
| Effects | Read the post-state separately, including related rows, triggers, affected counts, schema metadata and transaction outcome. Verify disposal on early exits and faults. | A result looks right but an inner rollback also lost the outer write. |
| Failures | Record compile, render, validate, prepare, bind, execute, read, map or cleanup stage, stable category, optional native error, dispatch count and certainty of effects. Keep provider messages diagnostic. | A syntax failure is accepted for an expected cardinality error, or an uncertain write is retried automatically. |

* The [SQLite storage classes](https://sqlite.org/datatype3.html) are the
  baseline. Encode null as a distinct tag, signed integers as decimal strings,
  finite reals as 16 hex digits of their binary64 bits, text as exact Unicode
  and blobs as base64. Specify a numeric tolerance only for an individual
  mathematical case with justification. Preserve signed zero where observable.
  Test non-finite and out-of-range inputs as explicit provider cases. Mark a
  lost type distinction as unavailable and test its contract independently.
  Never infer the original storage class from a JavaScript Number.
* Compare sequences where order is guaranteed. With a partial ordering,
  compare multiplicities within each tied group. Add an unambiguous final
  key before testing pagination. For unordered results compare bags of full
  typed tuples. Check [RETURNING rows](https://sqlite.org/lang_returning.html)
  as a bag and read final trigger-modified state separately. Nested rows
  inherit their own ordering policy. Preserve JSON array order, duplicate
  keys and the distinction between a JSON null and SQL NULL. A text result
  remains text even if it parses as JSON.
* Snapshot each backend's SQL independently. A deliberate rewrite may use
  different SQL and slot counts. Require an explicit source-to-physical
  bind map, independent result witness, scope and side-effect checks. A
  repeated named value contributes one occurrence per rendered use on Kx.
  Compare `?` and `$p0` by slot identity. Never replace tokens by regex.
  Explicitly exercise literal and commented question marks.
* For an unsupported or edition-limited Java operation, preserve its actual
  trace. If SQLite can express the promised behavior, supply an independently
  authored positive case. The JVM render failure for QUALIFY requires a
  separate executable derived-table witness. A row lock unavailable in
  SQLite requires a pre-dispatch refusal and zero side effects. Keep a
  reviewed reason for each such difference.

## First product case

Create one case descriptor for the [resolved user lookup](surface.md) under
`tests/sqlite/corpus/`. After seeding, call
`ctx.select(USER.ID, USER.NAME).from(USER).where(USER.ID.eq(id)).fetch()`
and
`await ctx.Select(User.Id, User.Name).From(User).Where(User.Id.Eq(id)).FetchAsync()`
with id 7. Assert Java `Record2<Long,String>` and C#
`Record2<long,string>` inside their respective results. Use the generated
table instances. On the Java side, pin a jOOQ generator forced type of
`BIGINT` for this fixture's `user.id` and assert the resulting field
type is `Long` before compiling the call. SQLite's declared `INTEGER`
can otherwise produce a 32-bit Java field, as measured in the
[pinned generator experiment](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/api/codegen.md).
Keep the default generator as a separate regression control. Here is
the complete input for this case.

```json
{
  "id": "lookup.user.eq-long",
  "featureIds": ["dsl", "select", "comparison", "fetch"],
  "surfaceIds": ["101080ad328e48e3", "8c53af6192cc83d0", "85d5e18f7e6509df", "b425f2595f0321ad", "6a3ca30b1349e148"],
  "reviewKeys": ["api:101080ad328e48e3", "api:8c53af6192cc83d0", "api:85d5e18f7e6509df", "api:b425f2595f0321ad", "api:6a3ca30b1349e148"],
  "profiles": {"local": "execute", "d1": "execute", "do": "execute"},
  "java": "default",
  "setup": [
    "CREATE TABLE user(id INTEGER PRIMARY KEY, name TEXT NOT NULL)",
    "INSERT INTO user VALUES(7,'Ada'),(8,'Lin')"
  ],
  "control": "SELECT id,name FROM user WHERE id=?",
  "binds": [["integer","7"]],
  "order": "sequence",
  "expected": {
    "dispatches": 1,
    "columns": ["id","name"],
    "rows": [[["integer","7"],["text","Ada"]]]
  }
}
```

The case ID resolves the independent builders in both registries. Verify
`surfaceIds` from the Java compiler in invocation order, including argument
calls and repeats. Resolve `reviewKeys` through the [three catalogs and additions](surface.md), preserving all distinct covered keys in first-visit order. Verify `featureIds` against the pinned Design rows.
Reject unknown fields, duplicate JSON keys, unresolvable references, empty
registries and undeclared profiles. For an existing [SQL control](vectors.json)
add `vectorId`, check its feature is present and verify the shared fixture
followed by the case setup, SQL, binds and rows after translating to the tagged form. The Plan
control format is a small standalone SQLite subset. Product traces can additionally express
typed blobs, nulls, errors, effects and multi-step actions.

Collect separate observed records keyed by case, seed, profile, runner and
step, with build and input digests in the run header. Store SQL, statement
index, bind map, projection, cells, affected rows, state checks, listener
order, rollback outcome and error detail as applicable. In a rejection
specify stage, code and zero dispatches. For a host-independent operation
assert the required observable, such as the rendered name or generated
source. Never log live values, credentials or bookmarks. The only unredacted
corpus values are deterministic test inputs.

## Expansion order and required controls

1. Port all 14 successful rows and all negative or divergent outcomes in
   [the pinned Java probe](../research/jooq-probe.md) to separate consumers.
   Preserve the ordered scenario dependencies or construct a new exact
   pre-state for every step. Test default upsert id 2 with a different last
   inserted id and require the correct result from Kx. Add trigger, ignored
   conflict, multi-row and WITHOUT ROWID variants. Force zero, one and two
   rows for each cardinality terminal. Verify no connection, cursor or
   transaction handle escapes disposal.
2. Build the per-member and legal continuation queue from the
   [surface gate](surface.md). For each Design feature include its mandatory
   check, a counterexample to the simplest incorrect implementation, boundary
   values and all target dispositions. Exercise typed fluent, detached,
   mutable, parsed and rewritten variants when applicable. A raw-SQL call
   counts only for its own explicit API. Include aliases, arities, null
   lifting, stale snapshots, case-sensitive identifiers, AOT-safe converters
   and duplicate columns in the compile fixtures.
3. Start generated tests with the [128 nullable seek
   checks](../research/jooq-probe.md). Repeat with an explicit total order,
   a missing anchor, collations and a page size of one. Use the full sorted
   result as the independent witness. For a fixed dataset concatenated
   forward pages must visit each row exactly once. Test the previous
   boundary against the declared before contract, including a NULL anchor.
4. Generate compositional cases from the typed grammar with a bounded depth
   and fixed seeds checked into the corpus. Serialize each generated case
   once for both builders. Vary empty input, all NULL, duplicates, ties,
   integer extremes, quotes and unusual names. Compare semi joins against
   EXISTS, anti joins against NOT EXISTS, filtered counts against grouped
   controls, nested collections against independent child queries, and
   compound multiplicity against a counted bag. Test volatile expressions
   separately. Only assert algebraic equivalences valid under SQL NULL,
   affinity and collation rules.
5. Run transaction scripts through each host's own contract. Local tests
   need a file and two connections for writer contention, with explicit
   barriers and bounded timeouts. Force faults before dispatch, between
   statements, during mapping, at commit and after losing a response. Check
   both visible state and outcome certainty. Use distinct D1 batch and
   Durable Object callback scenarios from the [Wrangler gate](wrangler.md).
   A prepared final dataset cannot certify rollback.
6. Mutation-test the harness. Deliberately drop a duplicate row, swap bind
   slots, remove the outer sort, collapse duplicate labels, alter a generated
   property, convert a blob to text, return the previous insert id, omit a
   required case and simulate an accepted skip. Each must trip the intended
   assertion. Shrink failures by deleting rows and optional clauses while
   retaining type correctness and the same failure category. Check in the
   minimal case and seed before fixing the product.

## Compiler, AOT and release evidence

Use the [Kx sqlite baseline](https://github.com/NeuSharp/Kx/tree/cc7271ba1f76bded94879bd1c0ef5a6f3ae78ac8)
with SDK 11.0.101, NUKE 10.1.0, MSTest 4.5.3 and Microsoft.Testing.Platform.
Preserve the existing [project selection and verification](https://github.com/NeuSharp/Kx/blob/cc7271ba1f76bded94879bd1c0ef5a6f3ae78ac8/eng/Kx.Build/Pipeline.cs)
steps. CheckTooling covers build-adapter tests. Run product assertions in
`tests/Kx.Sqlite.Tests` and compare the exact discovered case set with
results in addition to the runner's minimum test count. Keep the build
tool independent of product assemblies. Compile the [shared consumer](consumer.md)
under C# 14 and 15 on net10.0 and net11.0. Materialize the external
`*.csproj.in` fixture templates as `*.csproj` only in disposable staging.
Use a separate net11.0 local consumer and the SharpFlare guest target in
the [Worker protocol](wrangler.md).

* Generate twice from a single schema, compare bytes with a clean build
  in another checkout, change one input, then regenerate and inspect
  affected symbols and incremental caching. Assert diagnostic code and span
  for collisions, illegal schema input and stale generated members. Compile
  the resulting sources and run the generated mappers against real rows.
* Consume candidate packages from an isolated feed. Publish the local test
  app with `PublishAot=true` in its project, a matching RID and a locked
  restore. Run the binary with its packaged SQLite dependency and assert
  `RuntimeFeature.IsDynamicCodeSupported == false`. Compare the managed and
  native results. Exercise high-degree generics, nullable outer joins, nested
  JSON, BLOBs, cancellation and a transaction rollback. Record native binary
  size, publish log and runtime source ID. The [disposable Native AOT
  replay](../research/native-probe.md) demonstrates the toolchain only.
* Build the guest package independently. Verify the generated AOT module
  and run it under Wrangler. Require real D1 and Durable Object evidence.
  Fail new managed linker or dynamic-code warnings, analyzer suppression
  used to hide missing coverage, omitted host results or an interpreter
  substituted for an AOT build.
* Report counts by feature, member, profile and verdict, plus exact
  exceptions and expected rejections. Require zero unexplained divergences,
  missing required positives, stale pins and unexplained exclusions. A
  baseline change must preserve the original counterexample and document
  the new observation.

## Deterministic composition and mutation gates

Use the following initial regression budget in addition to the full receiver, manual and feature obligations. These numbers define a reproducible first corpus. They do not estimate the fraction of possible SQL programs covered.

Start with the [frozen 256 descriptors and answers](../research/compositions.json),
[replay and eight fault definitions](../research/compositions.md) and
[384 JVM observations](../research/compositions-jvm.md). At the Plan root
run `python3 eng/ci/compositions.py` to check the SQLite controls. Keep the
32 direct DISTINCT ON plus seek discrepancies as mandatory counterexamples.
Apply seek to the winning rows, including the unique cursor component.
Check the returned row and post-trigger state independently on INSERT SELECT.
The reference controls already have fixed inputs. SQ-ORACLE ports the
witnesses, SQ-DIFF builds both typed call chains under the same identities
and SQ-WORKER repeats the packaged C# cases through both bindings.

1. Freeze a manifest of all legal adjacent receiver edges and of applicable axis pairs within each family. Axes are construction route (attached, detached, mutable, parsed), argument role (value, field, row, subquery), degree (1, 2, 22, 23), data shape (empty, singleton, all NULL, duplicate, mixed), order (none, total, ties, NULL first or last) and host. Derive legality from compiled signatures, SQL grammar and host capabilities. Each excluded pair needs a cited reason. Require a witness for every legal pair and a witnessed refusal for a prohibited next step in each restricted state. A pair count without the actual set fails.
2. Start with eight templates. Use correlated aggregate under an outer join, recursive CTE with a cycle guard, nested set operands with independent limits, GROUP BY plus a window then QUALIFY, DISTINCT ON with mixed-direction seek, nested MULTISET over zero or repeated children, UPSERT with RETURNING and an AFTER trigger, and limited joined DELETE with a duplicate source. Give each a separate relational or post-state control. Vary nesting at legal depths 1, 2, 4 and 8 using transparent derived tables or nested predicates. Keep explicit aliases and a total order where the control requires one.
3. Produce **32 distinct descriptors per template** before comparing any result. For template numbers 0–7, depth indices 0–3 and samples 0–7 use seed `(template * 4 + depthIndex) * 8 + sample`. For draw i take the big-endian first 8 bytes of SHA-256 over UTF-8 `kx-sqlite/v1/<seed>/<i>` with decimal integers starting at 0. Reduce modulo the length of a fixed ordered choice list recorded in the fixture. Include the sample ordinal as a unique sentinel in the seed data. Require identical descriptor bytes on repeat generation and a nonempty assertion on each. Keep all 256 descriptors, then add witnesses until every required pair is covered. If a host limit is hit, retain the exact negative and add an in-budget positive for the same operation when possible.
4. Exercise each configured limit at one below, exactly at and one above the measured bound. For failures check the error stage, dispatch count and unmodified sentinel. Do this after lowering as well as on the input tree. In a separate fault lane change one observable at a time. All nine mutations in expansion step 6 and every mutation in [surface closure](surface.md) must be detected for the correct reason. A setup or toolchain failure cannot count as a detection. Restore the input and require a clean pass.
5. Start with [37 local vectors](vectors.json), [32 state controls](edge-cases.md), the [service observations](../research/services-probe.md), all previously minimized failures and the manual queues. Keep control IDs stable. Map `edgeId` and one-based `step` to the exact setup, SQL, binds, columns, expected rows or extended error and post-step transaction state. Do not flatten multi-step scenarios into independent requests. Generate an equivalent typed call sequence and the host-specific observations in [Wrangler acceptance](wrangler.md). Reproduce default and native-returning settings separately whenever they change the result. Reconcile the full roster including legitimate failures, with zero unexpected skips, missing keys or unreviewed differences.

### Resolve the remaining pair set

For each applicable family enumerate the six axes in the order in step 1.
Split NULL first and NULL last into separate values. With axis lengths
4, 4, 4, 5, 5 and 3 there are 4,800 raw tuples and 259 cross-axis pairs
before eligibility checks. Verify these input numbers separately from the
eligible denominator. Apply the receiver, grammar, role and host rules to
**whole tuples**. A pair is eligible when at least one complete legal tuple
contains it. Retain the rule IDs and rejected witness for exclusions. Keep
a non-applicable axis or family explicit and continue to check its applicable
subsets. Do not classify a missing implementation as an exclusion.

1. Construct keys `(family,axis1,value1,axis2,value2)` with axis1 before
   axis2. Project all legal tuples onto their 15 two-axis subsets. Record
   legal adjacent receiver edges separately. Neither set implies the other.
2. Remove only the pairs witnessed in the original corpus by an actual
   matching call, data shape and host. For remaining pairs, choose the legal
   tuple covering the most uncovered keys. Break ties by the listed axis
   order, listed value order and then ordinal case ID. Add a fresh fixture,
   both typed call paths and independent control. Repeat until no pair remains.
   If progress stops, fail with the uncovered keys and their candidate tuples.
3. Store the mapping from each key to its witnessing case IDs in the frozen
   selection. At reconciliation recompute the witnessed set from successful
   eligible executions. Require exact equality, uniqueness of the case roster
   and no missing edges. A failed or skipped case cannot cover a pair.

### Fault-lane witnesses

SQ-ORACLE freezes one passing trace per row. SQ-DIFF tests the comparison
rules with one injected change at a time. SQ-CONSUMER supplies the real
generated-symbol witness and SQ-CI exercises the two runner mutations.
Repeat on a restored input. Record the exact failed assertion, the untouched
input digest and the restored pass. These are additional to the eight SQL
mutants and the [catalog and receiver mutations](surface.md).

| Key | Single change | Required detection |
| --- | --- | --- |
| M01 | Remove one terminal `[base+4,2]` from `compose.cycle.1.0`. | The result loses one occurrence of the tied tuple. |
| M02 | On the direct `compose.seek.1.0` control exchange slots 2 and 3, one-based, in `[-6,-6,1,3]`. | Reject the physical value-to-slot map before comparing rows. Apply the equivalent mix-up to the candidate's own slot map. |
| M03 | Remove only the final ORDER BY on `compose.qualify.1.0`. Leave the window order intact. | Reject the missing outer order in the parsed render trace even if the engine happens to emit the same rows. |
| M04 | Collapse the three x labels of V-BIND to one name as in an object map. | Reject the projection width or ordinal labels before mapping. |
| M05 | Apply [C11](consumer.md#drift-and-negative-controls) to the copied schema and rebuild the consumer with the old property access. | Require CS1061 at User.Name, then a clean build with User.Title. |
| M06 | Change the typed cell for `SELECT x'4142'` from BLOB bytes 41 42 to text AB. | Reject the storage tag even though the UTF-8 bytes match. |
| M07 | Substitute id 7 for 2 in the returned row of `compose.upsert.1.0`, retaining the original n and post-trigger state. | Reject the wrong returned primary key even though the final table matches. |
| M08 | Remove one expected `compose.delete.8.7` result from the staged report while keeping its planned key. | Report the precise missing key at reconciliation. |
| M09 | Keep that key and change its successful status to skipped. | Fail on the inadmissible verdict even though planned and observed ID sets match. |
