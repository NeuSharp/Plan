# SQ-ORACLE · Establish independent Java and SQLite expected outcomes

Design commit `7bf0635d69f874d2d14e07ab4a8568dd630b81da`

Start dependencies `none`

Additional acceptance dependencies `SQ-CI, SQ-SURFACE`

## Inputs

- [SCOPE revision 2](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/surface/README.md)
- [QUERY revision 2](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/sql/queries.md)
- [EXPR revision 2](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/sql/expressions.md)
- [DML revision 2](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/sql/mutations.md)
- [TX revision 2](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/runtime/transactions.md)
- [NUKE revision 1](https://github.com/NeuSharp/Design/blob/7bf0635d69f874d2d14e07ab4a8568dd630b81da/docs/sqlite/contracts/nuke.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [oracle](../acceptance/oracle.md).

## Exclusive writes in Kx

- `tests/sqlite/oracle/`
- `tests/sqlite/corpus/reference/`
- `tests/Kx.Sqlite.Tests/Oracle/`
- `tests/sqlite/surface/bindings/SQ-ORACLE.json`
- `tests/sqlite/corpus/SQ-ORACLE/`
- `eng/Kx.Build/Sqlite/Suites/oracle/`
- `eng/Kx.Build.Tests/Sqlite/oracle/`

## Implementation sequence

1. Implement the `oracle` adapter in `eng/Kx.Build/Sqlite/Suites/oracle/`. Use the NUKE runner to verify JDK and Maven pins and invoke the Java fixture and direct SQLite control independently. Reproduce both returning profiles. Give every positive, negative and divergence a stable ID. Seed two fresh databases and record indexed SQL, values and type metadata for each path. Keep this reference suite runnable without Kx product assemblies.
2. Import the 37 single-result and [32 multi-step controls](../acceptance/edge-cases.md) by ID. Preserve errors, transaction state, labels, storage classes and post-state per step. Replay the [services fixture](../research/services-probe.md) and create independent witnesses for every manual translation including missing or rejected Java forms. Add explicit assertions for the wrong last row, unsupported locks, commercial transform error and both nullable seek directions. Freeze profiles and outcomes before comparing product output.
3. Implement normalization, seed reset, catalog inspection and deterministic checksums in C#. Place comparator and process-failure tests under `eng/Kx.Build.Tests/Sqlite/oracle/`. Swap binds, remove one duplicate, change a committed row and truncate a trace after a successful process exit. Require the intended rejection in each case. Run the controls twice and hand the verified reference bundle to SQ-DIFF via the common runner.

## Exit

```sh
dotnet run --project eng/Kx.Build -- VerifySqlite --suite oracle
```

Reference checks reproduce all recorded observations including failures. No expected result is derived from Kx output.
