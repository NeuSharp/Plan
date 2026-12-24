# SharpFlare transport controls on local D1 and Durable Objects

On 2026-12-20 a disposable C# Worker compiled with SharpFlare.Sdk 0.2.1 and NetWasm 0.16.1 served the following HTTP requests under Wrangler 4.176.0, Miniflare 5.20261216.0, workerd 1.20261216.1 and compatibility date 2026-12-01. Both bindings reported local. The probe used macOS arm64, .NET SDK 11.0.101, Node 24.23.0 and npm 11.21.3. These are transport baselines for SQ-BRIDGE, SQ-D1, SQ-DO, SQ-MAPPING and SQ-WORKER. They do not establish packaged Kx behavior, streaming latency or cloud performance.

## Reproduce the matrix

1. Use the [disposable guest and local Wrangler setup](wrangler-probe.md) with [isolated state and loopback](../acceptance/wrangler.md#start-and-stop-a-run). Restore the locked `Probe.csproj` with target `net10.0-netwasm`, build Release and reuse its immutable Wasm for two fresh processes. This disposable experiment restored from the populated local NuGet cache using an empty offline source without network audit. Preserve the Kx restore policy in product verification. Use a fixed GET route per case, no SQL input. Route DO calls through a named stub to the same SQLite object within a run. On each backend create `t(id INTEGER PRIMARY KEY)` and insert consecutive keys 1 through 256 once with a recursive CTE.
2. For `all` run `SELECT id AS a FROM t ORDER BY id`. For `one` and `some` append LIMIT 1 and LIMIT 64. For `empty` use `SELECT id AS a FROM t WHERE id<0`. For `wide` project id through id+7 as a through h in order. For `text` and `blob` append a second projected SQL literal as b. Repeat the pair 吴! 256 times for 1,024 UTF-8 bytes per row or repeat hex 007F80FF 32 times for 128 bytes per row. Keep the same ordering. The three `limit1` variants append LIMIT 1 to the respective first-row query. These literals exercise output transport, including different SQL sizes. They do not measure BLOB binding throughput.
3. D1 prepares once per request. Compare `AllAsync().Results`, `RawJsonAsync(true)` parsed in a scoped JsonDocument and `FirstAsync()`. On DO compare `State.Storage.Sql.Exec(...).Rows` and `FirstOrDefault(...)`. Read objects by the expected physical keys. Validate the raw header and read by ordinal. Require each integer to equal its one-based row number plus its zero-based column offset. Compare every text value and every decoded byte, including length. Return only the validated count, integer sum, allocation delta and two thread IDs. Require 256/32896 for the full narrow, text and BLOB cases, 256/270336 for wide, 64/2080 for some, 0/0 for empty, 1/36 for a first wide row and 1/1 for other first rows.
4. Run the shape controls below and precheck each endpoint, then shuffle all 41 cases once per round with Python Random seeded by 5163 and 5164 respectively. Use a single persistent HTTP connection, four unmeasured rounds and 25 timed rounds per process. Validate every response. Measure from request submission to complete body receipt using the driver's monotonic clock. The 2,050 measurements include routing, SQL, bridge, decoding and verification. A first-row terminal measures the complete request returning one row. It cannot timestamp the first item inside a buffered response.
5. Immediately after constructing the SQL sample the managed thread ID and `GC.GetAllocatedBytesForCurrentThread()`. Sample again after checking the values and before formatting the response. In the DO case do this inside the object. The two thread IDs were both 1 in every timed request. At launch, consecutive allocations of byte arrays sized 2,048 and 65,536 increased the counter by 2,064 and 65,552. Require a working increasing counter, matched thread and uncontended requests before comparing this signal. It excludes JS and SQLite allocations, routing before the sample and returned-response formatting. It cannot establish peak memory or isolated per-library cost.

## Results

Each cell gives **median HTTP milliseconds / nearest-rank p95 milliseconds / median guest allocation delta in bytes** over 50 samples. A dash indicates a first-row-only control.

| Shape | D1 AllAsync | D1 RawJson | DO Exec | D1 FirstAsync | DO FirstOrDefault |
| --- | --- | --- | --- | --- | --- |
| empty | 1.24 / 2.37 / 1,310 | 1.19 / 1.79 / 620 | 1.19 / 2.05 / 948 | 1.21 / 1.88 / 604 | 1.26 / 2.02 / 948 |
| one | 1.27 / 1.93 / 2,051 | 1.16 / 2.03 / 708 | 1.26 / 1.94 / 1,305 | 1.23 / 2.20 / 875 | 1.26 / 2.04 / 1,281 |
| some | 1.35 / 1.96 / 12,763 | 1.26 / 2.21 / 1,770 | 1.27 / 2.23 / 12,401 | 1.22 / 1.74 / 795 | 1.29 / 2.24 / 11,857 |
| all | 1.37 / 2.24 / 47,444 | 1.33 / 2.36 / 5,540 | 1.42 / 2.29 / 47,082 | 1.42 / 2.09 / 795 | 1.39 / 2.27 / 47,058 |
| wide | 1.92 / 2.72 / 143,648 | 1.53 / 2.48 / 32,968 | 2.03 / 2.79 / 143,474 | 1.43 / 2.23 / 1,169 | 1.81 / 2.67 / 143,450 |
| text | 3.24 / 3.95 / 1,368,148 | 2.97 / 3.90 / 1,056,184 | 2.63 / 3.65 / 1,367,806 | 2.23 / 3.54 / 5,986 | 2.25 / 3.30 / 1,104,112 |
| blob | 4.91 / 6.34 / 1,187,684 | 4.64 / 5.70 / 627,144 | 1.93 / 2.74 / 289,022 | 2.00 / 3.01 / 4,257 | 1.74 / 2.74 / 252,278 |
| wide/limit1 | — | — | — | 1.25 / 2.07 / 1,169 | 1.28 / 2.07 / 1,891 |
| text/limit1 | — | — | — | 1.31 / 2.26 / 3,922 | 1.31 / 1.90 / 6,348 |
| blob/limit1 | — | — | — | 1.20 / 2.26 / 3,729 | 1.18 / 1.96 / 2,134 |

The measured Wasm SHA-256 was `78684c11da27e11b9b5675255cc2226f3c3f8cd1ac2345de096e1d74fd67fa14`. New builds record their own digest. The DO text case returned one value with FirstOrDefault while still allocating about 1.1 MB. Bounding that same query reduced the median counter to 6,348 bytes. D1 raw rows used much less managed allocation for wide projections than AllAsync. BLOB arrays remained expensive. Treat small timing differences as inconclusive. Keep the measurements as local comparisons without universal latency thresholds.

## Shape controls and implementation decisions

| Unbound SQL | Actual SharpFlare response and required check |
| --- | --- |
| `SELECT 1 AS x,2 AS x,NULL AS z` | D1 AllAsync and DO Exec kept x=2 only. DO ColumnNames still reported x,x,z. D1 raw preserved both values 1,2 and null. |
| Same projection with `WHERE 0` | D1 AllAsync had no row keys. DO ColumnNames and D1 raw retained all three labels. |
| `SELECT 3 AS [3],1 AS [1],42 AS [__proto__],7 AS [constructor]` | Object keys began 1,3 on both hosts. DO Exec lost the `__proto__` property even though the header contained it. D1 raw preserved all four values and SQL order. |
| `SELECT X'007F80FF' AS a,X'' AS b,NULL AS c,'AH+A/w==' AS d` | D1 supplied byte arrays and null. DO encoded a as the same base64 string as text d, b as empty text and c as null. Use verified column types or companion tags. Never guess BLOB by matching a string. |

Use the [pinned D1 bridge](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare.Sdk/runtime/sharpflare-host.mjs#L568-L598) and [DO conversion](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare.Sdk/runtime/sharpflare-host.mjs#L752-L774) as baselines. The guest must use D1 ordinal rows and the DO ordinal bridge for ambiguous shapes. For object-only batches require verified unique physical keys and a projection map. Reject unavailable lossless paths before dispatch. Compare the [independent direct controls](edge-hosts.md).

For first-row-only reads prove the order, offset, existing bounds and result semantics unchanged before applying a physical cap of one. A zero-or-one or exactly-one terminal must still detect two rows. Use a cap of two only when equally safe. Preserve an existing zero limit, compound semantics, volatile or throwing evaluation, ties and DML RETURNING effects. Add positive and negative cardinality controls for zero, one and two rows. Compare the same candidate before and after each change with identical data and checked results. Report logical and physical widths, managed deltas, crossing payload sizes, rows read where exposed and paired HTTP timings separately. The allocation counter cannot substitute for measuring bridge bytes. Rerun on both package-backed endpoints before claiming an improvement.
