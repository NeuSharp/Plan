# Local jOOQ call and SQLite controls

Run date 2026-12-20. Use [call-controls.json](call-controls.json) with
[the inventory gate](../acceptance/surface.md). The records describe the
pinned JARs, a small consumer fixture and direct SQL executions. They supply
starting inputs before Kx exists. Only a fresh consumer of the candidate
package can establish parity.

## Reproduce the compiler census

Use the [pinned inputs](../design-inputs.json) and the three Design SCOPE
catalogs. Reproducing the extraction on this date matched all three catalogs
and the original [guide](https://www.jooq.org/doc/3.21/manual-single-page/)
SHA-256 `afa8c6226dc05ae32755fc66670aa445b10ca2c780358eceb5b0eb5a766c2a66`.
Replaying [the JVM control](jooq-probe.md) matched its stdout digest including
all 14 row checks. For the additional controls, use that verified classpath
plus jooq-meta and jooq-codegen 3.21.10. Exclude sources and other JARs.
Use an empty source path, `-proc:none` and a private class directory. The
foreground suite belongs in the existing Kx C# adapter. Invoke the JDK as
a comparison tool. Neither document CI nor the product needs to load the
live manual.

1. Build the index on the **declared** owner, kind, name and descriptor for
   all methods. Check for collisions within each catalog and across the two
   binary catalogs before using IDs alone. In these pins all method IDs differ.
   Runtime and tooling contain 22,237 and 4,148 methods. Grouping only by
   owner and Java name yields 10,627 and 3,834 groups, including 4,023 and
   175 overloaded groups. Retain every method in each group.
2. Analyze a single empty class through `JavacTask`. Resolve all non-base
   type rows with `Elements.getTypeElement` on the canonical name.
   Check `getBinaryName` against the original binary spelling. For each of
   1,802 receivers take [getAllMembers](https://docs.oracle.com/en/java/javase/25/docs/api/java.compiler/javax/lang/model/util/Elements.html)
   and filter with `ElementFilter.methodsIn`. Keep public methods declared
   under `org.jooq.`, including static members the compiler exposes. Resolve the
   declaration ID before substitution. Reject any missing entry or repeated
   receiver/ID pair. Separate controls cover constructors and fields.
3. Compute the second descriptor using [Types.asMemberOf](https://docs.oracle.com/en/java/javase/25/docs/api/java.compiler/javax/lang/model/util/Types.html)
   on the declaration's public receiver type with its original type
   parameters. Erase each substituted argument and return type using
   `Types.erasure` and encode using ordinary JVM descriptors. Use a slash
   for package separators and retain `$` for nested types. Record the full
   generic view for call checks. Keep named bounds and wildcards. Renumber
   capture variables by first occurrence within a signature. The two
   compilers assigned different temporary numbers to three captures in
   the guide calls while agreeing on the declaring IDs.
4. Hash all lines `receiver TAB id TAB substitutedDescriptor LF` in ordinal
   order, UTF-8 without header or BOM. The receiver is relative to
   `org.jooq.` as in the TSV. Compare `projectionSha256`, then each
   `queues[packet].sha256` by initial declaration owner. Repartition only
   after the initial comparison. GraalVM and Temurin JDK 25.0.5.1 produced
   identical census output. Every method with changed erasure still uses
   its original ID.

| Catalog | Projected methods | Inherited | Erasure changed | Hidden declarations absent |
| --- | ---: | ---: | ---: | ---: |
| Runtime | 244,414 | 223,252 | 17,237 | 35 |
| Tooling | 13,174 | 9,316 | 42 | 0 |
| Total | 257,588 | 232,568 | 17,279 | 35 |

These are candidates on declared public receivers, including Java-specific
and other-dialect owners. The counts do not imply an accessible call at
every consumer, a SQLite operation or a separate C# method. For example,
SelectJoinStep contributes 615 projections, SelectOnStep 12 and
SelectOnConditionStep 635. Test `Join(table)` without ON as an invalid
terminal and repeat with ON as a legal terminal.

### Override and overlap decisions

* The `shadowed` map holds the 35 hidden method IDs absent on all public
  receivers. For each, select all public erased subtypes of the declaration
  owner. Require `Elements.overrides(visible, hidden, receiver)` on every
  matching public receiver and compare the complete list of
  `[receiver, overridingId]` pairs. There were 371 pairs and 61 distinct
  overriding IDs. A hidden declaration can be marked shadowed when the
  map matches. Preserve the overriding operations in the accountable
  queues. Do not apply this shortcut to the 1,330 hidden methods that
  did appear on public receivers.
* Group projected entries by receiver, Java method name and substituted
  erased parameter descriptor, excluding the return. There were 257,496
  groups. The 92 double entries have a compiled `overlaps` record each.
  Compile each recorded `call` in a separate static void method, assigning
  to `var value`. Use `v` of the raw receiver type, nested separators
  converted to dots, or use the supplied qualified static call. Compare
  `Trees.getElement` to `selected` and preserve both `candidates`. An
  unselected route can still be callable through another declared type.
  Raw receivers here isolate Java member choice. The final consumer must
  also compile closed generic instances with their actual bounds.
* Run `calls` with `c` a DSLContext and `a,b` fields of Long and String.
  Assign each call to `var value` and compare its result type after
  removing only the displayed JetBrains NotNull annotation. Retain
  nullability separately. Traverse receiver and arguments before the
  invocation and compare ordered jOOQ method IDs. The 105 calls cover
  4 families × 23 degrees plus 13 argument-role controls. Keep both
  repetitions of the scalar equality in `bool`. Separately compile the
  C# matrix from the pinned API contract. A runtime cast of the first
  projected value of `row(a, "x")` to Field failed with a Long value
  of 3. Use the typed lifted spelling and the analyzer negative control.

## Reproduce the manual evidence

The `manual` array contains the 695 positive-ordinal keys in catalog order.
Preserve the 639 other keys in the full gate. The file contains identifiers
and observations. Fetch only the verified inputs for baseline preparation.
Apply the Design extractor's heading, ordinal, edition and SQLite group
selection. Unescape HTML, normalize CRLF to LF, trim the outside and match
both hashes **before** using any text. Never evaluate a newly changed page
as code. For ordinary verification use the reviewed local fixtures.

### Java path

Build one unqualified class `Examples` with one static method returning
Object per snippet in catalog order, named `m0` through `m694`. Copy the
verified Java expression as the return operand, joining lines with a single
space. Use package imports `org.jooq.*`, `org.jooq.impl.DSL`,
`org.jooq.impl.TableImpl`, `java.sql.Date`, `java.sql.Time`,
`java.sql.Timestamp`, `java.time.*` and `java.math.BigDecimal`. Statically
import `DSL.*`, `SQLDataType.*`, `org.jooq.JSON.json` and `org.jooq.XML.xml`.

* Create five uppercase table instances via `TableImpl<org.jooq.Record>`,
  `super(name(n))` and instance `createField(name(column),type,this)`.
  Use the table names and field order from `seed.oss`, with NAME first
  on both store tables. Map text to VARCHAR and integers to INTEGER with
  DATE_OF_BIRTH mapped to DATE and DISTINGUISHED to BOOLEAN. No key or
  default metadata is synthesized in this compiler fixture. Define `a`
  as an AUTHOR alias using `super(name("a"),null,AUTHOR)`.
* Define x, y and z as integer fields of the same unqualified names.
  Define geometry, geometry1 and geometry2 as the same
  `field("g",Geometry.class)`. Do not stub missing APIs. Keep absent
  procedural variables `i` and `l` out of the source. They account for
  nine unresolved examples in this fixture.
* Use `javac -Xmaxerrs 1000` with the isolated settings above. Match the
  unresolved variable and method names for each `compile-error`. Recompile
  the successful methods in isolation, preserving their original keys.
  Ignore failed methods in this second compilation only. Require an
  explicit control for each original failure. Record deprecated and
  unchecked warnings independently. Compare every jOOQ method invocation
  under each example with `ids` by declaration as above. This trace
  excludes constants, constructors, JDK methods and method references.
  Their independent catalog obligations remain.
* Pass each successfully built QueryPart to
  `DSL.using(SQLDialect.SQLITE).renderInlined(part)` with default settings.
  Replace each CR, LF and TAB by one space and hash the resulting UTF-8
  bytes with no trailing newline. Compare `renderSha256`. Keep indexed
  rendering, binds and actual execution as separate product checks.

| Manual marker | Examples | Compile errors | Render errors | SQL emitted |
| --- | ---: | ---: | ---: | ---: |
| SQL shown | 390 | 2 | 1 | 387 |
| Unsupported | 305 | 93 | 0 | 212 |
| Total | 695 | 95 | 1 | 599 |

The 600 compilable examples produced 1,448 calls to 628 distinct method
IDs. These counts include repeated calls. They cannot certify the full
fluent grammar. DROP TRIGGER and LEVEL failed to resolve in the SQL-shown
set. QUALIFY compiled and failed at OSS rendering. Apply the independent
trigger control, a scoped recursive-depth expression only where defined,
and the explicit post-window wrapper. For each remaining missing symbol
preserve the diagnostic, bind any applicable SQLite equivalent to its
feature witness and provide the precise absence or rejection test otherwise.
A failure caused by a missing procedural variable is fixture evidence only.

### SQLite path

Run two independent inputs per key where available. `guide` is the
hash-matched SQL group published for the selected SQLite version.
`oss` uses the Java output above. Each entry contains a wrapper, outcome
and first observed error category or diagnostic when applicable. The three
outcome positions are embedded SQLite, local D1 and local DO. `R` means
the statement ran, including a command returning no rows. `E` means the
engine or binding reported an error. These letters describe direct probes
only, independently of Design's policy codes.

1. Use a new SQLite 3.55.0 autocommit memory database per entry and the
   exact setup statements in `seed[route]`. For each `alter-table-…`,
   `drop-table…` and `drop-index-statement` add `t(k INT,c INT)`, omitting
   c for `alter-table-add-column…`. Create index i on t(k) for the plain
   index drop. Create view v as SELECT 1 for view drops. For the trigger
   drop create trigger t after insert on AUTHOR with a SELECT 1 body.
   Before COMMIT, ROLLBACK and RELEASE start a transaction. Create
   savepoint s first for rollback-to and release.
2. Leave `statement` input intact. For `unbound-book` append
   ` FROM BOOK`. For `row-equality` use `SELECT <fragment> = (1,'abc') FROM BOOK`.
   For `expr-xyc` use `SELECT <fragment> FROM (SELECT 2 AS x,3 AS y,4 AS c)`.
   Other `expr-` wrappers list the tables to CROSS JOIN in order after the
   projected expression. The fixture forces name resolution and evaluation.
   It does not claim the wrapper models a real application's row counts.
3. Use the [local Wrangler protocol](../acceptance/wrangler.md) with
   Wrangler 4.176.0, compatibility date 2026-12-01 and isolated local
   bindings. Start two new states for each route. The raw control Worker
   calls the JS APIs directly. No account, remote bindings or deployment.
   Accept only the profile and immutable case index over loopback. Never
   provide an arbitrary SQL endpoint. Use one fresh DO identity per key.
   Before each D1 case drop prior views v and a and fixture tables including
   book_archive, t, u, x, and the quoted reserved identifier table, then
   seed via a fixed batch. Omit BEGIN and SAVEPOINT from hosted **setup**.
   Send the actual transaction control as a separate direct negative test.
   Require setup and transport success for every recorded outcome.
4. Execute SELECT and RETURNING with positional `raw()` on D1 and the other
   commands with `run()`. Exhaust the DO SQL cursor through `raw()`.
   Compare outcome positions across both runs. Also retain the raw values,
   row order where defined, duplicate positions and bytes. Normalize blobs
   by hex. Use typed SQLite controls for numeric storage and exact integers,
   since a JS Number alone loses evidence. Match volatile date, time, UUID
   and random outputs by domain properties. Add effects, rollback checks
   and independently computed expected results for the final package run.

| Source | Entries | RRR | REE | EEE | Local binding requests |
| --- | ---: | ---: | ---: | ---: | ---: |
| Published group | 390 | 365 | 8 | 17 | 1,560 |
| OSS renderer | 599 | 392 | 12 | 195 | 2,396 |

The 3,956 requests exclude readiness probes. The groups share 387 keys.
Do not sum them as unique examples. The 17 published failures comprise
ten unquoted keyword identifiers, four interval type spellings, two JSON
wildcard paths and an unbound LEVEL. Quoting makes the ten DDL cases
executable on all three controls. Require portable type codecs and explicit
wildcard expansion or a preflight refusal where semantics are unavailable.
Of the eight published host-only errors, six are direct transaction
commands and two use log10 and power. Exercise approved host transaction
APIs separately. Use pow where qualified and a checked logarithm ratio
when necessary, including NULL and domain boundaries.

### Disambiguate all 23 unsupported markers that ran locally

Select records with no `guide` and an `oss.outcome` beginning with R.
There were 19 RRR and four REE. Treat them as mandatory counterexamples.
The table separates observations on this fixture from the required product
checks. Test exact semantics before assigning any positive disposition.

| Keys or family | Observation and required control |
| --- | --- |
| WITH TIES | The original returned only id 1. Order by AUTHOR_ID and retain both tied ids 1 and 2. Apply a rank boundary before a deterministic outer order. |
| ADD COLUMN position × 3 | SQLite accepted AFTER, BEFORE and FIRST as part of the column **type**. In each case c appeared last. Assert target order and type through table_xinfo with an actual sibling column. Use an approved rebuild or refuse the requested position. |
| ADD CHECK and ALTER SET/DROP NOT NULL | Embedded 3.55.0 alone ran these three. In separate state checks, −1 failed CHECK, inserting NULL failed after SET and became possible after DROP on an initially constrained column. Enforce the version-specific DDL route. |
| Computed columns | Both columns had hidden code 0. Verify generated status and changed output after an update. Keep a plain column out of the successful generated-column path. |
| WITH ORDINALITY | The two elements received 1 and 2. Include a duplicate, NULL and empty input and verify order without a value-based sort. |
| ToChar and DateDiff MONTH | The renderer kept hyphens instead of the requested slashes and returned 58 days for February 3 to April 1, 2020. Require the requested pattern and two month boundaries. Reverse the pair to assert −2. |
| Binary concat, length, ltrim, octet length, overlay, position, rtrim, substring, trim and LIKE | Several successful operations returned text, including concat and trim. Require exact bytes, type, positions and match semantics for embedded zero and invalid UTF-8. A correct ASCII sample cannot qualify a BLOB transformation. |
| Median and Product | Median was 2 on embedded SQLite only. Compare odd, even, empty and NULL sets with the ranked control on other hosts. Product was approximately 8. Include all zeros, mixed signs, NULLs and distinct inputs. |

The guide's `approx-count-distinct-function:1` actually invokes AnyValue.
Keep its exact ID. Add a separate ApproxCountDistinct control on the
three distinct fixture book IDs with expected cardinality 3. Neither the
heading nor the observed MIN result is a cardinality oracle. Likewise,
the same SQL label on both inputs cannot establish reliable duplicate
column mapping, trigger effects or returned DML values. Apply the independent
[behavior gates](../acceptance/oracle.md) in every case.
