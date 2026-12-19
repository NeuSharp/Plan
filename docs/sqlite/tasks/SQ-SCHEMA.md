# SQ-SCHEMA · Capture canonical SQLite schemas and migration history

Design commit `d25ed734fc328f1e8df027eba347c15dc57ca8f6`

Start dependencies `SQ-BUILD`

Additional acceptance dependencies `SQ-CI`

## Inputs

- [GEN revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/api/codegen.md)
- [DDL revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/sql/ddl.md)
- [LOCAL revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/runtime/local.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [consumer](../acceptance/consumer.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite.Tool/Commands/`
- `src/Kx.Sqlite.Tool/Program.cs`
- `src/Kx.Sqlite.Tool/Snapshot/`
- `tests/sqlite/schema/`
- `tests/Kx.Sqlite.Tests/Schema/`
- `eng/sqlite/suites/schema/`
- `tests/sqlite/surface/bindings/SQ-SCHEMA.json`
- `tests/sqlite/corpus/SQ-SCHEMA/`

## Implementation sequence

1. Implement dotnet kx-sqlite snapshot with ordered migration discovery, fresh offline SQLite replay and deterministic schema serialization. Capture SQLite version, table_list, table_xinfo, index_list, index_xinfo, foreign keys and sqlite_schema entries. Reconcile declarations with parsed source per GEN. Use SQLite native statement preparation and remaining-input offsets for trusted migration files. The later public parser is independent.
2. Record composite and descending keys, strictness, generated and hidden columns, triggers, virtual tables, exclusion of attached and temp names and partial expression indexes. Detect inconsistent input and exclude Cloudflare internal tables. Bind overrides and explicit type decisions to schema identity.
3. Write the reviewed fixture, replay in a second directory and compare exact bytes. Change one migration, assert --check fails without rewriting input, restore the expected digest and verify the clean path. Own schema/expected/ and refresh its reviewed output only after receiving the generator owner’s proposed symbols and fixture digests.

## Required behavior

| Feature | Decisive check |
| --- | --- |
| `snapshot` | Reorder input files, detect divergent hashes, exclude provider internals and preserve hidden column flags |

## Exit

```sh
python3 eng/sqlite/verify.py --suite schema
```

Two clean builds agree, stale inputs fail before compilation and fixtures preserve key order, expressions and nullability.
