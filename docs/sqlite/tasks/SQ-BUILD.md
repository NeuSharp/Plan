# SQ-BUILD · Establish the Kx solution and restore boundaries

Design commit `f86d7d44d802ed1d065c278e46ec28f15628ce0d`

Start dependencies `none`

Additional acceptance dependencies `none`

## Inputs

- [ARCH revision 2](https://github.com/NeuSharp/Design/blob/f86d7d44d802ed1d065c278e46ec28f15628ce0d/docs/sqlite/contracts/architecture.md)
- [API revision 2](https://github.com/NeuSharp/Design/blob/f86d7d44d802ed1d065c278e46ec28f15628ce0d/docs/sqlite/api/csharp.md)
- [CF revision 2](https://github.com/NeuSharp/Design/blob/f86d7d44d802ed1d065c278e46ec28f15628ce0d/docs/sqlite/runtime/cloudflare.md)
- [GEN revision 2](https://github.com/NeuSharp/Design/blob/f86d7d44d802ed1d065c278e46ec28f15628ce0d/docs/sqlite/api/codegen.md)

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
- `eng/sqlite/suites/build/`
- `tests/sqlite/surface/bindings/SQ-BUILD.json`
- `tests/sqlite/corpus/SQ-BUILD/`
- `src/Kx.Sqlite.Cloudflare/packages.lock.json`

## Implementation sequence

1. Identify the [Kx base and discovery path](../product-ci.md#choose-the-integration-path) with SQ-CI. Add the five ARCH source projects and `tests/Kx.Sqlite.Tests/Kx.Sqlite.Tests.csproj` to `Kx.slnx` beside Hello. Use the existing SDK pin, analyzers, warnings as errors, nullable, central versions and lock policy. Generate XML documentation on **every** source project, including the generator. Kx enables IDE0005 on source and requires the documentation build. Keep consumer, native and Worker applications outside this solution.
2. Configure the following edges in the project files. Use `Microsoft.NET.Sdk` except where specified. On both multi-target libraries set `<TargetFramework />` **before** `<TargetFrameworks>` to clear the inherited desktop default. Set each candidate's `IsPackable` explicitly to false by default, even if inherited metadata enables it. Only the four deliverables opt in with `SqliteRehearsal=true`. Include the [pack inputs](../product-ci.md#build-one-candidate-set) in these projects. SQ-PACKAGE supplies the generated readmes at rehearsal time.
3. Add versionless package references with versions in `Directory.Packages.props`. Run `dotnet restore Kx.slnx --force-evaluate` once, inspect the entire lock diff and rerun in locked mode. Verify both host restores against the same six project locks. Use `packages.lock.json` for the NetWasm **library** with no host tools. Each application owner separately locks the actual host tools under its own fixture path. A changed SDK or lock selection needs fresh review.
4. Register the build cases below. Run the [baseline commands](../product-ci.md#bootstrap-and-test-discovery) without waiting on full CI. Supply the solution, evaluated graph and locks to the SQ-CI owner. Integrate project discovery in the same change. Use the initial runner for the packet exit. SQ-CI's own verdict waits on this packet.

### Project references and package pins

| Unit | Configuration |
| --- | --- |
| Generator | `netstandard2.0` with explicit `LangVersion=14.0` for modern syntax and nullable. Use `Microsoft.CodeAnalysis.CSharp` 5.12.0, `PrivateAssets=all`, matching the compiler line of SDK 11.0.101. No core dependency. |
| Core | `net10.0;net11.0`. Reference Generator with `OutputItemType=Analyzer`, `ReferenceOutputAssembly=false` and `PrivateAssets=all`. Pack its output DLL explicitly. No provider reference. |
| Local | `net11.0` with core and `Microsoft.Data.Sqlite` 11.0.1. Require SQLitePCLRaw 3.0.5 and SQLite 3.53.4 in the reviewed lock. |
| Cloudflare | `NetWasm.Sdk/0.16.1` library, `net10.0;net10.0-netwasm`, with core and `SharpFlare` 0.2.1. Include the bridge build files supplied by SQ-BRIDGE. |
| Tool | `net11.0` with `Microsoft.Data.Sqlite` 11.0.1 directly so SQ-SCHEMA can replay migrations before Local exists. Start as a non-packable class library. SQ-BUILD switches it to `OutputType=Exe`, `PackAsTool=true`, `ToolCommandName=kx-sqlite` and rehearsal packing in the same change as SQ-SCHEMA's `Program.cs`. |
| Tests | `net11.0`, non-packable executable with `EnableMSTestRunner=true`, MSTest 4.5.3 once, private Roslyn 5.12.0 for driver tests and direct references to all five projects. Reference Generator as a normal assembly here. Reuse inherited settings on a base that sets them. Set the assembly parallelization policy once in `Build/` and use independent test state. |

### Build controls

* Evaluate Release properties and references for each inner framework. Assert both core targets and both Cloudflare targets compile. Inspect `project.assets.json` and output files. The guest selects core net10.0 and SharpFlare `net10.0-netwasm1.0`. Reject a desktop substitute, provider leak or runtime compiler assembly.
* Build an isolated minimal SharpFlare app with central management. First require NU1008 on the SDK's implicit versioned reference. Then disable it and supply the explicit versionless reference from the [Worker setup](../acceptance/wrangler.md). This check needs neither a packaged bridge nor a running Worker.
* In separate disposable copies remove an analyzer project edge, restore with an altered central version against the old lock and omit the inherited framework reset. Require failures at graph validation, locked restore and target validation respectively. Repeat the untouched build.

## Exit

```sh
python3 eng/sqlite/verify.py --suite build
```

Retain the selected base, SDK, project edges, target and package identities, six lock hashes, smoke reports and the unchanged Hello results. Repeat the suite when the tool entry point or bridge assets land.
