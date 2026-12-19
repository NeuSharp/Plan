# SQ-WORKER · Exercise both Cloudflare bindings through the packaged AOT Worker

Design commit `7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc`

Start dependencies `SQ-BRIDGE, SQ-ORACLE`

Additional acceptance dependencies `SQ-D1, SQ-DO, SQ-TX, SQ-GEN, SQ-SELECT, SQ-PACKAGE, SQ-CONSUMER, SQ-DIFF`

## Inputs

- [CF revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/runtime/cloudflare.md)
- [TX revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/runtime/transactions.md)
- [GEN revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/api/codegen.md)
- [MAP revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/api/mapping.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [wrangler](../acceptance/wrangler.md).

## Exclusive writes in Kx

- `tests/sqlite/worker/`
- `tests/sqlite/wrangler/`
- `tests/Kx.Sqlite.Tests/Worker/`
- `eng/sqlite/suites/worker/`
- `tests/sqlite/surface/bindings/SQ-WORKER.json`
- `tests/sqlite/corpus/SQ-WORKER/`

## Implementation sequence

1. Set up the locked Worker, isolated local D1 binding, SQLite class migration and HTTP driver from the Wrangler protocol. Build via SharpFlare in Release using the actual candidate packages. Preserve a manifest mapping each route to a compiled C# delegate and corpus case.
2. Execute the shared corpus through C# query construction, both host matrices and all applicable transaction, session, cursor and precision cases. Use fresh state per shard, stable object IDs within cases and independent reads for persistence. Keep JS-only controls separate.
3. Run the negative controls for a broken route, skipped database, stale build, missing WASM, incorrect compatibility date and failed SQL. Ensure every server and child process stops and temporary state is removed on any outcome.

## Exit

```sh
python3 eng/sqlite/verify.py --suite wrangler
```

Both host reports have the same expected case keys as the ledger, actual HTTP outcomes and a matching AOT hash. No deployed credentials or remote mutations are needed.
