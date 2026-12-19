# SQ-PACKAGE · Rehearse package consumption and asset selection

Design commit `7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc`

Start dependencies `SQ-BUILD`

Additional acceptance dependencies `SQ-SERVICES, SQ-D1, SQ-DO`

## Inputs

- [ARCH revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/contracts/architecture.md)
- [GEN revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/api/codegen.md)
- [CF revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/runtime/cloudflare.md)
- [LOCAL revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/runtime/local.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [consumer](../acceptance/consumer.md) and [wrangler](../acceptance/wrangler.md).

## Exclusive writes in Kx

- `.github/workflows/sqlite-pack.yml`
- `.github/ci/sqlite-pack/`
- `tests/consumers/Kx.Sqlite.cs`
- `tests/consumers/Kx.Sqlite.Local.cs`
- `tests/consumers/Kx.Sqlite.Cloudflare.cs`
- `tests/consumers/Kx.Sqlite.Tool.cs`
- `eng/sqlite/package/`
- `tests/Kx.Sqlite.Tests/Package/`
- `eng/sqlite/suites/package/`
- `tests/sqlite/surface/bindings/SQ-PACKAGE.json`
- `tests/sqlite/corpus/SQ-PACKAGE/`

## Implementation sequence

1. Start with disposable fixture archives shaped like the [four packages](../product-ci.md#build-one-candidate-set). Implement the kind-specific verifier and consumer staging in `eng/sqlite/package/`, with workflow adapters under `.github/ci/sqlite-pack/`. Keep the existing Hello release and consumer checks. Own the reusable `sqlite-pack.yml` workflow. SQ-CI adds the caller in the same integration change.
2. Coordinate the project items with SQ-BUILD. For each candidate generate package-only README content in `obj/rehearsal/` from the evaluated description, version and corresponding tested example. Preserve the MIT license, repository identity and symbols. Validate the analyzer and bridge paths against the actual producer output. Avoid standalone documentation in Kx.
3. After the acceptance dependencies arrive, run one clean Release rehearsal at the [same version and commit](../product-ci.md#build-one-candidate-set). Publish the package and symbol hashes as a private CI artifact. Give all consumer jobs the same immutable artifact ID and digest manifest. Require every consumer to verify the files before restoring. Never publish to a registry.
4. Run each installation example below from a fresh staging root with only the declared direct packages. Use independent cache directories and assert observed results with nonzero exit on mismatch. Also build a combined local and Cloudflare desktop consumer. Verify both adapters resolve the same core assembly. Run the real SharpFlare package smoke with the bridge owner's minimal fixture. The full corpus runs later under SQ-WORKER.
5. Test a corrupted hash and a stale commit first. Then produce separate internally consistent negative fixtures that omit the generator DLL, guest asset, bridge targets or tool native library, and one that resolves the wrong core version. Recalculate fixture hashes so the structural, compile, restore or execution check itself must catch that fault. Keep them out of the candidate feed. Repeat the untouched controls.

### Independent examples

| File in `tests/consumers/` | Required operation |
| --- | --- |
| `Kx.Sqlite.cs` | Compile a generated typed lookup against the snapshot and both core targets. Render and verify SQL and ordered bindings without a provider. |
| `Kx.Sqlite.Local.cs` | Use the local package to open a fresh in-memory database, execute a typed insert and read, then force a failed transaction and verify the row count. |
| `Kx.Sqlite.Cloudflare.cs` | Exercise the desktop adapter against SharpFlare's desktop controls. In a separate guest build verify target selection and the generated bridge through real local D1 and DO requests. |
| `Kx.Sqlite.Tool.cs` | As a process driver invoke the locally restored command, export the shop snapshot, check its bytes, require a stale check to fail and verify the original is unchanged. No tool assembly reference. |

## Exit

```sh
python3 eng/sqlite/verify.py --suite package
```

Require the four verified package pairs, private feed manifest, consumer restore graphs, installed tool output, bridge evidence and failure controls for the same source revision. No registry write, tag or deployed Worker is involved.
