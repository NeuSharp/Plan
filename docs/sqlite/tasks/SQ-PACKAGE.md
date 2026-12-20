# SQ-PACKAGE · Rehearse package consumption and asset selection

Design commit `98f0b7876532362b132cc12b0acb64f40df80789`

Start dependencies `SQ-BUILD`

Additional acceptance dependencies `SQ-SERVICES, SQ-D1, SQ-DO`

## Inputs

- [ARCH revision 4](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/contracts/architecture.md)
- [GEN revision 3](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/api/codegen.md)
- [CF revision 4](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/runtime/cloudflare.md)
- [LOCAL revision 3](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/runtime/local.md)
- [NUKE revision 1](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/contracts/nuke.md)
- [VERIFY revision 1](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/contracts/local-verification.md)
- [QUAL revision 1](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/contracts/qualifications.md)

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

## Local controls

From Plan print the frozen work for this packet. Apply the [local protocol](../acceptance/local.md) and stage `tests/sqlite/corpus/SQ-PACKAGE/local-controls.json` in Kx. This read-only command verifies inputs. The Exit command separately tests the implementation.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-PACKAGE
```

Produce four immutable package and symbol pairs once. Replace one file with a stale candidate in a failing fixture. Verify asset selection and independent install.

[Product CI](../product-ci.md)

## Implementation sequence

1. Begin with disposable archives shaped like the [four deliverables](../product-ci.md#build-one-candidate-set). Implement the kind-specific verifier and consumer staging in `eng/Kx.Build/Sqlite/Packaging/`. Add the C# `package` suite and its independent build-host tests. Reuse ordinary manifest checks through SQ-CI without changing Hello's release or historical consumer behavior.
2. Supply `.github/workflows/sqlite-pack.yml` as a read-only reusable workflow invoking the same NUKE suite. Coordinate its caller and package partition with SQ-CI. Coordinate project items with SQ-BUILD. Generate each package's README under `obj/rehearsal/` from the evaluated metadata and tested example. Verify repository, revision, MIT license, symbols, analyzer and bridge paths. Keep standalone documentation out of Kx.
3. On the integrated source after the acceptance dependencies arrive, run one clean Release rehearsal at a single version. Return one immutable artifact ID for the four package pairs and digest manifest. Require every consumer to verify the revision, file set and hashes before restoring. Keep rehearsal settings process-local. Never call release or publication targets.
4. Run each installation example below with only its declared direct packages from an external root. Use a fresh cache and assert observed results with nonzero exit on mismatch. Add a combined local and Cloudflare desktop consumer that resolves the same core assembly. Generate the temporary example projects from C#. For guest smoke, stage `tests/sqlite/bridge/Bridge.csproj.in` with package references replacing source references. Verify the actual SharpFlare bridge independently of the later SQ-WORKER application.
5. Test a corrupted hash and stale commit. Next produce separate internally consistent negative fixtures omitting the generator DLL, guest asset, bridge targets or tool native library and another resolving the wrong core version. Recalculate fixture hashes so the structural, compile, restore or execution check itself catches the fault. Keep them outside the candidate feed. Repeat the untouched controls.

### Independent examples

| File in `tests/consumers/` | Required operation |
| --- | --- |
| `Kx.Sqlite.cs` | Compile a generated typed lookup against the shop snapshot and both core targets. Render and verify SQL and ordered bindings without a provider. |
| `Kx.Sqlite.Local.cs` | Open a fresh in-memory database, execute a typed insert and read, then force a failed transaction and verify the count. |
| `Kx.Sqlite.Cloudflare.cs` | Exercise the desktop adapter with SharpFlare's desktop controls. Separately verify guest asset selection and the generated bridge through local D1 and DO requests. |
| `Kx.Sqlite.Tool.cs` | As a process driver invoke the locally restored command, export the shop snapshot, check bytes, force a stale check to fail and verify the original is unchanged. No tool assembly reference. |

## Exit

```sh
dotnet run --project eng/Kx.Build -- VerifySqlite --suite package
```

Require the four verified package pairs, private feed manifest, desktop restore graphs, installed tool output, guest bridge evidence and failure controls for the same revision. Feed those exact artifacts to downstream jobs. No registry write, tag or deployed Worker is involved.
