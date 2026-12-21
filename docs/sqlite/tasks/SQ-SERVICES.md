# SQ-SERVICES · Implement loader, formats, metadata and migration operations

Design commit `39af68a0a210f1db219cc61973c9b991b40e5bfa`

Start dependencies `SQ-MODEL`

Additional acceptance dependencies `SQ-PARSER, SQ-TX, SQ-GEN, SQ-DDL`

## Inputs

- [SERV revision 2](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/services.md)
- [MAP revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/api/mapping.md)
- [GEN revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/api/codegen.md)
- [DDL revision 2](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/sql/ddl.md)
- [NUKE revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/nuke.md)
- [VERIFY revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/local-verification.md)
- [QUAL revision 1](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/qualifications.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [oracle](../acceptance/oracle.md) and [consumer](../acceptance/consumer.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite/Services/`
- `tests/Kx.Sqlite.Tests/Services/`
- `tests/sqlite/surface/bindings/SQ-SERVICES.json`
- `tests/sqlite/corpus/SQ-SERVICES/`
- `eng/Kx.Build/Sqlite/Suites/services/`
- `eng/Kx.Build.Tests/Sqlite/services/`

## Local controls

From Plan print the frozen work for this packet. Apply the [local protocol](../acceptance/local.md) and stage `tests/sqlite/corpus/SQ-SERVICES/local-controls.json` in Kx. This read-only command verifies inputs. The Exit command separately tests the implementation.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-SERVICES
```

Compare row, bulk and batch error accounting, frozen versus live metadata and journal recovery. Verify exact counters, trigger effects and unchanged data after injected failures.

[services probe](../research/services-probe.md) · [edge hosts](../research/edge-hosts.md)

## Implementation sequence

1. Implement the metadata projection, diff and migration journal over schema snapshots and typed queries. Include script order, parent checks, applied hashes, rollback or recovery checkpoints and explicit destructive decisions.
2. Add import state, field mapping, duplicate, bulk and commit policies and typed export/format conversion. Require explicit partial commit mode for bounded D1 batches. Keep local connectivity out of the shared assembly.
3. Round-trip the SERV fixture in each lossless format and compare presentation goldens. Corrupt the second batch, interrupt a schema rebuild and edit an already applied script. Require exact stored/ignored/error counts and recovery status.
4. Reproduce [the CSV counters and frozen metadata](../research/services-probe.md), force a failed chunk after an earlier success and verify journal recovery. Compare parsed schema, generated tables and live metadata by identity after an ALTER.

Replay the SQ-PARSER mixed-result and control cases inside SQ-TX callbacks. Verify refusal of illegal control statements before dispatch and the transaction outcome of the failing command via a fresh connection. Repeat SQ-DDL rebuild interruptions with the migration journal enabled.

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
dotnet run --project eng/Kx.Build -- VerifySqlite --suite services
```

No loader can claim atomic success after a partial commit. Reapplied metadata matches the expected fingerprint and all format decisions are covered.
