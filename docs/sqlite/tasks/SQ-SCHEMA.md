# SQ-SCHEMA · Capture canonical SQLite schemas and migration history

Design commit `98f0b7876532362b132cc12b0acb64f40df80789`

Start dependencies `SQ-BUILD`

Additional acceptance dependencies `SQ-CI`

## Inputs

- [GEN revision 3](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/api/codegen.md)
- [DDL revision 2](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/sql/ddl.md)
- [LOCAL revision 3](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/runtime/local.md)
- [NUKE revision 1](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/contracts/nuke.md)
- [VERIFY revision 1](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/contracts/local-verification.md)
- [QUAL revision 1](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/contracts/qualifications.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [consumer](../acceptance/consumer.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite.Tool/Commands/`
- `src/Kx.Sqlite.Tool/Program.cs`
- `src/Kx.Sqlite.Tool/Snapshot/`
- `tests/sqlite/schema/`
- `tests/Kx.Sqlite.Tests/Schema/`
- `tests/sqlite/surface/bindings/SQ-SCHEMA.json`
- `tests/sqlite/corpus/SQ-SCHEMA/`
- `eng/Kx.Build/Sqlite/Suites/schema/`
- `eng/Kx.Build.Tests/Sqlite/schema/`

## Local controls

From Plan print the frozen work for this packet. Apply the [local protocol](../acceptance/local.md) and stage `tests/sqlite/corpus/SQ-SCHEMA/local-controls.json` in Kx. This read-only command verifies inputs. The Exit command separately tests the implementation.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-SCHEMA
```

Capture hidden and generated columns, partial index text, foreign keys and high-water mark 99. Confirm no-change replay and one changed expression.

[binding controls](../research/binding-controls.md)

## Implementation sequence

1. Implement `dotnet kx-sqlite snapshot` with ordered migration discovery, fresh offline SQLite replay and deterministic schema serialization. Capture SQLite version, table_list, table_xinfo, index_list, index_xinfo, foreign keys and sqlite_schema entries. Reconcile declarations with parsed source per GEN. Use SQLite native statement preparation and remaining-input offsets for trusted migration files. The later public parser is independent.
2. Record composite and descending keys, strictness, generated and hidden columns, triggers, virtual tables, exclusion of attached and temp names and partial expression indexes. Detect inconsistent input and exclude Cloudflare internal tables. Bind overrides and explicit type decisions to schema identity.
3. Write the reviewed fixture, replay in a second directory and compare exact bytes. Change one migration in a disposable copy, assert `--check` exits 2 without rewriting input, restore the expected digest and verify the clean path. Own `tests/sqlite/schema/expected/` and freeze the expected symbol names, nullability and diagnostic inputs from GEN by hand. This exit is independent of the later SQ-GEN output. At SQ-GEN integration compare its candidate hashes with a second clean generation and the frozen expectations. Add the independently verified per-file hashes as a separate reviewed artifact without changing the schema input.
4. For every SQLite metadata source in the tooling queue, compare a fresh replay and inspected schema against the same canonical snapshot. Force two different foreign keys to the same table, generated fields and nullable composite keys. Verify full key identity before handing off to SQ-GEN.
5. Use `eng/Kx.Build/Sqlite/Suites/schema/` to obtain the Release tool assembly from MSBuild, launch it directly with `dotnet` and verify each exit code, digest and file effect. Test malformed migrations, missing output and drift in `eng/Kx.Build.Tests/Sqlite/schema/`. Keep the source-build check independent of package creation. SQ-CONSUMER repeats the same operations with the locally installed candidate tool.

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
dotnet run --project eng/Kx.Build -- VerifySqlite --suite schema
```

Two clean builds agree, stale inputs fail before compilation and fixtures preserve key order, expressions and nullability.
