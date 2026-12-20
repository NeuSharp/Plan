# SQ-PORTS · Define the portable Cloudflare database ports

Design commit `27e69111ccb108d48d5b69e37b7b8e5b9f190861`

Start dependencies `SQ-BUILD`

Additional acceptance dependencies `SQ-CI`

## Inputs

- [CF revision 5](https://github.com/NeuSharp/Design/blob/27e69111ccb108d48d5b69e37b7b8e5b9f190861/docs/sqlite/runtime/cloudflare.md)
- [ARCH revision 5](https://github.com/NeuSharp/Design/blob/27e69111ccb108d48d5b69e37b7b8e5b9f190861/docs/sqlite/contracts/architecture.md)
- [TX revision 3](https://github.com/NeuSharp/Design/blob/27e69111ccb108d48d5b69e37b7b8e5b9f190861/docs/sqlite/runtime/transactions.md)
- [NUKE revision 2](https://github.com/NeuSharp/Design/blob/27e69111ccb108d48d5b69e37b7b8e5b9f190861/docs/sqlite/contracts/nuke.md)
- [VERIFY revision 2](https://github.com/NeuSharp/Design/blob/27e69111ccb108d48d5b69e37b7b8e5b9f190861/docs/sqlite/contracts/local-verification.md)
- [QUAL revision 1](https://github.com/NeuSharp/Design/blob/27e69111ccb108d48d5b69e37b7b8e5b9f190861/docs/sqlite/contracts/qualifications.md)

Read the [execution rules](../README.md), [portable proof](../product-ci.md#portable-proof) and [consumer boundary](../acceptance/consumer.md). Follow CF's binding contracts. The later [bridge](SQ-BRIDGE.md) supplies the real host.

## Exclusive writes in Kx

- `src/Kx.Cloudflare.Abstractions/Bindings/`
- `tests/Kx.Sqlite.Tests/Ports/`
- `tests/sqlite/surface/bindings/SQ-PORTS.json`
- `tests/sqlite/corpus/SQ-PORTS/`
- `eng/Kx.Build/Sqlite/Suites/ports/`
- `eng/Kx.Build.Tests/Sqlite/ports/`

## Local controls

Use the [local protocol](../acceptance/local.md) with host `none`, comparison `SQ-PORTS` and null feature and policy. Keep test doubles and typed trace fixtures outside shipped assemblies. No upstream jOOQ row belongs to this packet.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-PORTS
```

## Implementation sequence

1. In `Kx.Cloudflare.Abstractions` declare the CF database ports and immutable payloads under `Bindings/`. Export BCL-only signatures on net10.0. Keep SQL plans, logical type conversion, exception mapping, host handles and interop attributes outside the package. Define named capabilities for session, session batch, ordinals and each transaction route and nesting pair. Unknown flags grant nothing. Pass cancellation to async operations. Keep sync cursor pulls synchronous.
2. Freeze an ordered public-symbol snapshot and two independent in-memory implementations in `tests/Kx.Sqlite.Tests/Ports/Doubles/`. Make those sources compilable with only the BCL and the abstraction. Keep MSTest and assertions in the parent directory. Hand off a sorted path and SHA-256 manifest for independent consumers. One records calls and returns scripted values. The other enforces lease states and emits the same results from independent state. Test both through the same compiled consumer with no provider switch. Inspect direct and transitive references and public signature types including generic arguments, base types, attributes and constraints. Inject a leaked SDK type, a reference back to SQL and a missing API in disposable copies. Assert each diagnostic. Never put test doubles or provider fallback behavior in the shipping contract.
3. Define fixture records under `tests/sqlite/corpus/SQ-PORTS/` with case ID, capability set, owner and lease IDs, ordered calls, ordinal labels and tagged cells, failure phase, submission/completion observations and final live-resource counts. Assign expected traces by hand before implementing the two doubles. Test the cases below. Export provider-independent inputs and expectations for SQ-BRIDGE, SQ-D1 and SQ-DO to replay. Each downstream owner records its own actual results in its own scope.
4. Add the `ports` adapter and runner self-tests in the designated NUKE directories. Reject duplicate case IDs, missing fault arms, unknown implementation labels, substituted provider evidence and a leaked lease. Run with the ordinary SDK. No SharpFlare installation, database, Node, Java or Worker is needed for these tests. Apply the [restricted discovery and restore rules](../product-ci.md#portable-source-policy) before launching NUKE. Do not wait for SQ-CORE, SQ-BRIDGE or an installed package. The final [package replay](SQ-PACKAGE.md) checks the snapshot against shipped artifacts.

## Required traces

| ID | Exercise | Required result |
| --- | --- | --- |
| P01 | Use `ID1Database` and `ID1Session` through `ID1Commands`. Bind 11, 27, 11 from a single prepared source. Repeat the same bound handle in a batch. | Distinct bound leases, original usable, ordered entries, one dispatch, one release per owned handle. Reject a statement from a second session before dispatch. |
| P02 | In `ID1Statement` supply a sliced byte array, mutate its source after bind and return two columns named x, a missing key, null and an empty blob. | Preserve the selected bytes, ordinal duplicates, key presence and physical tags. Keep absent, unsafe and valid counts distinct. |
| P03 | Read a null bookmark then an opaque one. Attempt overlap, expired owner, nested session and missing capability. | Preserve the exact bookmark. No operation escapes its owner. Only the database exposes session creation. Reject use after disposal with zero new dispatches. |
| P04 | Execute via `IDurableSqlStorage`. Interleave two `IDurableSqlCursor` test instances, exercise exhaustion, early disposal and a late fault. | Consume each forward-only sequence once. Check final counters at exhaustion and forbid a live cursor after callback return or suspension. |
| P05 | Use the scoped storage received by each synchronous and asynchronous transaction callback. Inject failure inside, a late callback and an unsupported nesting pair. | Preserve the result or original error. Reject async escape from sync, stale scope and cross-object reuse. No replay, leaked token or fabricated rollback claim. Actual rollback is tested on DO. |
| P06 | Cancel before dispatch, then fail after dispatch before completion. Dispose the wrapper twice. | Zero versus one dispatch. Preserve the distinct `CloudflareFailure` phase and unknown completion. Settle outstanding operations, release owned children once and never dispose the borrowed root. |

## Exit

```sh
dotnet run --project eng/Kx.Build -- VerifySqlite --suite ports
```

Hand off the API digest, fixture digest, both trace sets, negative diagnostics and release counts. Passing this suite unlocks the independent SDK adapter. SQL executor work also needs SQ-CORE. Every real-host claim remains pending until the corresponding source and package checks pass.
