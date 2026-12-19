# SQ-BUILD · Establish the Kx solution and restore boundaries

Design commit `d25ed734fc328f1e8df027eba347c15dc57ca8f6`

Start dependencies `none`

Additional acceptance dependencies `none`

## Inputs

- [ARCH revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/contracts/architecture.md)
- [API revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/api/csharp.md)
- [CF revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/runtime/cloudflare.md)
- [GEN revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/api/codegen.md)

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
- `src/Kx.Sqlite.Cloudflare/packages.lock.json`
- `src/Kx.Sqlite.Tool/packages.lock.json`
- `tests/Kx.Sqlite.Tests/packages.lock.json`
- `src/Kx.Sqlite.Cloudflare/packages.linux-x64.lock.json`
- `src/Kx.Sqlite.Cloudflare/packages.osx-arm64.lock.json`
- `tests/Kx.Sqlite.Tests/Build/`
- `eng/sqlite/suites/build/`
- `tests/sqlite/surface/bindings/SQ-BUILD.json`
- `tests/sqlite/corpus/SQ-BUILD/`

## Implementation sequence

1. Read the pinned Kx sources, fetch the current base and record differences in SDK, CPM, product registry and release scripts. Leave Hello build and package behavior intact. Add the five projects from ARCH and an MSTest project to Kx.slnx. Include a build-only reference to the analyzer. Keep guest applications out of the normal desktop solution build. Land the registry classification in the same integration change as SQ-CI. Start the tool as a non-packable class library. Its project owner switches OutputType, PackAsTool and ToolCommandName when the SQ-SCHEMA entry point lands.
2. Clear inherited TargetFramework where multi-targeting. Pin Microsoft.Data.Sqlite 11.0.1, SharpFlare 0.2.1 and NetWasm.Sdk 0.16.1, preserve MSTest 4.5.3. Pin Roslyn compatible with the oldest consumer compiler, privately. Set exact ProjectReferences and package asset paths. Run force-evaluate once per host, review then lock. Own the lock files beside these project files.
3. Add a compile-only smoke fixture per TFM. Inspect project.assets.json for asset selection and transitive native/provider leaks. Prove conflicting implicit SharpFlare versions fail and a centrally pinned reference succeeds. Establish the build suite using the documented baseline commands before the CI wrapper exists. The CI owner supplies the runner skeleton immediately. Direct baseline commands are sufficient to hand over the first build inputs.

## Exit

```sh
python3 eng/sqlite/verify.py --suite build
```

Clean restore, format, Release build and tests succeed. The inspected core has no provider dependency and the Worker dependency graph has no local provider or Roslyn runtime.
