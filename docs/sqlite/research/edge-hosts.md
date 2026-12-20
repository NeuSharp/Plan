# Worker controls for all 32 state and error scenarios

Use the [host observations](edge-hosts.json) together with the [SQLite source cases](../acceptance/edge-cases.json). Both are inputs to SQ-ORACLE, SQ-BRIDGE, SQ-TX, SQ-WORKER and the corresponding feature owners. The [source checker](../acceptance/edge-cases.md) fixes native behavior including SQLite extended error numbers and transaction state. This page fixes the local Worker replay and its differences. Require an implementation decision for each source step on each profile. Never fill in a missing host result with the native result.

On 2026-12-20 the direct JS controls ran twice with independent persistence directories on macOS arm64, Node 24.23.0, npm 11.21.3, Wrangler 4.176.0, Miniflare 5.20261216.0, workerd 1.20261216.1, compatibility date 2026-12-01. Each run covered **42 D1 variants and 38 DO variants**. Each had a separate HTTP request to recheck the final query. Ordered observations agreed across both runs after removing per-error internal reference IDs. These measurements cover direct local bindings. The packaged C# guest, adapters and generated code still require the [Wrangler acceptance run](../acceptance/wrangler.md). No Cloudflare account or deployed resource is needed.

## Read the evidence

The JSON file pins the source by SHA-256. Join by case ID. Index each host's `steps` array from 1 in the same order as the source case. These 117 positions per host describe the primary `run` variant. Only the separate controls actually send transaction-control SQL. Execute each distinct control from `controls` once per raw binding and require rejection by the host's transaction API restriction. In the Kx path require `CapabilityUnavailable` with zero SQL dispatches for all 35 occurrences per host. No Worker exposes the native per-step `inTransaction` flag.

| Step label | D1 | DO | Observation or required handling |
| --- | ---: | ---: | --- |
| `ordinal` | 18 | 28 | Run the statement via the ordinal path, including intentional constraint errors. |
| `typed` | 5 | 5 | Apply the exact transport described below, then compare by ordinal. |
| `batch` | 10 | 0 | A successful fixed D1 batch returned object rows. Compare each result with its own known projection. |
| `callback` | 0 | 19 | A synchronous DO transaction retained the statement result or caught error in the returned trace. |
| `readback` | 22 | 22 | Reissue the final SELECT in a new read-only request. For the other ten single-step cases repeat the same query there too. |
| `reject-control` | 35 | 35 | All 11 distinct control strings were denied on each binding. Test the host's legal operation separately. |
| `failed-batch` | 20 | 0 | Submitted to a failed D1 batch. The binding exposes a batch error. Do not assign individual execution results or claim the entire submitted prefix ran. |
| `unavailable` | 7 | 0 | An independent read or continuation inside a failed transaction is impossible on this route. Test rejection, plus the legal variants below. |
| `lost-response` | 0 | 8 | No callback trace survived the host error. Inspect the outer error and next request. A pre-failure control on another fixture cannot recover the lost response. |

Under `traces`, run **every named variant** from a separate seed. `got` contains observable results from the execution request, indexed by one-based step string, or the outer host error. `read` is the fresh request. `fk` is a further fresh request checking both sides of a deferred constraint. `sent` lists physical entries in a D1 batch in order. Numeric entries reference source steps. Strings name the helper operations below. Capture `got.batch` as the ordered results arrays or one error. In DO traces `outer`, `middle` and `inner` record callback exits. `threw-sentinel` means the probe threw an identifiable client exception *inside* the callback and caught only that exception immediately outside. SQL and host errors take a different path.

## Construct the direct fixtures

1. Follow the [local startup and teardown protocol](../acceptance/wrangler.md#start-and-stop-a-run) in a separate host-only Worker. Use `wrangler dev --local`, loopback, temporary state, D1 binding `DB` and `OBJECTS` with `WorkerObject` migrated via `new_sqlite_classes`. Check the local mode of both bindings. Use only compiled case IDs in requests. Validate the corpus digest before embedding cases. Do not embed the expected responses in the query code.
2. First run the 11 raw control denials on an empty D1 database and a dedicated DO. Then iterate cases in source order, then variants in file order. For D1, before each variant drop `child`, `c`, `p`, `log`, `t` in that order with `IF EXISTS`. Serialize writes and readbacks per D1 shard. For DO, seed a fresh object named by run, case and variant through a separate request so that failing the next request cannot roll back the seed. Execute the source fixture in order except for the delayed second seed statement of E-UPSERT-ID.
3. For D1 use `prepare`, bind nonempty argument lists, then `raw({columnNames:true})` and split the header. Use `batch` for the entries in `sent` only. For DO call `storage.sql.exec`, read `columnNames` and exhaust `raw()` in the same turn. Use `transactionSync` for the callback scenarios. Treat any setup failure, unexpected throw, HTTP error or timeout as a failed fixture. The anticipated DO reset and internal errors must be observed by the caller of the DO stub.
4. Compare ordered labels, values, SQL NULL and BLOB bytes including zero length. Compare the error family, affected constraint and reset status. Ignore internal reference IDs. Keep the complete messages as historical observations. Never equate a generic internal error to a primary key or foreign key subcode. JS numbers alone do not establish the INTEGER versus REAL storage class.
5. Close every cursor. In the read-only request rerun the case's final statement with the same wire conversion. No setup, migrations or reseeding are permitted. For all E-FK-ROLLBACK, E-FK-RELEASE and E-FK-REPAIR variants also request `SELECT (SELECT count(*) FROM c) AS children,(SELECT count(*) FROM p) AS parents`. Compare both counts. The join by itself could hide a dangling child.
6. Run a second pass with new persistence. Compare normalized output per host, case and variant. Repeat the direct controls and independent Kx calls on separate seeds in the packaged guest test. The Kx rejection trace must be distinct from the deliberately failing host call. Keeping native transaction control unsupported does not remove the positive batch and callback tests.

## Data and count transfer

* Use `(+CAST(? AS INTEGER))` with exact decimal text for the integer parameters in E-SEEK-NULL-LAST, E-SEEK-BEFORE and E-TIES-BOUNDARY. Use `(+CAST(? AS REAL))` with the finite JS number in E-STRICT-LOSS. Bind the two `007` strings in E-STRICT-ANY unchanged. Require the INTEGER 7 and text `007`.
* For E-REPEAT-SLOTS serialize the wide value directly from the native integer into decimal text **before** JS sees any input. Expand slots in order 2, 1, 2, 3, 4, 5, 6. Preserve the quoted question mark and comment. Use the following query with parameters `1.25`, `"9223372036854775807"`, `1.25`, bytes `00ff`, the original Unicode string, null and empty bytes. For each byte sequence bind a fresh ArrayBuffer. Compare the returned decimal text, then parse it as a checked Int64 in the guest.

```sql
SELECT (+CAST(? AS REAL)) AS b,CAST((+CAST(? AS INTEGER)) AS TEXT) AS a,
       (+CAST(? AS REAL)) AS b,'?' AS literal,? AS bytes,? AS txt,
       ? AS nil,? AS blank /* ? */
```

* E-DUPLICATE-ALIASES also appends companion columns `typeof(1)`, `typeof(1.0)`, `typeof(NULL)`, `typeof(X'00FF')` aliased k1 through k4 to a separate execution. Require four unchanged id labels and the tags integer, real, null, blob. E-EMPTY-ALIASES must return both x labels even without rows.
* For E-REPLACE, E-AFTER-INSERT, E-UPSERT-ID, E-SKIPPED-RETURNING and E-DELETE-CASCADE execute the D1 `sent` entries in **one** batch. On DO read counts immediately after the mutation in the same synchronous turn. The E-UPSERT-ID helper `insert-seed` is the original second fixture statement, executed exactly once immediately before step 1. Require returned id 1, previous rowid 2 and direct count 1. Never obtain the new identity from that previous rowid.
* E-AFTER-INSERT uses `baseline` = `SELECT total_changes() AS baseline` before the write in the D1 batch or DO turn. Only the delta is portable. Require direct 1, total minus baseline 3 and stored/original values 12 and 2. Recorded totals include earlier activity. A different starting counter in an isolated shard is valid. E-AFTER-UPDATE must distinguish the returned 13 from stored 26.
* The D1 E-SKIPPED-RETURNING `raw` variant runs step 1 independently to check the empty header id,n, followed by step 3. Step 2 belongs only to the primary batch. An empty batch result has no labels. Require the guest to use its verified projection or refuse an unknown shape before dispatch. E-DELETE-CASCADE needs the direct count 1 and zero children in addition to the empty final parent read.
* Run all other nontransactional cases in source order. Keep primary key, unique, trigger, foreign key, NOT NULL, CHECK and datatype failures distinct. Compare the exact `rows` and `columns` arrays for the grouping, seek, filter, ties, peers and bag controls. A sorted set comparison would lose ordering or multiplicity.

## D1 batch variants

For a transaction scenario execute any prelude before submitting the fixed batch, then the final query in the original and separate read requests. E-TRIGGER-ABORT has a trigger prelude at step 1. In `sent`, `guard` means the deliberately failing `INSERT INTO t(id) VALUES(1)`. `read-ids` means `SELECT id FROM t ORDER BY id`. Use guards only for these direct rollback controls. Never inject them into a production query.

| Cases | Expected variant behavior |
| --- | --- |
| E-OR-FAIL and E-OR-ABORT | Batch [2,3] fails with a primary-key constraint and leaves id 1. `prefix` commits [2,read-ids] on another seed and observes 1,90. No partial effect is visible inside the failed batch. |
| E-OR-ROLLBACK | The direct [2,3] probe returns an internal error and the new read shows 1. The prefix behaves as above. Refuse known full-rollback conflicts in Kx before dispatch. |
| E-OR-IGNORE | [2,3,4,guard] fails and leaves id 1. `success` without the guard commits 1,2,3,90. |
| E-FK-ROLLBACK, E-FK-RELEASE and E-FK-REPAIR | Submitting the child alone produces an internal error. Both counts are zero. E-FK-REPAIR `success` sends [2,4] together and both counts are one. A Worker cannot resume a failed manual COMMIT. |
| E-SAVEPOINT-SHADOW and E-CHILD-COMMIT | Use the exact flat batches in `sent`. The guard leaves 1. The independent prefix leaves 1,2. Reject nested operations before any callback. These flat controls prove no named-savepoint behavior. |
| E-DDL-ROLLBACK | [2,3,guard] restores the single id column. `success` without the guard exposes id,n and row 1,x. |
| E-TRIGGER-ABORT | [3,4] fails with the trigger error and leaves 1. `prefix` with [3,5] leaves 1,90. D1 cannot catch a statement error and then commit a surviving prefix inside the failed batch. |

## Durable Object callback variants

* E-OR-FAIL and E-OR-ABORT execute 2 and 3 inside the callback. Catch the primary-key error inside and read 4 before throwing the sentinel. FAIL retains 1,2,90 there. ABORT retains 1,90. Both finish with 1. For `escape` let the SQL error leave the callback instead. E-OR-IGNORE sees 1,2,3,90 before throwing the sentinel. E-OR-ROLLBACK loses the callback response with an internal error and ends with 1. Keep that operation unavailable in the guest.
* E-FK-ROLLBACK and E-FK-REPAIR insert the child at step 2. E-FK-RELEASE runs step 3 inside a nested callback that returns. For the unresolved cases let the outer callback return without a parent. The caller observes an object reset with a foreign-key constraint and fresh counts 0,0. For E-FK-ROLLBACK and E-FK-RELEASE, `prefix` reads 7 at step 4 or 6 **before** throwing the outer sentinel. For E-FK-REPAIR `success`, insert the parent at step 4 before the same callback returns. Expect counts 1,1. Keep object reset separate from a catchable failure inside a SQL statement.
* E-SAVEPOINT-SHADOW uses outer, middle and inner callbacks. Run step 3 in the middle callback, 5 in the inner one and throw the inner sentinel. Catch it in the middle, read 1,2 at step 7, then throw the middle sentinel. Catch it in the outer callback and return. Require final 1. This tests nesting and rollback. The named stack remains a native SQLite test.
* E-CHILD-COMMIT returns from the inner callback after step 3, reads 1,2 in the parent and throws the outer sentinel. E-DDL-ROLLBACK reads the altered shape and row 1,x at step 3, then throws the outer sentinel. Both final reads expose just id 1.
* E-TRIGGER-ABORT installs the trigger outside the callback. Run steps 3 and 4. Catch the trigger failure inside and allow the callback to commit 1,90. For `escape` let the error leave the callback and require 1 only. Never use a successful caught-error callback as evidence for the throwing path.
