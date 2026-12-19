# SQ-BRIDGE · Qualify the SharpFlare and workerd interop boundary

Design commit `7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc`

Start dependencies `SQ-BUILD`

Additional acceptance dependencies `SQ-CI`

## Inputs

- [CF revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/runtime/cloudflare.md)
- [TX revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/runtime/transactions.md)
- [ARCH revision 2](https://github.com/NeuSharp/Design/blob/7fd14c982aa2fb998a07da0b0d7a527cd7cbd0dc/docs/sqlite/contracts/architecture.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [wrangler](../acceptance/wrangler.md).

## Exclusive writes in Kx

- `src/Kx.Sqlite.Cloudflare/Bridge/`
- `src/Kx.Sqlite.Cloudflare/buildTransitive/`
- `tests/sqlite/bridge/`
- `tests/Kx.Sqlite.Tests/Bridge/`
- `eng/sqlite/suites/bridge/`
- `tests/sqlite/surface/bindings/SQ-BRIDGE.json`
- `tests/sqlite/corpus/SQ-BRIDGE/`

## Implementation sequence

1. Reproduce the pinned bridge experiment using a disposable Worker and the central package settings. Inspect generated import/export names at build time. Supply versioned companion glue via package assets without editing the installed SDK or sharing object handles between requests.
2. Add session, batch, raw ordinal rows and transaction callback imports. Normalize tagged cells and checked handles. Separate sync C# exports from promise-returning exports. Convert an escaping managed failure to a thrown JS error inside the correct transaction. Guarantee handle cleanup exactly once.
3. Drive two object IDs and overlapping requests under local Wrangler. Verify nested callback rollback, dropped handles, cancelled calls and the integer versus REAL comparisons. Change an expected import signature to prove that incompatible glue fails closed.
4. Test a non-finite REAL on either side of the host serializer. Read back the maximum signed rowid by decimal text and prove unsafe metadata cannot overwrite it. Preserve failure evidence at the first lossy boundary.

## Required behavior

| Feature | Decisive check |
| --- | --- |
| `transport` | Test 100 and 101 binds, safe integer edges, 3/2 and typeof, preserve full-range decimal text |
| `numeric` | Test infinity before JSON and a signed 64-bit maximum row ID, require exact recovery or an explicit precision error |

Replay [independent controls](../acceptance/vectors.json) `V-TRANSPORT`.

## Exit

```sh
python3 eng/sqlite/verify.py --suite bridge
```

Both D1 session and object transaction paths execute through managed callbacks. Missing imports fail before writes. Preserve the exact build, compatibility date and script hashes.
