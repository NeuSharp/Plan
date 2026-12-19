# SQ-PACKAGE · Rehearse package consumption and asset selection

Design commit `d25ed734fc328f1e8df027eba347c15dc57ca8f6`

Start dependencies `SQ-BUILD`

Additional acceptance dependencies `SQ-SERVICES, SQ-D1, SQ-DO`

## Inputs

- [ARCH revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/contracts/architecture.md)
- [GEN revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/api/codegen.md)
- [CF revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/runtime/cloudflare.md)
- [LOCAL revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/runtime/local.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [consumer](../acceptance/consumer.md) and [wrangler](../acceptance/wrangler.md).

## Exclusive writes in Kx

- `.github/workflows/sqlite-pack.yml`
- `.github/ci/sqlite-pack/`
- `README.md`
- `tests/consumers/Kx.Sqlite.cs`
- `tests/consumers/Kx.Sqlite.Local.cs`
- `tests/consumers/Kx.Sqlite.Cloudflare.cs`
- `tests/consumers/Kx.Sqlite.Tool.cs`
- `eng/sqlite/package/`
- `src/Kx.Sqlite/README.md`
- `src/Kx.Sqlite.Local/README.md`
- `src/Kx.Sqlite.Cloudflare/README.md`
- `src/Kx.Sqlite.Tool/README.md`
- `tests/Kx.Sqlite.Tests/Package/`
- `eng/sqlite/suites/package/`
- `tests/sqlite/surface/bindings/SQ-PACKAGE.json`
- `tests/sqlite/corpus/SQ-PACKAGE/`

## Implementation sequence

1. Implement the SQLite-specific rehearsal alongside the unchanged Hello release workflow per product-ci.md. Require exact package identity, repository commit, license, readme, dependency ranges, analyzer path, guest assets and symbols for each package kind. Keep the existing Hello checks.
2. Create a local feed containing all related packages from one build. Pin the matching core version in dependent projects, compile consumers from the feed and install the CLI tool locally. Exercise the Worker-specific build assets from the package and the standalone migration snapshot command.
3. Verify a clean cache with no project references, then omit the generator, bridge or native dependency in independent negative fixtures. Check tag routing in rehearsal mode only. Provide the candidate digests to consumer jobs.

## Exit

```sh
python3 eng/sqlite/verify.py --suite package
```

Each package is verified independently and as part of the stack. The guest does not load desktop binaries. No release or registry write occurs.
