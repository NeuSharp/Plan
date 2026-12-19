# SQ-CORE · Implement the immutable query model and SQLite compiler

Design commit `d25ed734fc328f1e8df027eba347c15dc57ca8f6`

Start dependencies `SQ-BUILD`

Additional acceptance dependencies `SQ-CI, SQ-SURFACE`

## Inputs

- [ARCH revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/contracts/architecture.md)
- [API revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/api/csharp.md)
- [LOCAL revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/runtime/local.md)
- [CF revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/runtime/cloudflare.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [oracle](../acceptance/oracle.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite/Core/`
- `src/Kx.Sqlite/Rendering/`
- `tests/Kx.Sqlite.Tests/Core/`
- `eng/sqlite/suites/core/`
- `tests/sqlite/surface/bindings/SQ-CORE.json`
- `tests/sqlite/corpus/SQ-CORE/`

## Implementation sequence

1. Define node and executor interfaces, logical values, clause roles, output shape, errors, scoped contexts and command plans. Freeze arrays, records and mutable query lists. Expose registration seams for builders, rewriting and host parameter formatters. Own the minimal partial Dsl and DslContext shells for providers to extend. Publish the builder and result seams before upstream API emission.
2. Implement validation, symbol binding, collision-free aliases, frame push and restoration, expression precedence, deterministic parameter extraction and named, indexed and inline render paths. Enforce post-rewrite budgets and capability decisions before dispatch.
3. Use a counting executor to verify the architecture trace. Branch a mutable input and render concurrently. Throw from a visitor, mutate a captured blob, repeat named parameters, use quoted dots and reject an oversized second batch member. Attach then detach without leaking scope.

## Required behavior

| Feature | Decisive check |
| --- | --- |
| `tree` | Reuse a predicate in two branches, mutate the source list, verify each frozen SQL and bind sequence independently |
| `scope` | Self join two aliases named like CTEs, quote embedded double quote and dotted segments, reject ambiguous root |
| `render` | Emit alias only at declaration, restore scope after a visitor throws, compare formatted and unformatted tokens |
| `bind` | Repeat one parameter twice after lowering, reject conflicting values, keep literal question marks and apostrophes intact |
| `profile` | A second statement over budget fails the entire plan with zero provider dispatches |

Replay [independent controls](../acceptance/vectors.json) `V-SCOPE, V-BIND`.

## Exit

```sh
python3 eng/sqlite/verify.py --suite core
```

All compiler vectors preserve logical binding order. Failed compilation produces no executor calls and a later render starts with clean state.
