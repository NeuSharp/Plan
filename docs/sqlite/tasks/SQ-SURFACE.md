# SQ-SURFACE · Resolve every JVM declaration and legal fluent transition

Design commit `7bf0635d69f874d2d14e07ab4a8568dd630b81da`

Start dependencies `none`

Additional acceptance dependencies `SQ-CI`

## Inputs

- [SCOPE revision 2](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/surface/README.md)
- [API revision 2](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/api/csharp.md)
- [SERV revision 2](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/contracts/services.md)
- [NUKE revision 1](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/contracts/nuke.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [surface](../acceptance/surface.md).

## Exclusive writes in Kx

- `tests/sqlite/surface/inventory/`
- `tests/sqlite/surface/owners.json`
- `tests/sqlite/surface/resolver/`
- `tests/Kx.Sqlite.Tests/Surface/`
- `tests/sqlite/surface/bindings/SQ-SURFACE.json`
- `tests/sqlite/corpus/SQ-SURFACE/`
- `eng/Kx.Build/Sqlite/Suites/surface/`
- `eng/Kx.Build.Tests/Sqlite/surface/`

## Implementation sequence

1. Prepare the baseline in the pinned Plan and Design review environment. Verify three binary/source pairs, rebuild the three catalogs and export the 14 initial queues. Run the Design extractor with `--details` for each module. Freeze the machine-readable inputs, checksums and import provenance in `tests/sqlite/surface/inventory/`. Keep downloaded artifacts and temporary detail streams out of source control.
2. Implement the C# adapter in `eng/Kx.Build/Sqlite/Suites/surface/`. Use the shared NUKE runner to verify the frozen inputs and launch the JDK fixture with an isolated classpath. Match full declaration keys, detail fingerprints, hidden ancestry and direct support flags. Resolve generic substitutions and overrides through the compiler. Generate shortest legal prefixes and completions. Bind Java examples through actual symbols, assign each operation to one packet and emit unresolved candidates explicitly.
3. Register `--mode inventory` and `--mode closure` on `VerifySqlite --suite surface`. Inventory must run before product code exists. Closure joins final consumer evidence to the frozen keys and any additions. Verify the five sample IDs and include traces for deprecated aliases, reactive and Java-specific forms. In `eng/Kx.Build.Tests/Sqlite/surface/` mutate a parent, generic bound, alias chain and owner separately. Check that each trips its own assertion and that inventory evidence cannot satisfy closure.

## Exit

```sh
dotnet run --project eng/Kx.Build -- VerifySqlite --suite surface --mode inventory
```

All 31,732 baseline keys have one owner and every discovered additional spelling has a separately counted key. The 695 dialect examples each retain an edition, group and planned control. A changed generic signature is detected even when its JVM descriptor is unchanged. Open implementation decisions are enumerated and fail closure.
