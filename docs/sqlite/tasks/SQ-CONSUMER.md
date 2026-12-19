# SQ-CONSUMER · Qualify real consumers, schema drift and NativeAOT

Design commit `d25ed734fc328f1e8df027eba347c15dc57ca8f6`

Start dependencies `SQ-SCHEMA, SQ-API`

Additional acceptance dependencies `SQ-GEN, SQ-MAPPING, SQ-TX, SQ-PACKAGE`

## Inputs

- [API revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/api/csharp.md)
- [GEN revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/api/codegen.md)
- [MAP revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/api/mapping.md)
- [LOCAL revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/runtime/local.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [consumer](../acceptance/consumer.md).

## Exclusive writes in Kx

- `tests/sqlite/consumer/`
- `tests/sqlite/native/`
- `tests/Kx.Sqlite.Tests/Consumer/`
- `eng/sqlite/suites/consumer/`
- `tests/sqlite/surface/bindings/SQ-CONSUMER.json`
- `tests/sqlite/corpus/SQ-CONSUMER/`

## Implementation sequence

1. Implement the positive and negative compile fixtures and bind declarations to surface IDs. Compile on both TFMs and language versions from isolated package feeds. Check generator diagnostics, nullable projections, aliases, type changes and deterministic schema output.
2. Publish the separate NativeAOT consumer in Release on the actual host RID and run the executable outside the source tree. Check dynamic-code status, generated DTOs, ordered bindings, duplicate labels, BLOBs, savepoints and rollback. Compare against managed results on the same provider.
3. Fail missing native assets, new managed AOT warnings, reflection fallback, stale analyzer load or an accidental project reference. Run a bad-package control in a separate cache.

## Exit

```sh
python3 eng/sqlite/verify.py --suite consumer
```

Clean restore, compilation, expected compiler failures and native execution are all independently attested for the exact package hashes.
