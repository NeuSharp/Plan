# SQ-API · Generate C# signatures, overloads and step transitions

Design commit `d25ed734fc328f1e8df027eba347c15dc57ca8f6`

Start dependencies `SQ-CORE, SQ-SURFACE`

Additional acceptance dependencies `SQ-CI`

## Inputs

- [API revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/api/csharp.md)
- [SCOPE revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/surface/README.md)
- [ARCH revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/contracts/architecture.md)
- [MAP revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/api/mapping.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [surface](../acceptance/surface.md) and [consumer](../acceptance/consumer.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite/Api/`
- `eng/sqlite/degrees/`
- `tests/Kx.Sqlite.Tests/Api/`
- `eng/sqlite/suites/api/`
- `tests/sqlite/surface/bindings/SQ-API.json`
- `tests/sqlite/corpus/SQ-API/`

## Implementation sequence

1. From the reviewed member map emit deterministic partial Dsl and DslContext declarations, field/table abstractions, record and row degrees 1–22, custom delegates and the checked dynamic fallback. Keep family-specific implementations in their owners' partial files. Emit references to actual factory symbols, never exception-only stubs in an accepted surface. Compile incomplete family signatures in test-only contracts until their implementations are available. Never leave an unresolved production partial method.
2. Encode legal next steps from the resolved graph. Apply priority to competing scalar overloads, nullable lifts, cancellation-token suffixes and typed null forms. Route mutable query calls through the freeze seam. Keep the builder for a detached query separate from its execution owner.
3. Compile representative fixtures at both language versions, inspect bound CLR symbols and negative diagnostic spans. Generate twice and diff bytes. Give each downstream owner its degree templates, constraints and assembly identity.

## Required behavior

| Feature | Decisive check |
| --- | --- |
| `dsl` | Compile both forms of the user lookup, detached execution fails until attached |
| `steps` | Reject Fetch after unfinished Join and permit On then Where after the same Join |
| `degree` | Compile degrees 1,2,8,16,17,22 and a checked 23-field fallback |
| `overloads` | Assert Row(field,field) type, keep typed SQL null, reject ambiguous bare null and literal query parts |
| `dynamic` | AddConditions twice and freeze before mutation, compare equivalent fluent statement |

## Exit

```sh
python3 eng/sqlite/verify.py --suite api
```

The user lookup compiles against a contract fixture. Invalid Join-to-Fetch, wrong arity and a query part inferred as a literal are rejected. Actual dispatch is verified again at integrated acceptance.
