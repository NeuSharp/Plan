# SQ-GEN · Emit incremental schema types, analyzers and AOT readers

Design commit `f86d7d44d802ed1d065c278e46ec28f15628ce0d`

Start dependencies `SQ-SCHEMA, SQ-API`

Additional acceptance dependencies `SQ-MAPPING`

## Inputs

- [GEN revision 2](https://github.com/NeuSharp/Design/blob/f86d7d44d802ed1d065c278e46ec28f15628ce0d/docs/sqlite/api/codegen.md)
- [MAP revision 2](https://github.com/NeuSharp/Design/blob/f86d7d44d802ed1d065c278e46ec28f15628ce0d/docs/sqlite/api/mapping.md)
- [API revision 2](https://github.com/NeuSharp/Design/blob/f86d7d44d802ed1d065c278e46ec28f15628ce0d/docs/sqlite/api/csharp.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [consumer](../acceptance/consumer.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite.Generator/Generation/`
- `src/Kx.Sqlite.Generator/Analysis/`
- `tests/sqlite/generator/`
- `tests/Kx.Sqlite.Tests/Gen/`
- `eng/sqlite/suites/gen/`
- `tests/sqlite/surface/bindings/SQ-GEN.json`
- `tests/sqlite/corpus/SQ-GEN/`

## Implementation sequence

1. Parse AdditionalFiles and options into comparable incremental models. Emit deterministic partial tables, field occurrences, typed aliases, records, foreign keys, navigation, converters, DTOs, DAOs and closed readers. Emit no provider calls at compilation.
2. Implement all KXSG and KXSQL diagnostics at the declared spans and severities. Check for overload priority mistakes, invalid CLR conversions, ambiguous name resolution, null lifting and binding trust.
3. Run incremental two-pass tests with two schemas, alter one unrelated table and inspect the tracked steps. Verify generated UTF-8 bytes across directories and cultures. Compile an old consumer after a breaking rename to demonstrate the expected failure. Give the SQ-SCHEMA owner a proposed symbol and byte-hash report. Compare with the already frozen schema expectation and an independent clean run before accepting this packet. Hand the verified digest manifest to SQ-CONSUMER.
4. Consume the SQ-SCHEMA output from frozen migrations. Exercise the GEN dual-FK, embeddable and forced-type fixtures. For each tooling setting compare emitted symbols, compile diagnostics and consumer behavior on both clean and incremental builds.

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
python3 eng/sqlite/verify.py --suite gen
```

Snapshot drift, invalid input and stale consumers fail precisely. Valid aliases and projections execute on both supported shared targets without reflection.
