# SQ-PARSER · Parse SQL, templates and custom query parts

Design commit `2fcb1e64213602c7bb4c759c9892acbbdc5a6be0`

Start dependencies `SQ-CORE`

Additional acceptance dependencies `SQ-EXPR, SQ-SELECT, SQ-DML, SQ-DDL, SQ-MODEL`

## Inputs

- [SERV revision 2](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/services.md)
- [ARCH revision 6](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/architecture.md)
- [EXPR revision 2](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/sql/expressions.md)
- [DDL revision 2](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/sql/ddl.md)
- [NUKE revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/nuke.md)
- [VERIFY revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/local-verification.md)
- [QUAL revision 1](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/qualifications.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [oracle](../acceptance/oracle.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite/Parsing/`
- `src/Kx.Sqlite/Templates/`
- `tests/Kx.Sqlite.Tests/Parser/`
- `tests/sqlite/surface/bindings/SQ-PARSER.json`
- `tests/sqlite/corpus/SQ-PARSER/`
- `eng/Kx.Build/Sqlite/Suites/parser/`
- `eng/Kx.Build.Tests/Sqlite/parser/`

## Local controls

From Plan print the frozen work for this packet. Apply the [local protocol](../acceptance/local.md) and stage `tests/sqlite/corpus/SQ-PARSER/local-controls.json` in Kx. This read-only command verifies inputs. The Exit command separately tests the implementation.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-PARSER
```

Run NC-BOUNDARY including a trigger with embedded semicolons, preflight the whole list and prepare each statement only once its dependencies exist.

[command controls](../research/command-controls.md) · [services probe](../research/services-probe.md)

## Implementation sequence

1. Implement the tokenizer and full-input entry points from SERV with exact source offsets and controlled recursion. Use the public tree for results. Cover parameter index semantics, CTE, trigger, DDL and compound grammar. Reject multiple statements on single-query paths.
2. Implement part templates and trusted plain SQL overloads with a distinct scanner mode. Validate substituted names, repeated slots, comments and brace escapes. Enforce the same profile and transaction validation as on constructed nodes.
3. Round-trip accepted SQL through canonical rendering, test every prefix cut of representative cases and run bounded generated expression trees against independent SQLite. Include quoted question marks, nested CASE in a trigger and transaction-control input.
4. Turn every input from the [parser and template probe](../research/services-probe.md) into separate accepted and rejected fixtures. Reparse canonical text and check locations on malformed tokens. Mix three result kinds and a failing fourth command. Assert preflight, boundary and sentinel behavior.

Use SQ-LOCAL with real parsed plans for the mixed-result and sentinel checks. Validate transaction-control nodes against the SQ-CORE capability contract and count dispatches on refusal. Supply the inputs to SQ-SERVICES for replay through the public transaction API.

## Required behavior

| Feature | Decisive check |
| --- | --- |
| `parser` | Round-trip every accepted grammar form, reject trailing SQL and diagnose byte or character position |
| `templates` | Question marks in quotes and comments are inert, repeated typed parts produce repeated binds |
| `parseparams` | Compare numbered and repeated markers, mixed braces and sequential substitutes, quoted comments and trailing delimiter |
| `multicommand` | Preflight the full list and test first failing index, previous effects, empty rowset metadata and an untouched sentinel |

Replay [independent controls](../acceptance/vectors.json) `V-TEMPLATES`.

## Review inputs

Review keys · runtime 138 · tooling 0 · manual 27 · SHA-256 `bcccaceb0e2ac451a3b3b7d20885b1512065cea8104b7b7117584c3b78586ab1`

Use the [pinned review directory](../README.md#1-verify-the-starting-point) and reconcile this initial list with [surface closure](../acceptance/surface.md).

```sh
python3 "$review/eng/surface/queue_index.py" --packet SQ-PARSER
```

## Exit

```sh
dotnet run --project eng/Kx.Build -- VerifySqlite --suite parser
```

Every supported entry point has positive and negative grammar cases. Malformed templates and extra statements produce located failures without dispatch.
