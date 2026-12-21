# SQ-BRIDGE · Qualify the SharpFlare and workerd interop boundary

Design commit `2fcb1e64213602c7bb4c759c9892acbbdc5a6be0`

Start dependencies `SQ-PORTS`

Additional acceptance dependencies `SQ-CI`

## Inputs

- [CF revision 6](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/runtime/cloudflare.md)
- [TX revision 4](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/runtime/transactions.md)
- [ARCH revision 6](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/architecture.md)
- [NUKE revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/nuke.md)
- [VERIFY revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/local-verification.md)
- [QUAL revision 1](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/qualifications.md)
- [UPGRADE revision 1](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/runtime/upgrades.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [wrangler](../acceptance/wrangler.md).

## Exclusive writes in Kx

- `src/Kx.Cloudflare.SharpFlare/Bindings/`
- `src/Kx.Cloudflare.SharpFlare/Bridge/`
- `src/Kx.Cloudflare.SharpFlare/buildTransitive/`
- `tests/sqlite/bridge/`
- `tests/Kx.Sqlite.Tests/Bridge/`
- `tests/sqlite/surface/bindings/SQ-BRIDGE.json`
- `tests/sqlite/corpus/SQ-BRIDGE/`
- `eng/Kx.Build/Sqlite/Suites/bridge/`
- `eng/Kx.Build.Tests/Sqlite/bridge/`

## Local controls

Run the [`U04`](../acceptance/local.md#host-upgrade-evidence) baseline and fault controls. Reserve the replacement column for an actual host trial.

From Plan print the frozen work for this packet. Apply the [local protocol](../acceptance/local.md) and stage `tests/sqlite/corpus/SQ-BRIDGE/local-controls.json` in Kx. This read-only command verifies inputs. The Exit command separately tests the implementation.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-BRIDGE
```

Implement BC01 through BC08 as direct controls. Reproduce the 81 raw cases, 41 transport cells and 52 HTTP shapes independently of the packaged guest.

[binding controls](../research/binding-controls.md) · [transport controls](../research/transport-controls.md) · [local costs](../research/local-costs.md) · [edge hosts](../research/edge-hosts.md)

## Implementation sequence

1. Implement the [SQ-PORTS](SQ-PORTS.md) contracts in `Kx.Cloudflare.SharpFlare`. Reference the abstractions and SharpFlare only. Implement `SharpFlareBindings.D1(db)` and `SharpFlareBindings.DurableObject(State.Storage)` as request-scoped borrowed wrappers. Forward public SharpFlare prepare, bind, run, batch and storage operations wherever they preserve the required data. Never import a Kx.Sqlite assembly, interpret a query tree or issue helper SQL in this library.
2. Keep the private `kx.cf.sqlite.v1` ABI, checked handles, generated imports and exports and `buildTransitive/Kx.Cloudflare.SharpFlare.targets` here. Supply the missing session, session batch, ordinal row and transaction callback paths. Preserve tagged transport values and failure stage. Separate synchronous C# exports from promise-returning exports. Throw inside the host closure on managed failure and invalidate each token exactly once. Verify actual trimmed signatures, input shim structure and deterministic bridge generation. Reject changed or ambiguous inputs before dispatch. Never edit the installed SDK. On this pin hook only non-design-time NetWasm JsModule guests after `SharpFlareBuildWorker`. Require `SharpFlareRuntime=netwasm`, `NetWasmGuestFramework=true` and `_NetWasmWorkerKind=jsexport` plus the SDK outputs. The evaluated guest is a Library. Test skipped ordinary library, design-time and WASI paths and a required guest with no output.
3. Implement the C# NUKE adapter in `eng/Kx.Build/Sqlite/Suites/bridge/`. Use the shared process runner. Deliver the [three fixture modes and locks](../acceptance/wrangler.md#stage-the-bridge-fixture), npm pins, Wrangler supervisor and HTTP helpers to the downstream owners. Run the source fixture and the independent direct controls now. Hand the same guest to SQ-PACKAGE for package replay. The two platform projects must pass their bridge probes without the SQL product.
4. Replay [P01–P06](SQ-PORTS.md#required-traces) against real bindings under local Wrangler. Record CF observations, callback counts and lease traces without SQL outcome types. Retain duplicate labels on every DO Exec by pulling one native raw iterator. Keep SDK object rows as negative controls. Implement the [storage await](../acceptance/wrangler.md#compose-the-worker) and fixture-only failure decorators here. Overlap two requests and two object IDs. Test nested callback rollback, stale and cross-request tokens, lost replies, cancelled calls, disposal after exceptions and the integer versus REAL comparisons. Corrupt one import signature and one ABI marker in separate scratch runs. Verify build rejection before any host call. Test attempted early disposal during a bound batch and a delayed callback after scope invalidation. With a missing optional capability require a precise refusal on that route and keep a verified direct operation usable.
5. Test a non-finite REAL on either side of the host serializer. Read back the maximum signed rowid by decimal text and prove unsafe metadata cannot overwrite it. Preserve failure evidence at the first lossy boundary. Hand the tagged cells, disposal counters and failure transcripts to SQ-D1 and SQ-DO.
6. In `eng/Kx.Build.Tests/Sqlite/bridge/` test host-lock selection, process startup failure, readiness timeout, cancellation and shutdown of owned children. Keep managed assertions under `tests/Kx.Sqlite.Tests/Bridge/` free of SharpFlare references. Compile adapter-specific probes in the external bridge fixture. Require real C# callbacks under Wrangler for acceptance.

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

The compiled guest exercises a D1 session and both managed object transaction callbacks. Missing imports fail before writes. Preserve the exact build, compatibility date, ABI and module hashes. Repeat the [upgrade checks](../acceptance/wrangler.md#qualify-a-host-upgrade) when changing the SDK or bridge.
