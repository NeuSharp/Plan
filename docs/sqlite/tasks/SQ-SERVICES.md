# SQ-SERVICES · Implement loader, formats, metadata and migration operations

Design commit `7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc`

Start dependencies `SQ-MODEL`

Additional acceptance dependencies `SQ-PARSER, SQ-TX, SQ-GEN, SQ-DDL`

## Inputs

- [SERV revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/contracts/services.md)
- [MAP revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/api/mapping.md)
- [GEN revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/api/codegen.md)
- [DDL revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/sql/ddl.md)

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
4. Reproduce [the CSV counters and frozen metadata](../research/services-probe.md), force a failed chunk after an earlier success and verify journal recovery. Compare parsed schema, generated tables and live metadata by identity after an ALTER.

## Required behavior

| Feature | Decisive check |
| --- | --- |
| `loader` | Verify stored, ignored, failed and source line counts under rollback and explicit chunks |
| `formats` | Round-trip escaping, nulls, duplicate names and culture-invariant values, reject invalid input |
| `meta` | Recreate schema and compare fingerprint, detect edited migration and failed rebuild |
| `loadererrors` | Check 3/2/1/0 versus 3/2/1/1, error source ordinal and committed rows after a failed chunk |
| `introspection` | Add one column and prove two frozen and three current fields, then reject replacement with an incomplete snapshot |

## Review inputs

Review keys · runtime 2008 · tooling 0 · manual 34 · SHA-256 `2a7f33198f32ffeb454834eb1eca3633732091fddf6948e33b0a03eba3c6f840`

Use the [pinned review directory](../README.md#1-verify-the-starting-point) and reconcile this initial list with [surface closure](../acceptance/surface.md).

```sh
python3 "$review/eng/surface/queue_index.py" --packet SQ-SERVICES
```

## Exit

```sh
python3 eng/sqlite/verify.py --suite services
```

No loader can claim atomic success after a partial commit. Reapplied metadata matches the expected fingerprint and all format decisions are covered.
