# SQ-CORE · Implement the immutable query model and SQLite compiler

Design commit `39af68a0a210f1db219cc61973c9b991b40e5bfa`

Start dependencies `SQ-BUILD`

Additional acceptance dependencies `SQ-CI, SQ-SURFACE`

## Inputs

- [ARCH revision 6](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/architecture.md)
- [API revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/api/csharp.md)
- [LOCAL revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/runtime/local.md)
- [CF revision 6](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/runtime/cloudflare.md)
- [NUKE revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/nuke.md)
- [VERIFY revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/local-verification.md)
- [QUAL revision 1](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/qualifications.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [oracle](../acceptance/oracle.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite/Core/`
- `src/Kx.Sqlite/Rendering/`
- `tests/Kx.Sqlite.Tests/Core/`
- `tests/sqlite/surface/bindings/SQ-CORE.json`
- `tests/sqlite/corpus/SQ-CORE/`
- `eng/Kx.Build/Sqlite/Suites/core/`
- `eng/Kx.Build.Tests/Sqlite/core/`

## Local controls

From Plan print the frozen work for this packet. Apply the [local protocol](../acceptance/local.md) and stage `tests/sqlite/corpus/SQ-CORE/local-controls.json` in Kx. This read-only command verifies inputs. The Exit command separately tests the implementation.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-CORE
```

Exercise NC-INVALIDATE and compare the immutable AST path with a cache-disabled control. Enforce post-lowering byte, helper, slot and argument limits.

[command controls](../research/command-controls.md) · [local costs](../research/local-costs.md)

## Implementation sequence

1. Define node and executor interfaces, logical values, clause roles, output shape, errors, scoped contexts and command plans. Freeze arrays, records and mutable query lists. Expose registration seams for builders, rewriting and host parameter formatters. Own the partial `Dsl` and `DslContext` declarations within core. External executors use `Dsl.Using(IExecutor, …)` and their own factory methods. Publish the builder and result seams before upstream API emission.
2. Implement validation, symbol binding, collision-free aliases, frame push and restoration, expression precedence, deterministic parameter extraction and named, indexed and inline render paths. Enforce post-rewrite budgets and capability decisions before dispatch.
3. Use a counting executor to verify the architecture trace. Branch a mutable input and render concurrently. Throw from a visitor, mutate a captured blob, repeat named parameters, use quoted dots and reject an oversized second batch member. Attach then detach without leaking scope.
4. Replay [the rebinding probe](../research/services-probe.md) on distinct and shared objects. Freeze one invocation, rebind a second and verify isolation. Force statement reuse on an incompatible shape, lost lease and double close. Record prepare, dispatch and dispose counts.
5. Build both core targets with the ordinary SDK alone. Inspect project edges, public signatures and assembly references. Reject any dependency on a provider, either Cloudflare package, JS interop, NetWasm or a WASI SDK. Keep `SqlValue`, capabilities and `CommandPlan` independent of host value types. Feed the same tree to two counting executors with different marker policies. Verify deterministic SQL and bind order per policy with unchanged caller source. A deliberately leaked host type in a scratch build must fail the boundary check.

Publish the transaction strategy contract on `IExecutor` here. Cover lease and scope identity, begin, commit, rollback, savepoints, provider-owned sync and async callbacks, fixed batches and write certainty. Prove the contract with a counting executor and a hand-built `CommandPlan` fixture that SQ-LOCAL, SQ-D1 and SQ-DO can run before any query builder exists. SQ-TX composes the public transaction API over these primitives.

## Required behavior

| Feature | Decisive check |
| --- | --- |
| `tree` | Reuse a predicate in two branches, mutate the source list, verify each frozen SQL and bind sequence independently |
| `scope` | Self join two aliases named like CTEs, quote embedded double quote and dotted segments, reject ambiguous root |
| `render` | Emit alias only at declaration, restore scope after a visitor throws, compare formatted and unformatted tokens |
| `bind` | Repeat one parameter twice after lowering, reject incompatible declarations, keep literal question marks and apostrophes intact |
| `profile` | A second statement over budget fails the entire plan with zero provider dispatches |
| `rebinding` | Two distinct parameters called x yield 4,7,7 by name then 4,7,9 by position, shared identity stays shared |
| `statement` | Count prepares and releases across rebind, literal change, failed execution, scope exit and double disposal |

Replay [independent controls](../acceptance/vectors.json) `V-SCOPE, V-BIND`.

## Review inputs

Review keys · runtime 1664 · tooling 0 · manual 19 · SHA-256 `45da5472ec31ea7bd63a38e350e5c76174737f62d1024e0d04d6287e668ab340`

Use the [pinned review directory](../README.md#1-verify-the-starting-point) and reconcile this initial list with [surface closure](../acceptance/surface.md).

```sh
python3 "$review/eng/surface/queue_index.py" --packet SQ-CORE
```

Replay [state and error controls](../acceptance/edge-cases.md) `E-REPEAT-SLOTS`.

## Exit

```sh
dotnet run --project eng/Kx.Build -- VerifySqlite --suite core
```

All compiler vectors preserve logical binding order. Failed compilation produces no executor calls and a later render starts with clean state.
