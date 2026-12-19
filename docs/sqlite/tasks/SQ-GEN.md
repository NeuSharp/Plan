# SQ-GEN · Emit incremental schema types, analyzers and AOT readers

Design commit `d25ed734fc328f1e8df027eba347c15dc57ca8f6`

Start dependencies `SQ-SCHEMA, SQ-API`

Additional acceptance dependencies `SQ-MAPPING`

## Inputs

- [GEN revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/api/codegen.md)
- [MAP revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/api/mapping.md)
- [API revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/api/csharp.md)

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
3. Run incremental two-pass tests with two schemas, alter one unrelated table and inspect the tracked steps. Verify generated UTF-8 bytes across directories and cultures. Compile an old consumer after a breaking rename to demonstrate the expected failure. Hand the generated symbol and byte-hash report to SQ-SCHEMA for independent comparison.

## Required behavior

| Feature | Decisive check |
| --- | --- |
| `generator` | Compile alias, composite key and schema drift consumers, diagnose collisions and unknown types |
| `aot` | No reflection fallback, trim and run typed degree 22 under desktop and guest |

## Exit

```sh
python3 eng/sqlite/verify.py --suite gen
```

Snapshot drift, invalid input and stale consumers fail precisely. Valid aliases and projections execute on both supported shared targets without reflection.
