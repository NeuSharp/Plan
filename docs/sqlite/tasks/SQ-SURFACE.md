# SQ-SURFACE · Resolve every JVM declaration and legal fluent transition

Design commit `2fcb1e64213602c7bb4c759c9892acbbdc5a6be0`

Start dependencies `none`

Additional acceptance dependencies `SQ-CI`

## Inputs

- [SCOPE revision 2](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/surface/README.md)
- [API revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/api/csharp.md)
- [SERV revision 2](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/services.md)
- [NUKE revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/nuke.md)
- [VERIFY revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/local-verification.md)
- [QUAL revision 1](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/qualifications.md)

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

## Local controls

From Plan print the frozen work for this packet. Apply the [local protocol](../acceptance/local.md) and stage `tests/sqlite/corpus/SQ-SURFACE/local-controls.json` in Kx. This read-only command verifies inputs. The Exit command separately tests the implementation.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-SURFACE
```

Rebuild the 14 projection queues. Preserve all 35 shadowed declarations and 92 overlap winners, and account for 695 guide contexts separately.

[call controls](../research/call-controls.md)

## Implementation sequence

1. Prepare the baseline in the pinned Plan and Design review environment. Verify three binary/source pairs, rebuild the three catalogs and export the 14 initial queues. Run the Design extractor with `--details` for each module. Freeze the machine-readable inputs, checksums and import provenance in `tests/sqlite/surface/inventory/`. Keep downloaded artifacts and temporary detail streams out of source control.
2. Implement the C# adapter in `eng/Kx.Build/Sqlite/Suites/surface/`. Use the shared NUKE runner to verify the frozen inputs and launch the JDK fixture with an isolated classpath. Match full declaration keys, detail fingerprints, hidden ancestry and direct support flags. Resolve generic substitutions and overrides through the compiler. Generate shortest legal prefixes and completions. Bind Java examples through actual symbols, assign each operation to one packet and emit unresolved candidates explicitly.
3. Register `--mode inventory` and `--mode closure` on `VerifySqlite --suite surface`. Inventory must run before product code exists. Closure joins final consumer evidence to the frozen keys and any additions. Verify the five sample IDs and include traces for deprecated aliases, reactive and Java-specific forms. In `eng/Kx.Build.Tests/Sqlite/surface/` mutate a parent, generic bound, alias chain and owner separately. Check that each trips its own assertion and that inventory evidence cannot satisfy closure.

Keep the initial exit in inventory mode. In closure reject `contract-only` witnesses, fixture-defined lookalikes and symbols bound to the wrong assembly. Test this by replacing an otherwise valid consumer observation with a synthetic contract witness for the same declaration. This mutation test runs without an SQ-API build.

## Exit

```sh
dotnet run --project eng/Kx.Build -- VerifySqlite --suite surface --mode inventory
```

All 31,732 baseline keys have one owner and every discovered additional spelling has a separately counted key. The 695 dialect examples each retain an edition, group and planned control. A changed generic signature is detected even when its JVM descriptor is unchanged. Open implementation decisions are enumerated and fail closure.
