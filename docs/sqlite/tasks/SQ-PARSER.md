# SQ-PARSER · Parse SQL, templates and custom query parts

Design commit `d25ed734fc328f1e8df027eba347c15dc57ca8f6`

Start dependencies `SQ-CORE`

Additional acceptance dependencies `SQ-EXPR, SQ-SELECT, SQ-DML, SQ-DDL, SQ-MODEL`

## Inputs

- [SERV revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/contracts/services.md)
- [ARCH revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/contracts/architecture.md)
- [EXPR revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/sql/expressions.md)
- [DDL revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/sql/ddl.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [oracle](../acceptance/oracle.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite/Parsing/`
- `src/Kx.Sqlite/Templates/`
- `tests/Kx.Sqlite.Tests/Parser/`
- `eng/sqlite/suites/parser/`
- `tests/sqlite/surface/bindings/SQ-PARSER.json`
- `tests/sqlite/corpus/SQ-PARSER/`

## Implementation sequence

1. Implement the tokenizer and full-input entry points from SERV with exact source offsets and controlled recursion. Use the public tree for results. Cover parameter index semantics, CTE, trigger, DDL and compound grammar. Reject multiple statements on single-query paths.
2. Implement part templates and trusted plain SQL overloads with a distinct scanner mode. Validate substituted names, repeated slots, comments and brace escapes. Enforce the same profile and transaction validation as on constructed nodes.
3. Round-trip accepted SQL through canonical rendering, test every prefix cut of representative cases and run bounded generated expression trees against independent SQLite. Include quoted question marks, nested CASE in a trigger and transaction-control input.

## Required behavior

| Feature | Decisive check |
| --- | --- |
| `parser` | Round-trip every accepted grammar form, reject trailing SQL and diagnose byte or character position |
| `templates` | Question marks in quotes and comments are inert, repeated typed parts produce repeated binds |

Replay [independent controls](../acceptance/vectors.json) `V-TEMPLATES`.

## Exit

```sh
python3 eng/sqlite/verify.py --suite parser
```

Every supported entry point has positive and negative grammar cases. Malformed templates and extra statements produce located failures without dispatch.
