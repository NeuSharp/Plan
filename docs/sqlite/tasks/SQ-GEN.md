# SQ-GEN · Emit incremental schema types, analyzers and AOT readers

Design commit `98f0b7876532362b132cc12b0acb64f40df80789`

Start dependencies `SQ-SCHEMA, SQ-API`

Additional acceptance dependencies `SQ-MAPPING`

## Inputs

- [GEN revision 3](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/api/codegen.md)
- [MAP revision 3](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/api/mapping.md)
- [API revision 3](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/api/csharp.md)
- [NUKE revision 1](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/contracts/nuke.md)
- [VERIFY revision 1](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/contracts/local-verification.md)
- [QUAL revision 1](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/contracts/qualifications.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [consumer](../acceptance/consumer.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite.Generator/Generation/`
- `src/Kx.Sqlite.Generator/Analysis/`
- `tests/sqlite/generator/`
- `tests/Kx.Sqlite.Tests/Gen/`
- `tests/sqlite/surface/bindings/SQ-GEN.json`
- `tests/sqlite/corpus/SQ-GEN/`
- `eng/Kx.Build/Sqlite/Suites/gen/`
- `eng/Kx.Build.Tests/Sqlite/gen/`

## Local controls

From Plan print the frozen work for this packet. Apply the [local protocol](../acceptance/local.md) and stage `tests/sqlite/corpus/SQ-GEN/local-controls.json` in Kx. This read-only command verifies inputs. The Exit command separately tests the implementation.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-GEN
```

Check unchanged rerun hashes, collisions, metadata width, missing serializer and stale generated consumers. Compare managed and actual AOT executions in downstream runs.

[call controls](../research/call-controls.md) · [native probe](../research/native-probe.md)

## Implementation sequence

1. Parse AdditionalFiles and options into comparable incremental models. Emit deterministic partial tables, field occurrences, typed aliases, records, foreign keys, navigation, converters, DTOs, DAOs and closed readers. Emit no provider calls at compilation. Use the MSBuild-evaluated generator project and the shared `tests/Kx.Sqlite.Tests` project for Roslyn driver tests. Keep the analyzer independent of the build tool and database provider.
2. Implement all KXSG and KXSQL diagnostics at the declared spans and severities. Check for overload priority mistakes, invalid CLR conversions, ambiguous name resolution, null lifting and binding trust.
3. Run incremental two-pass tests with two schemas, alter one unrelated table and inspect the tracked steps. Verify generated UTF-8 bytes across directories and cultures. Compile an old consumer after a breaking rename to demonstrate the expected failure. Give the SQ-SCHEMA owner a proposed symbol and byte-hash report. Compare with the already frozen schema expectation and an independent clean run before accepting this packet. Hand the verified digest manifest to SQ-CONSUMER.
4. Consume the SQ-SCHEMA output from frozen migrations. Exercise the GEN dual-FK, embeddable and forced-type fixtures. For each tooling setting compare emitted symbols, compile diagnostics and consumer behavior on both clean and incremental builds.
5. Route the `gen` suite through `eng/Kx.Build/Sqlite/Suites/gen/`. Stage fixtures in a private output tree, capture compiler and test evidence, then validate tracked step IDs, symbol lists and file digests in C#. Cover missing outputs, stale dependencies and unexpected diagnostics in `eng/Kx.Build.Tests/Sqlite/gen/`. Use the same frozen fixture inputs for later package, Native AOT and guest verification.

## Required behavior

| Feature | Decisive check |
| --- | --- |
| `generator` | Compile alias, composite key and schema drift consumers, diagnose collisions and unknown types |
| `aot` | No reflection fallback, trim and run typed degree 22 under desktop and guest |
| `generatednames` | Compile quoted identifiers, composite paths and a name collision twice, then remove one referenced column and require a diagnostic |

## Review inputs

Review keys · runtime 88 · tooling 3145 · manual 136 · SHA-256 `6c77e10062626f62ef975b2c50b58c60f3199b6fd74a2854554af0fa2220f7db`

Use the [pinned review directory](../README.md#1-verify-the-starting-point) and reconcile this initial list with [surface closure](../acceptance/surface.md).

```sh
python3 "$review/eng/surface/queue_index.py" --packet SQ-GEN
```

## Exit

```sh
dotnet run --project eng/Kx.Build -- VerifySqlite --suite gen
```

Snapshot drift, invalid input and stale consumers fail precisely. Valid aliases and projections execute on both supported shared targets without reflection.
