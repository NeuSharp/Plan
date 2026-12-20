# SQ-BRIDGE · Qualify the SharpFlare and workerd interop boundary

Design commit `98f0b7876532362b132cc12b0acb64f40df80789`

Start dependencies `SQ-BUILD`

Additional acceptance dependencies `SQ-CI`

## Inputs

- [CF revision 4](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/runtime/cloudflare.md)
- [TX revision 3](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/runtime/transactions.md)
- [ARCH revision 4](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/contracts/architecture.md)
- [NUKE revision 1](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/contracts/nuke.md)
- [VERIFY revision 1](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/contracts/local-verification.md)
- [QUAL revision 1](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/contracts/qualifications.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [wrangler](../acceptance/wrangler.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite.Cloudflare/Bridge/`
- `src/Kx.Sqlite.Cloudflare/buildTransitive/`
- `tests/sqlite/bridge/`
- `tests/Kx.Sqlite.Tests/Bridge/`
- `tests/sqlite/surface/bindings/SQ-BRIDGE.json`
- `tests/sqlite/corpus/SQ-BRIDGE/`
- `eng/Kx.Build/Sqlite/Suites/bridge/`
- `eng/Kx.Build.Tests/Sqlite/bridge/`

## Local controls

From Plan print the frozen work for this packet. Apply the [local protocol](../acceptance/local.md) and stage `tests/sqlite/corpus/SQ-BRIDGE/local-controls.json` in Kx. This read-only command verifies inputs. The Exit command separately tests the implementation.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-BRIDGE
```

Implement BC01 through BC08 as direct controls. Reproduce the 81 raw cases, 41 transport cells and 52 HTTP shapes independently of the packaged guest.

[binding controls](../research/binding-controls.md) · [transport controls](../research/transport-controls.md) · [local costs](../research/local-costs.md) · [edge hosts](../research/edge-hosts.md)

## Implementation sequence

1. Implement the C# NUKE adapter in `eng/Kx.Build/Sqlite/Suites/bridge/`. Use the shared runner for process arguments and evidence. Add reusable Wrangler lifetime and HTTP helpers here for SQ-WORKER. Stage `tests/sqlite/bridge/Bridge.csproj.in` as `Bridge.csproj` outside Kx with its own pinned npm inputs, host lock and central package settings. Run the pinned experiment with the evaluated source references first. Provide SQ-PACKAGE with the same fixture for an isolated package-only run.
2. Inspect generated import and export names at build time. Package the versioned host module, C# generation logic and MSBuild targets. Never edit installed SDK files. Keep JavaScript limited to runtime interop and independent host controls. Add session, batch, raw ordinal rows and transaction callback imports. Normalize tagged cells and checked handles. Separate sync C# exports from promise-returning exports. Convert an escaping managed failure to a thrown JS error inside the correct transaction. Guarantee handle cleanup exactly once and prevent cross-request reuse.
3. Drive two object IDs and overlapping requests under local Wrangler. Verify nested callback rollback, dropped handles, cancelled calls and the integer versus REAL comparisons. Change an expected import signature to prove that incompatible glue fails closed.
4. Test a non-finite REAL on either side of the host serializer. Read back the maximum signed rowid by decimal text and prove unsafe metadata cannot overwrite it. Preserve failure evidence at the first lossy boundary.
5. In `eng/Kx.Build.Tests/Sqlite/bridge/` test host-lock selection, process startup failure, readiness timeout, cancellation and shutdown of owned children. Keep product assertions under `tests/Kx.Sqlite.Tests/Bridge/`. Require real C# callbacks under Wrangler for acceptance.

## Required behavior

| Feature | Decisive check |
| --- | --- |
| `transport` | Test 100 and 101 binds, safe integer edges, 3/2 and typeof, preserve full-range decimal text |
| `numeric` | Test infinity before JSON and a signed 64-bit maximum row ID, require exact recovery or an explicit precision error |

Replay [independent controls](../acceptance/vectors.json) `V-TRANSPORT`.

## Exit

```sh
dotnet run --project eng/Kx.Build -- VerifySqlite --suite bridge
```

The compiled guest exercises a D1 session and both managed object transaction callbacks. Missing imports fail before writes. Preserve the exact build, compatibility date and module hashes.
