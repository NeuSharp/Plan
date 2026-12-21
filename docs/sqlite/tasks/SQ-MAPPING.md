# SQ-MAPPING · Map results and implement record lifecycle operations

Design commit `2fcb1e64213602c7bb4c759c9892acbbdc5a6be0`

Start dependencies `SQ-API`

Additional acceptance dependencies `SQ-DML, SQ-LOCAL, SQ-MODEL`

## Inputs

- [MAP revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/api/mapping.md)
- [API revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/api/csharp.md)
- [TX revision 4](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/runtime/transactions.md)
- [NUKE revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/nuke.md)
- [VERIFY revision 3](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/local-verification.md)
- [QUAL revision 1](https://github.com/NeuSharp/Design/blob/2fcb1e64213602c7bb4c759c9892acbbdc5a6be0/docs/sqlite/contracts/qualifications.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [consumer](../acceptance/consumer.md) and [oracle](../acceptance/oracle.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite/Mapping/`
- `src/Kx.Sqlite/Records/`
- `tests/Kx.Sqlite.Tests/Mapping/`
- `tests/sqlite/surface/bindings/SQ-MAPPING.json`
- `tests/sqlite/corpus/SQ-MAPPING/`
- `eng/Kx.Build/Sqlite/Suites/mapping/`
- `eng/Kx.Build.Tests/Sqlite/mapping/`

## Local controls

From Plan print the frozen work for this packet. Apply the [local protocol](../acceptance/local.md) and stage `tests/sqlite/corpus/SQ-MAPPING/local-controls.json` in Kx. This read-only command verifies inputs. The Exit command separately tests the implementation.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-MAPPING
```

Cross-check every terminal on zero, one and two rows before trying a safe bound. Recover duplicate and special labels by ordinal and distinguish BLOB from identical text.

[transport controls](../research/transport-controls.md) · [binding controls](../research/binding-controls.md)

## Implementation sequence

1. Implement positional readers and generated mapper contracts for flat and nested shapes, nullable outer rows, independent typed projections and dynamic records. Separate mutable original values, touched flags, key state and conversion failures.
2. Provide terminal cardinality variants, grouping, maps, lazy and async disposal, client conversions, active records, store/refresh/delete and optimistic updates. Do not treat trigger-inclusive counts as matching multiple logical records.
3. Exercise duplicate labels, empty results, one NULL cell, excess rows, singular and duplicate keys, nested NULL versus empty list, stale versions and cancelled reads. Distinguish mapper failure inside an owned transaction from a failure after confirmed autocommit. Re-read effects using a separate handle.
4. Run the cursor, duplicate-name, missing row, converter, record lifecycle and optimistic conflict fixtures from the [consumer protocol](../acceptance/consumer.md). Check any failed mutation leaves original and changed fields in the promised state.

Replay SQ-MODEL guard traces on actual SQ-DML mutations. Replay SQ-SELECT shapes and SQ-DML inputs with real records and hand-written readers implementing the mapper contract. Inject the mapping failure under SQ-LOCAL primitives before SQ-TX repeats it through public callbacks. Use a buffered executor double for D1 delivery semantics and pass the same case to SQ-WORKER for actual D1 verification.

## Required behavior

| Feature | Decisive check |
| --- | --- |
| `fetch` | Assert zero, one, NULL value and excess-row outcomes with early close |
| `project` | Duplicate map keys fail, groups preserve order, constructor ordinal and nullability checked |
| `stream` | Check first two rows and early dispose, distinguish D1 buffered delivery from true streaming |
| `active` | Use original keys, track touched and modified fields, enforce stale update handling |
| `cardinality` | Prove no row differs from a row with one NULL, two equal rows still violate a single-row fetch |
| `changes` | Fail the second copy update on stale version, retain dirty state on failure and refresh original values only on success |

## Review inputs

Review keys · runtime 2650 · tooling 0 · manual 51 · SHA-256 `107cde6ab54c79bac524f540fe73113466fd2733469fa80c4470e2e71c60add8`

Use the [pinned review directory](../README.md#1-verify-the-starting-point) and reconcile this initial list with [surface closure](../acceptance/surface.md).

```sh
python3 "$review/eng/surface/queue_index.py" --packet SQ-MAPPING
```

Replay [state and error controls](../acceptance/edge-cases.md) `E-DUPLICATE-ALIASES, E-EMPTY-ALIASES`.

## Exit

```sh
dotnet run --project eng/Kx.Build -- VerifySqlite --suite mapping
```

Hand-authored generator-shaped readers agree with positional controls. Recheck generated consumers in SQ-GEN and SQ-CONSUMER. A missing key or ambiguous name cannot update an unintended row.
