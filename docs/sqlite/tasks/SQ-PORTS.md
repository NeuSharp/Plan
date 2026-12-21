# SQ-PORTS · Define the portable Cloudflare database ports

Design commit `2fcb1e64213602c7bb4c759c9892acbbdc5a6be0`

Start dependencies `SQ-BUILD`

Additional acceptance dependencies `SQ-CI`

## Inputs

- [CF revision 6](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/runtime/cloudflare.md)
- [ARCH revision 6](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/architecture.md)
- [TX revision 4](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/runtime/transactions.md)
- [NUKE revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/nuke.md)
- [VERIFY revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/local-verification.md)
- [QUAL revision 1](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/qualifications.md)
- [UPGRADE revision 1](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/runtime/upgrades.md)

Read the [execution rules](../README.md), [portable proof](../product-ci.md#portable-proof) and [consumer boundary](../acceptance/consumer.md). Follow CF's binding contracts. The later [bridge](SQ-BRIDGE.md) supplies the real host.

## Exclusive writes in Kx

- `src/Kx.Cloudflare.Abstractions/Bindings/`
- `tests/Kx.Sqlite.Tests/Ports/`
- `tests/sqlite/surface/bindings/SQ-PORTS.json`
- `tests/sqlite/corpus/SQ-PORTS/`
- `eng/Kx.Build/Sqlite/Suites/ports/`
- `eng/Kx.Build.Tests/Sqlite/ports/`

## Local controls

Run the [`U03`](../acceptance/local.md#host-upgrade-evidence) baseline and fault controls. Reserve the replacement column for an actual host trial.

Use the [local protocol](../acceptance/local.md) with host `none`, comparison `SQ-PORTS` and null feature and policy. Keep test doubles and typed trace fixtures outside shipped assemblies. No upstream jOOQ row belongs to this packet.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-PORTS
```

## Implementation sequence

1. In `Kx.Cloudflare.Abstractions` declare the exact CF binding signatures, immutable payloads and failure evidence under `Bindings/`. Export BCL-only signatures on net10.0. Keep SQL plans, logical type conversion, exception mapping, host handles and interop attributes outside the package. Define named capabilities for session, session batch, ordinals and each transaction route and nesting pair. Unknown flags grant nothing. Pass cancellation to async operations. Keep sync cursor pulls synchronous.
2. Freeze an ordered public-symbol snapshot and two independent in-memory implementations in `tests/Kx.Sqlite.Tests/Ports/Doubles/`. Make those sources compilable with only the BCL and the abstraction. Keep MSTest and assertions in the parent directory. Hand off a sorted path and SHA-256 manifest for independent consumers. One records calls and returns scripted values. The other enforces lease states and emits the same results from independent state. Test both through the same compiled consumer with no provider switch. Inspect direct and transitive references and public signature types including generic arguments, base types, attributes and constraints. Inject a leaked SDK type, a reference back to SQL and a missing API in disposable copies. Assert each diagnostic. Never put test doubles or provider fallback behavior in the shipping contract.
3. Define fixture records under `tests/sqlite/corpus/SQ-PORTS/` with case ID, capability set, owner and lease IDs, ordered calls, ordinal labels and tagged cells, failure phase, submission/completion observations and final live-resource counts. Assign expected traces by hand before implementing the two doubles. Test the cases below. Export provider-independent inputs and expectations for SQ-BRIDGE, SQ-D1 and SQ-DO to replay. Each downstream owner records its own actual results in its own scope.
4. Add the `ports` adapter and runner self-tests in the designated NUKE directories. Reject duplicate case IDs, missing fault arms, unknown implementation labels, substituted provider evidence and a leaked lease. Run with the ordinary SDK. No SharpFlare installation, database, Node, Java or Worker is needed for these tests. Apply the [restricted discovery and restore rules](../product-ci.md#portable-source-policy) before launching NUKE. Do not wait for SQ-CORE, SQ-BRIDGE or an installed package. The final [package replay](SQ-PACKAGE.md) checks the snapshot against shipped artifacts.

## Required traces

| ID | Exercise | Required result |
| --- | --- | --- |
| P01 | Use `ID1Database` and `ID1Session` through `ID1Commands`. Bind X=11 and Y=27 from one source. Batch [X,Y,X]. | Distinct X/Y leases, original usable, one dispatch, three ordered entries, one release per owned handle. Reject mixed owners before dispatch. |
| P02 | Bind a sliced byte array and mutate its source. Use raw duplicate labels on both empty and populated rows. Use separate object batch rows with missing key, null and empty bytes. | Preserve exact bytes, ordinals, key presence and tags. Check Missing, Unsafe and Exact(0) metrics separately. Reject non-finite input, wrong tag and malformed row width. |
| P03 | Return null then an opaque bookmark. Attempt overlap, expired owner and disabled capability. Compile a negative consumer calling OpenSession on a session. | Preserve the exact bookmark. Only the database exposes creation. No later dispatch after disposal. SQ-D1 separately tests nested WithSession at the SQL layer. |
| P04 | Interleave two `IDurableSqlCursor` sequences at the port layer. Exercise exhaustion, early disposal and a late fault. | Consume each sequence once. Current is valid only on a row. Check counters only after exhaustion. Keep the SQL lease exclusive downstream. |
| P05 | Use the scoped `IDurableSqlStorage` for each callback. Inject an invalid `SyncExit`, null task, leaked cursor, late callback and unsupported nesting pair. | Verify callback count and original cause. Reject parent re-entry, async escape from sync, stale scope and cross-object reuse. Verify real rollback separately on DO. |
| P06 | Run all six variants below. Close the wrapper twice, including once while a dispatched task is outstanding. | Assert the failure phase, observation, original cause, index when known and cleanup order. Settle work before physical release. Never release the borrowed resource. |

Keep `P06` as the case ID and key its traces by `variant` and implementation. The doubles assert CF observations only. The downstream SQL adapters and SQ-TX verify the TX outcome column. Compare predeclared expectations with actual evidence before any normalization.

| Variant | Injection and CF expectation | SQL outcome |
| --- | --- | --- |
| a | Cancel first. Require the same token on OperationCanceledException and zero dispatches. Also reject a stale lease with Validate / NotSubmitted. | NotDispatched |
| b | Lose a submitted reply before confirmation. One dispatch, Receive / Unconfirmed. | Unknown |
| c | Fail decoding after confirmed D1 success. Decode / SuccessConfirmed. Preserve the first cause if cleanup also fails. | Committed |
| d | Fail a callback with verified host unwind or a confirmed atomic batch abort. Callback or Complete / RollbackConfirmed. | RolledBack |
| e | Complete an inner scope then fail cleanup before outer settlement. Dispose / ScopeCompleted. Abort the parent separately. | PendingParent at child completion |
| f | Opaque host error or failed abort after submission. Complete / FailureUnresolved. Preserve the original exception and cleanup failure separately. | Unknown |

Use independent success and failure arms. Repeat with cancellation **after** submission, including a confirmed reply. Require settlement and unchanged evidence, no mutation replay and zero outstanding leases. Report synthetic faults as injected even on a real binding.

## Exit

```sh
dotnet run --project eng/Kx.Build -- VerifySqlite --suite ports
```

Hand off the API digest, fixture digest, both trace sets, negative diagnostics and release counts. Passing this suite unlocks the independent SDK adapter. SQL executor work also needs SQ-CORE. Every real-host claim remains pending until the corresponding source and package checks pass.
