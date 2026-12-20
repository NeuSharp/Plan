# SQ-BUILD · Establish the Kx solution and restore boundaries

Design commit `98f0b7876532362b132cc12b0acb64f40df80789`

Start dependencies `none`

Additional acceptance dependencies `none`

## Inputs

- [ARCH revision 4](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/contracts/architecture.md)
- [API revision 3](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/api/csharp.md)
- [CF revision 4](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/runtime/cloudflare.md)
- [GEN revision 3](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/api/codegen.md)
- [NUKE revision 1](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/contracts/nuke.md)
- [VERIFY revision 1](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/contracts/local-verification.md)
- [QUAL revision 1](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/contracts/qualifications.md)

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

## Local controls

From Plan print the frozen work for this packet. Apply the [local protocol](../acceptance/local.md) and stage `tests/sqlite/corpus/SQ-BUILD/local-controls.json` in Kx. This read-only command verifies inputs. The Exit command separately tests the implementation.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-BUILD
```

Compare cold and warm Release graphs and six new lock inputs. Make a wrong-TFM reference and missing analyzer fail independently.

[Product CI](../product-ci.md)

## Implementation sequence

1. Start from the [reviewed Kx integration branch](../product-ci.md#integration-base-and-hooks) with SQ-CI. Capture a clean NUKE `Verify` baseline before adding projects. Add the five ARCH source projects and `tests/Kx.Sqlite.Tests/Kx.Sqlite.Tests.csproj` to `Kx.slnx`. Preserve Hello and both build-host projects. Keep all [external fixture projects](../product-ci.md#project-discovery-and-selection) as templates outside the solution.
2. Configure the edges below with `Microsoft.NET.Sdk` except where specified. The inherited `TargetFramework` is net11.0. On both multi-target libraries clear it with `<TargetFramework />` **before** setting `<TargetFrameworks>`. Retain XML documentation, warnings as errors, nullable and the existing analyzers. Put package versions in `Directory.Packages.props` and versionless references in project files. Leave the build host independent of product assemblies.
3. Override inherited `IsPackable=true` in the five source projects. Keep them non-packable by default. Allow the four deliverables to opt in only under [rehearsal properties](../product-ci.md#build-one-candidate-set). Include the analyzer, bridge inputs and generated package README explicitly. Use the existing LICENSE item in `Directory.Build.targets`. SQ-PACKAGE produces README bytes in the intermediate directory when packing.
4. Run `dotnet restore Kx.slnx --force-evaluate` once for deliberate dependency edits, inspect the entire diff and repeat locked. Preserve existing build-host and Hello locks. Check the six new `packages.lock.json` files on Linux x64 and macOS arm64. The Cloudflare library uses a single lock without host tools. Application owners supply separate host locks for staged apps. Include each intentional pin change with its affected locks.
5. Supply the evaluated graph, locks and smoke suite to SQ-CI. Use [bootstrap](../product-ci.md#bootstrap-and-test-discovery) before the new target exists. Implement the C# build adapter and its NUKE tests in the owned `build/` directories. Integrate the tracked projects together with SQ-CI's shared-test discovery, selection and first working `VerifySqlite` route so hooks can verify the whole staged snapshot. Run the packet exit before SQ-CI closes its own gate.

### Project references and package pins

| Unit | Configuration |
| --- | --- |
| Generator | `netstandard2.0` with `LangVersion=14.0` for modern syntax and nullable. Use `Microsoft.CodeAnalysis.CSharp` 5.12.0, `PrivateAssets=all`, matching the compiler line of SDK 11.0.101. No core dependency. Always non-packable. |
| Core | `net10.0;net11.0`. Reference Generator with `OutputItemType=Analyzer`, `ReferenceOutputAssembly=false` and `PrivateAssets=all`. Pack its output DLL explicitly. No provider reference. |
| Local | `net11.0` with core and `Microsoft.Data.Sqlite` 11.0.1. Require SQLitePCLRaw 3.0.5 and SQLite 3.53.4 in the reviewed lock. |
| Cloudflare | `NetWasm.Sdk/0.16.1` library, `net10.0;net10.0-netwasm`, core and `SharpFlare` 0.2.1. Include the bridge build files supplied by SQ-BRIDGE. |
| Tool | `net11.0` with `Microsoft.Data.Sqlite` 11.0.1 directly so SQ-SCHEMA can replay migrations before Local exists. Start as a non-packable class library. SQ-BUILD switches it to `OutputType=Exe`, `PackAsTool=true`, `ToolCommandName=kx-sqlite` and rehearsal packing in the same integration as SQ-SCHEMA's `Program.cs`. |
| Tests | Inherit net11.0, executable, non-packable, `EnableMSTestRunner` and the single MSTest 4.5.3 reference from `Directory.Build.props`. Add private Roslyn 5.12.0 for driver tests and direct references to all five projects. Use Generator as a normal assembly here. Set assembly parallelization policy once in `Build/` and use independent test state. |

### Build controls

* Evaluate Release properties and references for every inner target. Compile both core and both Cloudflare targets explicitly. Inspect `project.assets.json` and output files. The guest selects core net10.0 and SharpFlare `net10.0-netwasm1.0`. Reject a desktop substitute, provider leak or runtime compiler assembly.
* Generate a minimal temporary SharpFlare app from the C# build adapter with central management. First require NU1008 on the implicit versioned reference. Then disable it and supply the explicit versionless reference from the [Worker setup](../acceptance/wrangler.md). This check needs neither downstream templates nor a running Worker.
* In separate disposable copies remove an analyzer edge, change a central version against the old lock and omit the inherited framework reset. Require failures at graph validation, locked restore and framework validation respectively. Repeat the untouched build.

## Exit

```sh
dotnet run --project eng/Kx.Build -- VerifySqlite --suite build
```

Keep the source revision, SDK, project edges, target and package identities, six new lock hashes, build-host and Hello results and smoke evidence. Repeat this suite when the tool entry point or bridge assets land.
