# SQ-API · Generate C# signatures, overloads and step transitions

Design commit `2fcb1e64213602c7bb4c759c9892acbbdc5a6be0`

Start dependencies `SQ-CORE, SQ-SURFACE`

Additional acceptance dependencies `SQ-CI`

## Inputs

- [API revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/api/csharp.md)
- [SCOPE revision 2](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/surface/README.md)
- [ARCH revision 6](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/architecture.md)
- [MAP revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/api/mapping.md)
- [NUKE revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/nuke.md)
- [VERIFY revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/local-verification.md)
- [QUAL revision 1](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/qualifications.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [surface](../acceptance/surface.md) and [consumer](../acceptance/consumer.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite/Api/`
- `tests/Kx.Sqlite.Tests/Api/`
- `tests/sqlite/surface/bindings/SQ-API.json`
- `tests/sqlite/corpus/SQ-API/`
- `eng/Kx.Build/Sqlite/Degrees/`
- `eng/Kx.Build/Sqlite/Suites/api/`
- `eng/Kx.Build.Tests/Sqlite/api/`

## Local controls

From Plan print the frozen work for this packet. Apply the [local protocol](../acceptance/local.md) and stage `tests/sqlite/corpus/SQ-API/local-controls.json` in Kx. This read-only command verifies inputs. The Exit command separately tests the implementation.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-API
```

Compile the 105 call groups and receiver variants. Pin scalar versus field and named versus unnamed array inference. Reject accidental query-part capture.

[call controls](../research/call-controls.md)

## Implementation sequence

1. Implement the C# degree emitter under `eng/Kx.Build/Sqlite/Degrees/`. From the reviewed member map emit deterministic partial Dsl and DslContext declarations, field/table abstractions, record and row degrees 1–22, custom delegates and the checked dynamic fallback. Keep family-specific implementations in their owners' partial files. Emit references to actual factory symbols, never exception-only stubs in an accepted surface. Compile incomplete family signatures in test-only contracts until their implementations are available. Never leave an unresolved production partial method.
2. Encode legal next steps from the resolved graph. Apply priority to competing scalar overloads, nullable lifts, cancellation-token suffixes and typed null forms. Route mutable query calls through the freeze seam. Keep the builder for a detached query separate from its execution owner.
3. Wire `eng/Kx.Build/Sqlite/Suites/api/` to the shared runner. Verify generated output in two private directories and compare bytes with the tracked API files. Verification must leave sources untouched. Exercise missing declarations, wrong degree and stale output in `eng/Kx.Build.Tests/Sqlite/api/`. Compile representative fixtures in the shared SQLite tests at both language versions, inspect bound CLR symbols and negative diagnostic spans. Give each downstream owner its degree templates, constraints and assembly identity.
4. Use the [consumer matrix](../acceptance/consumer.md) to compile a witness for each resolved signature and legal next step. Use test-only type contracts for later families in this early check. Repeat against the actual packages in SQ-CONSUMER and SQ-ACCEPT. Exercise covariant operands, ambiguous fetchValue and anonymous NULL. Assert the precise symbol or diagnostic before adding an overload.

Compile missing-family declarations only in an isolated Roslyn compilation with a distinct assembly name. Keep them outside all shared compile globs, packages and consumer references. Mark those witnesses `contract-only` and record the expected shipping symbol and assembly for each. Exercise attachment and freezing now through SQ-CORE test nodes. Require the real fluent paths in SQ-SELECT and SQ-CONSUMER. A same-named test extension that captures a packaged call must fail the symbol check.

## Required behavior

| Feature | Decisive check |
| --- | --- |
| `dsl` | Compile both forms of the user lookup, detached execution fails until attached |
| `steps` | Reject Fetch after unfinished Join and permit On then Where after the same Join |
| `degree` | Compile degrees 1,2,8,16,17,22 and a checked 23-field fallback |
| `overloads` | Assert Row(field,field) type, keep typed SQL null, reject ambiguous bare null and literal query parts |
| `dynamic` | AddConditions twice and freeze before mutation, compare equivalent fluent statement |
| `continuation` | Resolve declared and substituted signatures through typed steps and reject fetch before required ON |

## Review inputs

Review keys · runtime 2750 · tooling 0 · manual 21 · SHA-256 `cb7d108985de52599b745bd0ccd2ebd2d738386e8838f42853c3954530f1ae53`

Use the [pinned review directory](../README.md#1-verify-the-starting-point) and reconcile this initial list with [surface closure](../acceptance/surface.md).

```sh
python3 "$review/eng/surface/queue_index.py" --packet SQ-API
```

## Exit

```sh
dotnet run --project eng/Kx.Build -- VerifySqlite --suite api
```

The user lookup compiles against a contract fixture. Invalid Join-to-Fetch, wrong arity and a query part inferred as a literal are rejected. Actual dispatch is verified again at integrated acceptance.
