# SQ-SCHEMA · Capture canonical SQLite schemas and migration history

Design commit `7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc`

Start dependencies `SQ-BUILD`

Additional acceptance dependencies `SQ-CI`

## Inputs

- [GEN revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/api/codegen.md)
- [DDL revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/sql/ddl.md)
- [LOCAL revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/runtime/local.md)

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
3. Write the reviewed fixture, replay in a second directory and compare exact bytes. Change one migration, assert --check fails without rewriting input, restore the expected digest and verify the clean path. Own schema/expected/ and freeze the expected symbol names, nullability and diagnostic inputs from GEN by hand. This exit is independent of the later SQ-GEN output. At SQ-GEN integration compare its candidate hashes with a second clean generation and the frozen expectations. Add the independently verified per-file hashes as a separate reviewed artifact without changing the schema input.
4. For every SQLite metadata source in the tooling queue, compare a fresh replay and inspected schema against the same canonical snapshot. Force two different foreign keys to the same table, generated fields and nullable composite keys. Verify full key identity before handing off to SQ-GEN.

## Required behavior

| Feature | Decisive check |
| --- | --- |
| `snapshot` | Reorder input files, detect divergent hashes, exclude provider internals and preserve hidden column flags |

## Review inputs

Review keys · runtime 0 · tooling 1574 · manual 5 · SHA-256 `30a2ad7048f7c81eb9f5687503bb7fc06bf56d1d25ac82ef1c127225fc828ea5`

Use the [pinned review directory](../README.md#1-verify-the-starting-point) and reconcile this initial list with [surface closure](../acceptance/surface.md).

```sh
python3 "$review/eng/surface/queue_index.py" --packet SQ-SCHEMA
```

## Exit

```sh
python3 eng/sqlite/verify.py --suite schema
```

Two clean builds agree, stale inputs fail before compilation and fixtures preserve key order, expressions and nullability.
