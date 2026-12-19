# SQ-SURFACE · Resolve every JVM declaration and legal fluent transition

Design commit `d25ed734fc328f1e8df027eba347c15dc57ca8f6`

Start dependencies `none`

Additional acceptance dependencies `SQ-CI`

## Inputs

- [SCOPE revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/surface/README.md)
- [API revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/api/csharp.md)
- [SERV revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/contracts/services.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [surface](../acceptance/surface.md).

## Exclusive writes in Kx

- `tests/sqlite/surface/inventory/`
- `tests/sqlite/surface/owners.json`
- `tests/sqlite/surface/resolver/`
- `tests/Kx.Sqlite.Tests/Surface/`
- `eng/sqlite/suites/surface/`
- `tests/sqlite/surface/bindings/SQ-SURFACE.json`
- `tests/sqlite/corpus/SQ-SURFACE/`

## Implementation sequence

1. Download and verify the two pinned jOOQ artifacts. Run the Design extractor with --details, join on full declaration keys and prove counts, hidden ancestry and direct support flags against the acceptance table. Store repeatable import rules and provenance. Keep binaries out of source control.
2. Resolve generic substitutions and override selection with a JDK compiler. Generate shortest legal prefixes and completions. Bind Java examples through actual compiler symbols, then map operation and result types to a single packet using the pinned feature ledger. Emit unresolved candidates explicitly.
3. Build inventory and closure modes. Verify the five IDs in the sample chain. Include compiler traces for deprecated aliases and reactive or Java-specific forms. Add negative controls for missing parent, changed generic bound, alias loop and unknown owner.

## Exit

```sh
python3 eng/sqlite/verify.py --suite surface --mode inventory
```

All 25,679 rows have one owner. A changed generic signature is detected even when its JVM descriptor is unchanged. Open implementation decisions are enumerated and fail closure.
