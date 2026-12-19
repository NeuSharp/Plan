# SQ-SERVICES · Implement loader, formats, metadata and migration operations

Design commit `d25ed734fc328f1e8df027eba347c15dc57ca8f6`

Start dependencies `SQ-MODEL`

Additional acceptance dependencies `SQ-PARSER, SQ-TX, SQ-GEN, SQ-DDL`

## Inputs

- [SERV revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/contracts/services.md)
- [MAP revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/api/mapping.md)
- [GEN revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/api/codegen.md)
- [DDL revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/sql/ddl.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [oracle](../acceptance/oracle.md) and [consumer](../acceptance/consumer.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite/Services/`
- `tests/Kx.Sqlite.Tests/Services/`
- `eng/sqlite/suites/services/`
- `tests/sqlite/surface/bindings/SQ-SERVICES.json`
- `tests/sqlite/corpus/SQ-SERVICES/`

## Implementation sequence

1. Implement the metadata projection, diff and migration journal over schema snapshots and typed queries. Include script order, parent checks, applied hashes, rollback or recovery checkpoints and explicit destructive decisions.
2. Add import state, field mapping, duplicate, bulk and commit policies and typed export/format conversion. Require explicit partial commit mode for bounded D1 batches. Keep local connectivity out of the shared assembly.
3. Round-trip the SERV fixture in each lossless format and compare presentation goldens. Corrupt the second batch, interrupt a schema rebuild and edit an already applied script. Require exact stored/ignored/error counts and recovery status.

## Required behavior

| Feature | Decisive check |
| --- | --- |
| `loader` | Verify stored, ignored, failed and source line counts under rollback and explicit chunks |
| `formats` | Round-trip escaping, nulls, duplicate names and culture-invariant values, reject invalid input |
| `meta` | Recreate schema and compare fingerprint, detect edited migration and failed rebuild |

## Exit

```sh
python3 eng/sqlite/verify.py --suite services
```

No loader can claim atomic success after a partial commit. Reapplied metadata matches the expected fingerprint and all format decisions are covered.
