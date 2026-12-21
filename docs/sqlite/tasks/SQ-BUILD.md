# SQ-BUILD · Establish the Kx solution and restore boundaries

Design commit `2fcb1e64213602c7bb4c759c9892acbbdc5a6be0`

Start dependencies `none`

Additional acceptance dependencies `none`

## Inputs

- [ARCH revision 6](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/architecture.md)
- [API revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/api/csharp.md)
- [CF revision 6](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/runtime/cloudflare.md)
- [GEN revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/api/codegen.md)
- [NUKE revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/nuke.md)
- [VERIFY revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/local-verification.md)
- [QUAL revision 1](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/qualifications.md)
- [UPGRADE revision 1](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/runtime/upgrades.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [consumer](../acceptance/consumer.md).

## Exclusive writes in Kx

- `Kx.slnx`
- `Directory.Build.props`
- `Directory.Packages.props`
- `global.json`
- `NuGet.config`
- `src/Kx.Sqlite/Kx.Sqlite.csproj`
- `src/Kx.Sqlite.Generator/Kx.Sqlite.Generator.csproj`
- `src/Kx.Sqlite.Local/Kx.Sqlite.Local.csproj`
- `src/Kx.Sqlite.Cloudflare/Kx.Sqlite.Cloudflare.csproj`
- `src/Kx.Sqlite.Tool/Kx.Sqlite.Tool.csproj`
- `tests/Kx.Sqlite.Tests/Kx.Sqlite.Tests.csproj`
- `src/Kx.Sqlite/packages.lock.json`
- `src/Kx.Sqlite.Generator/packages.lock.json`
- `src/Kx.Sqlite.Local/packages.lock.json`
- `src/Kx.Sqlite.Tool/packages.lock.json`
- `tests/Kx.Sqlite.Tests/packages.lock.json`
- `tests/Kx.Sqlite.Tests/Build/`
- `tests/sqlite/surface/bindings/SQ-BUILD.json`
- `tests/sqlite/corpus/SQ-BUILD/`
- `src/Kx.Sqlite.Cloudflare/packages.lock.json`
- `Directory.Build.targets`
- `eng/Kx.Build/Sqlite/Suites/build/`
- `eng/Kx.Build.Tests/Sqlite/build/`
- `src/Kx.Cloudflare.Abstractions/Kx.Cloudflare.Abstractions.csproj`
- `src/Kx.Cloudflare.Abstractions/packages.lock.json`
- `src/Kx.Cloudflare.SharpFlare/Kx.Cloudflare.SharpFlare.csproj`
- `src/Kx.Cloudflare.SharpFlare/packages.lock.json`

## Local controls

Run the [`U01`](../acceptance/local.md#host-upgrade-evidence) baseline and fault controls. Reserve the replacement column for an actual host trial.

From Plan print the frozen work for this packet. Apply the [local protocol](../acceptance/local.md) and stage `tests/sqlite/corpus/SQ-BUILD/local-controls.json` in Kx. This read-only command verifies inputs. The Exit command separately tests the implementation.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-BUILD
```

Compare cold and warm Release graphs and eight new lock inputs. Make a wrong-TFM reference and missing analyzer fail independently.

[Product CI](../product-ci.md)

## Implementation sequence

1. Start from the [reviewed Kx integration branch](../product-ci.md#integration-base-and-hooks) with SQ-CI. Capture a clean NUKE `Verify` baseline before adding projects. Add the seven ARCH source projects and `tests/Kx.Sqlite.Tests/Kx.Sqlite.Tests.csproj` to `Kx.slnx`. Preserve Hello and both build-host projects. Keep all [external fixture projects](../product-ci.md#project-discovery-and-selection) as templates outside the solution.
2. Compare the pinned Design `docs/sqlite/contracts/projects.tsv` with the evaluated references, target frameworks, candidate roles, portable subset and direct test references. Configure the edges below with `Microsoft.NET.Sdk` except where specified. The inherited `TargetFramework` is net11.0. On both multi-target libraries clear it with `<TargetFramework />` **before** setting `<TargetFrameworks>`. Retain XML documentation, warnings as errors, nullable and the existing analyzers. Put package versions in `Directory.Packages.props` and versionless references in project files. Leave the build host independent of product assemblies.
3. Override inherited `IsPackable=true` in the seven source projects. Keep them non-packable by default. Allow the six deliverables to opt in only under [rehearsal properties](../product-ci.md#build-one-candidate-set). Include the analyzer, bridge inputs and generated package README explicitly. Use the existing LICENSE item in `Directory.Build.targets`. SQ-PACKAGE produces README bytes in the intermediate directory when packing.
4. Run `dotnet restore Kx.slnx --force-evaluate` once for deliberate dependency edits, inspect the entire diff and repeat locked. Preserve existing build-host and Hello locks. Check the eight new `packages.lock.json` files on Linux x64 and macOS arm64. Each library has one lock. Keep host tools out of the library dependencies. Never import the provider SDK into central props, targets or the build host. Application owners supply separate host locks for staged apps. Include each intentional pin change with its affected locks. Record the reviewed Linux SDK image, targeting packs and implicit pack IDs, versions and hashes absent from NuGet locks in `tests/sqlite/corpus/SQ-BUILD/`. Give these to SQ-CI for [input preparation](../product-ci.md#portable-source-policy). Update the inventory with SQ-CONSUMER when the native RID is enabled.
5. Supply the evaluated graph, locks and smoke suite to SQ-CI. Use [bootstrap](../product-ci.md#bootstrap-and-test-discovery) before the new target exists. Implement the C# build adapter and its NUKE tests in the owned `build/` directories. Integrate the tracked projects together with SQ-CI's shared-test discovery, selection and first working `VerifySqlite` route so hooks can verify the whole staged snapshot. Run the packet exit before SQ-CI closes its own gate.

### Project references and package pins

| Unit | Configuration |
| --- | --- |
| Generator | `netstandard2.0` with `LangVersion=14.0` for modern syntax and nullable. Use `Microsoft.CodeAnalysis.CSharp` 5.12.0, `PrivateAssets=all`, matching the compiler line of SDK 11.0.101. No core dependency. Always non-packable. |
| Core | `net10.0;net11.0`. Reference Generator with `OutputItemType=Analyzer`, `ReferenceOutputAssembly=false` and `PrivateAssets=all`. Pack its output DLL explicitly. No provider reference. |
| Local | `net11.0` with core and `Microsoft.Data.Sqlite` 11.0.1. Require SQLitePCLRaw 3.0.5 and SQLite 3.53.4 in the reviewed lock. |
| Kx.Cloudflare.Abstractions | `net10.0` without product or provider dependencies. Supply SQ-PORTS with this standalone project. |
| Kx.Sqlite.Cloudflare | `net10.0` with only core and Abstractions. Keep D1 and DO execution policies here. No SDK imports, JS or host transport code. |
| Kx.Cloudflare.SharpFlare | `NetWasm.Sdk/0.16.1`, `net10.0;net10.0-netwasm`, Abstractions and `SharpFlare` 0.2.1. Include SQ-BRIDGE's companion assets and `buildTransitive/Kx.Cloudflare.SharpFlare.targets` in this package only. Exclude SQLite dependencies. |
| Tool | `net11.0` with `Microsoft.Data.Sqlite` 11.0.1 directly so SQ-SCHEMA can replay migrations before Local exists. Start as a non-packable class library. SQ-BUILD switches it to `OutputType=Exe`, `PackAsTool=true`, `ToolCommandName=kx-sqlite` and rehearsal packing in the same integration as SQ-SCHEMA's `Program.cs`. |
| Tests | Inherit net11.0, executable, non-packable, `EnableMSTestRunner` and the single MSTest 4.5.3 reference from `Directory.Build.props`. Add private Roslyn 5.12.0 for driver tests and exactly six direct references, the five `Kx.Sqlite*` projects and Abstractions. No reference to the SharpFlare implementation or provider. Use Generator as a normal assembly here. Set assembly parallelization policy once in `Build/` and use independent test state. |

### Build controls

* Evaluate Release properties and references for every inner target. Compile both core and both SharpFlare adapter targets explicitly. Inspect `project.assets.json` and output files. In the combined smoke guest require the net10.0 assets for core, SQL adapter and Abstractions plus the `net10.0-netwasm1.0` assets for the SharpFlare adapter and provider. Reject a desktop substitute for a guest asset, SQLite native bundle or runtime compiler assembly.
* Supply SQ-CI with the [portable graph](../product-ci.md#portable-proof) for an independent clean restore. Assert the six sources, shared tests and build host load no SharpFlare, NetWasm or .NET 12 asset. A dormant central `PackageVersion` may name the provider. Require zero evaluated dependency edges, SDK resolution attempts, imported targets, selected assets or compiler references to it. Inspect reference assemblies, including method signatures, base types, attributes and generic constraints, for undeclared host types. Test removal of the Abstractions edge and, in the full graph, adding either SQL package to the provider.
* Only in the full graph generate a minimal temporary SharpFlare app from the C# build adapter with central management. First require NU1008 on the implicit versioned reference. Then disable it and supply the explicit versionless reference from the [Worker setup](../acceptance/wrangler.md). Reference core, SQL adapter and SharpFlare implementation projects for the successful smoke. Verify the unique Abstractions asset resolves transitively. Freeze this app's own reviewed host locks under `tests/sqlite/corpus/SQ-BUILD/`. Build with locked inputs in an external root. No downstream template or running Worker is required.
* In separate disposable copies remove an analyzer edge, change a central version against the old lock and omit the inherited framework reset. Require failures at graph validation, locked restore and framework validation respectively. Repeat the untouched build.

## Exit

```sh
dotnet run --project eng/Kx.Build -- VerifySqlite --suite build
```

Keep the source revision, SDK, project edges, target and package identities, eight new lock hashes, build-host and Hello results and smoke evidence. Repeat this suite when the tool entry point or bridge assets land.
