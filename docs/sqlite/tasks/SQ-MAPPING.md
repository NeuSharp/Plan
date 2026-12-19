# SQ-MAPPING · Map results and implement record lifecycle operations

Design commit `d25ed734fc328f1e8df027eba347c15dc57ca8f6`

Start dependencies `SQ-API`

Additional acceptance dependencies `SQ-DML, SQ-LOCAL, SQ-MODEL`

## Inputs

- [MAP revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/api/mapping.md)
- [API revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/api/csharp.md)
- [TX revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/runtime/transactions.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [consumer](../acceptance/consumer.md) and [oracle](../acceptance/oracle.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite/Mapping/`
- `src/Kx.Sqlite/Records/`
- `tests/Kx.Sqlite.Tests/Mapping/`
- `eng/sqlite/suites/mapping/`
- `tests/sqlite/surface/bindings/SQ-MAPPING.json`
- `tests/sqlite/corpus/SQ-MAPPING/`

## Implementation sequence

1. Implement positional readers and generated mapper contracts for flat and nested shapes, nullable outer rows, independent typed projections and dynamic records. Separate mutable original values, touched flags, key state and conversion failures.
2. Provide terminal cardinality variants, grouping, maps, lazy and async disposal, client conversions, active records, store/refresh/delete and optimistic updates. Do not treat trigger-inclusive counts as matching multiple logical records.
3. Exercise duplicate labels, empty results, one NULL cell, excess rows, singular and duplicate keys, nested NULL versus empty list, stale versions and cancelled reads. Assert mapping failures affect only the active transaction.

## Required behavior

| Feature | Decisive check |
| --- | --- |
| `fetch` | Assert zero, one, NULL value and excess-row outcomes with early close |
| `project` | Duplicate map keys fail, groups preserve order, constructor ordinal and nullability checked |
| `stream` | Check first two rows and early dispose, distinguish D1 buffered delivery from true streaming |
| `active` | Use original keys, track touched and modified fields, enforce stale update handling |

## Exit

```sh
python3 eng/sqlite/verify.py --suite mapping
```

Hand-authored generator-shaped readers agree with positional controls. Recheck generated consumers in SQ-GEN and SQ-CONSUMER. A missing key or ambiguous name cannot update an unintended row.
