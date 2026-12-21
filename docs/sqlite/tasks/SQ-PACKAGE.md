# SQ-PACKAGE · Rehearse package consumption and asset selection

Design commit `2fcb1e64213602c7bb4c759c9892acbbdc5a6be0`

Start dependencies `SQ-BUILD`

Additional acceptance dependencies `SQ-SERVICES, SQ-D1, SQ-DO`

## Inputs

- [ARCH revision 6](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/architecture.md)
- [GEN revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/api/codegen.md)
- [CF revision 6](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/runtime/cloudflare.md)
- [LOCAL revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/runtime/local.md)
- [NUKE revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/nuke.md)
- [VERIFY revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/local-verification.md)
- [QUAL revision 1](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/qualifications.md)
- [UPGRADE revision 1](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/runtime/upgrades.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [consumer](../acceptance/consumer.md) and [wrangler](../acceptance/wrangler.md).

## Exclusive writes in Kx

- `.github/workflows/sqlite-pack.yml`
- `tests/consumers/Kx.Sqlite.cs`
- `tests/consumers/Kx.Sqlite.Local.cs`
- `tests/consumers/Kx.Sqlite.Cloudflare.cs`
- `tests/consumers/Kx.Sqlite.Tool.cs`
- `tests/Kx.Sqlite.Tests/Package/`
- `tests/sqlite/surface/bindings/SQ-PACKAGE.json`
- `tests/sqlite/corpus/SQ-PACKAGE/`
- `eng/Kx.Build/Sqlite/Packaging/`
- `eng/Kx.Build/Sqlite/Suites/package/`
- `eng/Kx.Build.Tests/Sqlite/package/`
- `tests/consumers/Kx.Cloudflare.Abstractions.cs`
- `tests/consumers/Kx.Cloudflare.SharpFlare.cs`

## Local controls

Run the [`U07`](../acceptance/local.md#host-upgrade-evidence) baseline and fault controls. Reserve the replacement column for an actual host trial.

From Plan print the frozen work for this packet. Apply the [local protocol](../acceptance/local.md) and stage `tests/sqlite/corpus/SQ-PACKAGE/local-controls.json` in Kx. This read-only command verifies inputs. The Exit command separately tests the implementation.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-PACKAGE
```

Produce six immutable package and symbol pairs once. Replace one file with a stale candidate in a failing fixture. Verify asset selection and independent install.

[Product CI](../product-ci.md)

## Implementation sequence

1. Begin with disposable archives shaped like the [six deliverables](../product-ci.md#build-one-candidate-set). Implement the kind-specific verifier and consumer staging in `eng/Kx.Build/Sqlite/Packaging/`. Add the C# `package` suite and its independent build-host tests. Reuse ordinary manifest checks through SQ-CI without changing Hello's release or historical consumer behavior.
2. Supply `.github/workflows/sqlite-pack.yml` as a read-only reusable workflow invoking the same NUKE suite. Coordinate its caller and package partition with SQ-CI. Coordinate project items with SQ-BUILD. Generate each package's README under `obj/rehearsal/` from the evaluated metadata and tested example. Verify repository, revision, MIT license, symbols, analyzer and bridge paths. Keep standalone documentation out of Kx.
3. On the integrated source after the acceptance dependencies arrive, run one clean Release rehearsal at a single version. Return one immutable artifact ID for the six package pairs and digest manifest. Require every consumer to verify the revision, file set and hashes before restoring. Keep rehearsal settings process-local. Never call release or publication targets.
4. Run each installation example below from an external root. Reference only the named package, adding core directly where generation is required. For the tool use the manifest. Compile both core targets and use a net11.0 app for desktop execution. Verify the net10.0 portable assets it loaded. Targeting packs alone cannot count as a net10.0 runtime execution. Use a fresh cache and assert observed results with nonzero exit on mismatch. Combine Local and the SQL Cloudflare adapter on desktop with shared core and fake platform bindings. Verify one loaded assembly per shared identity. Reuse the same checks for the [portable proof](../product-ci.md#portable-proof), which independently stages only the five non-host pairs and never loads the provider. Generate the temporary example projects from C#. For guest smoke, stage `tests/sqlite/bridge/Bridge.csproj.in` under the SQ-BRIDGE `package` lock for this host. Reference the SharpFlare implementation package and resolve Abstractions transitively. Require exactly these two Kx runtime assets and no SQL product. Reject `source` or `source-sql` locks. Verify the actual SharpFlare bridge independently of the later SQ-WORKER application.
5. Test a corrupted hash and stale commit. Next produce separate internally consistent negative fixtures omitting the generator DLL, guest asset, bridge targets or tool native library and another resolving the wrong core or Abstractions version. Reject a dependency from the platform to a SQL package, an exposed provider signature or transitive SDK hook in either portable adapter, and a second copy of the bridge assets in the SQL adapter. Recalculate fixture hashes so the structural, compile, restore or execution check itself catches the fault. Keep them outside the candidate feed. Repeat the untouched controls.
6. Freeze public signatures per library target and compare Abstractions against SQ-PORTS’s reviewed snapshot. Replay its P01–P06 controls from the isolated package. Compare on SDK upgrades. Once a stable predecessor exists, enable `PackageValidationBaselineVersion` for libraries and run a previously compiled managed consumer without recompilation against the replacement assemblies. Report any incompatible change. Keep the first release's absence of a predecessor explicit.

### Independent examples

Before enabling an example, freeze its generated project inputs and reviewed restore graph per target and host in `tests/sqlite/corpus/SQ-PACKAGE/`. Apply the [staged lock and source rules](../product-ci.md#build-one-candidate-set). Copy only that example's source and declared inputs. For the portable D1 and DO examples copy the digest-checked sources from `tests/Kx.Sqlite.Tests/Ports/Doubles/`. These may depend only on the BCL and Abstractions. Reject test assembly references, MSTest and undeclared helper binaries. Keep the combined Local and Cloudflare check in its own root and lock so a successful combined install cannot hide an undeclared dependency in an individual example.

Expose the five non-host examples and portable packaging functions to SQ-CI without first running this packet's integrated exit. Keep the SharpFlare desktop example, provider-dependent fault controls and packaged bridge in the six-pair run. Desktop tests verify factory contracts and selected assets. Require the staged guest for real provider operations.

| File in `tests/consumers/` | Required operation |
| --- | --- |
| `Kx.Sqlite.cs` | Compile a generated typed lookup against the shop snapshot and both core targets. Render and verify SQL and ordered bindings without a provider. |
| `Kx.Sqlite.Local.cs` | Open a fresh in-memory database, execute a typed insert and read, then force a failed transaction and verify the count. |
| `Kx.Cloudflare.Abstractions.cs` | Implement test D1 and DO ports against this package alone. Verify positional rows and that disposing a borrowed wrapper never releases the caller's storage. |
| `Kx.Sqlite.Cloudflare.cs` | Reference core for generated tables and resolve Abstractions transitively. Supply fake bindings to both `CloudflareContexts` factories. Check ordered SQL and typed results with one core and one Abstractions instance. Use no SharpFlare package, guest SDK or JS. |
| `Kx.Cloudflare.SharpFlare.cs` | Exercise the two `SharpFlareBindings` factories with desktop provider controls. Assert the desktop asset and inert guest targets. In the separate package bridge fixture verify guest asset selection and actual local D1 and DO calls. |
| `Kx.Sqlite.Tool.cs` | As a process driver invoke the locally restored command, export the shop snapshot, check bytes, force a stale check to fail and verify the original is unchanged. No tool assembly reference. |

## Exit

```sh
dotnet run --project eng/Kx.Build -- VerifySqlite --suite package
```

Require the six verified package pairs, private feed manifest, desktop restore graphs, installed tool output, guest bridge evidence and failure controls for the same revision. Feed those exact artifacts to downstream jobs. No registry write, tag or deployed Worker is involved.
