# SQ-CONSUMER · Qualify real consumers, schema drift and NativeAOT

Design commit `98f0b7876532362b132cc12b0acb64f40df80789`

Start dependencies `SQ-SCHEMA, SQ-API`

Additional acceptance dependencies `SQ-GEN, SQ-MAPPING, SQ-TX, SQ-PACKAGE`

## Inputs

- [API revision 3](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/api/csharp.md)
- [GEN revision 3](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/api/codegen.md)
- [MAP revision 3](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/api/mapping.md)
- [LOCAL revision 3](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/runtime/local.md)
- [NUKE revision 1](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/contracts/nuke.md)
- [VERIFY revision 1](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/contracts/local-verification.md)
- [QUAL revision 1](https://github.com/NeuSharp/Design/blob/98f0b7876532362b132cc12b0acb64f40df80789/docs/sqlite/contracts/qualifications.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [consumer](../acceptance/consumer.md).

## Exclusive writes in Kx

- `tests/sqlite/consumer/`
- `tests/sqlite/native/`
- `tests/Kx.Sqlite.Tests/Consumer/`
- `tests/sqlite/surface/bindings/SQ-CONSUMER.json`
- `tests/sqlite/corpus/SQ-CONSUMER/`
- `eng/Kx.Build/Sqlite/Suites/consumer/`
- `eng/Kx.Build.Tests/Sqlite/consumer/`

## Local controls

From Plan print the frozen work for this packet. Apply the [local protocol](../acceptance/local.md) and stage `tests/sqlite/corpus/SQ-CONSUMER/local-controls.json` in Kx. This read-only command verifies inputs. The Exit command separately tests the implementation.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-CONSUMER
```

Execute NC controls with the candidate on each assigned target. Compare clean, no-change and drift builds, then force missing registration and rejected calls.

[command controls](../research/command-controls.md) · [native probe](../research/native-probe.md) · [call controls](../research/call-controls.md)

## Implementation sequence

1. Implement the NUKE suite adapter in `eng/Kx.Build/Sqlite/Suites/consumer/`. Use the shared C# runner to verify the producer bundle and stage the Compile, Managed and Native `.csproj.in` templates as projects only outside the checkout. Restore candidates from the isolated feed using the reviewed locks.
2. Bind positive and negative compile fixtures to surface IDs. Compile the positive witnesses on net10.0 and net11.0 with both C# 14 and 15. Check exact diagnostics on separate negative inputs. Verify nullable projections, aliases, type changes and deterministic schema output. Run the managed consumer and reconcile its observations with the named product tests in `tests/Kx.Sqlite.Tests/Consumer/`.
3. Publish the separate Native AOT consumer in Release on each required host RID and run the executable outside the source tree. Check dynamic-code status, generated DTOs, ordered bindings, duplicate labels, BLOBs, savepoints and rollback. Compare against managed results on the same provider and the independent expected values.
4. In `eng/Kx.Build.Tests/Sqlite/consumer/` exercise the adapter's rejection of stale inputs, missing evidence and incomplete compiler output. Fail missing native assets, new managed AOT warnings, reflection fallback, stale analyzer load or an accidental project reference. Run a bad-package control in a separate cache.

## Exit

```sh
dotnet run --project eng/Kx.Build -- VerifySqlite --suite consumer
```

Clean restore, compilation, expected compiler failures and native execution are all independently attested for the exact package hashes.
