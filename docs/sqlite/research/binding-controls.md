# Local binding controls for D1 and SQLite-backed objects

On 2026-12-20 the direct JavaScript bindings ran the following controls twice, each time in a fresh local store followed by a restart using that store. Both runs agreed on projected values, normalized errors and stored state. They used macOS arm64, Node 24.23.0, npm 11.21.3, Wrangler 4.176.0, Miniflare 5.20261216.0, workerd 1.20261216.1 and compatibility date 2026-12-01. No Cloudflare resource or Kx package participated. Use the [local launch protocol](../acceptance/wrangler.md) and [binding configuration](wrangler-probe.md). The original [SharpFlare experiment](wrangler-probe.md) is a different run.

## Replay and ownership

SQ-BRIDGE owns the direct controls. SQ-D1 and SQ-DO run them through the respective adapters with SQ-TX handling the transaction policy. SQ-WORKER repeats them through the packaged guest. Use the control IDs below under the indicated Wrangler groups. Record each host, variant, input length, expected stage, actual dispatch count, ordered rows, failed operation when available and post-state. Count one raw statement or batch submission separately from prepare, bind and the number of statements submitted. Retain injected-fault and readback requests separately. Always keep the direct path and candidate databases independent. An accepted direct control above a documented limit requires a **candidate refusal** when the planned size is known.

Use `DB.prepare(sql).bind(...args).raw({columnNames:true})` for D1. Omit bind with no arguments. Use `storage.sql.exec(sql,...args)` on the addressed object and read `columnNames` plus the complete raw iterator. Compare headers when specified, then ordered cells. For object paths preserve own keys as observed before serializing. Use three named instances A, B and C. A is the default. On D1 and A run the following once per new store. Use the same setup on C for the unresolved foreign key case only.

```sql
CREATE TABLE ledger(k INTEGER PRIMARY KEY,n INT NOT NULL UNIQUE);
INSERT INTO ledger VALUES(1,10),(2,20),(3,30);
CREATE TABLE p(k INTEGER PRIMARY KEY);
CREATE TABLE c(k INTEGER PRIMARY KEY REFERENCES p(k));
```

Each line is one statement. The ledger check is `SELECT k,n FROM ledger ORDER BY k`. Run BC01–BC06 before BC07, which adds key 7 on D1. BC08 has separate tables. For all tests with writes, verify the stated outcome in the control and candidate independently. Use a new request after a transaction failure. To detect a stale process, compare the build and launch nonce in the candidate. Use assertions against the following independent expectations, never a snapshot produced by the candidate.

## BC01 · Ordinals and blocked object shapes (W01)

```sql
SELECT 5 AS "3",6 AS "1",7 AS "__proto__",8 AS "constructor",9 AS x,10 AS x
```

* Raw results on **both** bindings have labels `["3","1","__proto__","constructor","x","x"]` and the row `[5,6,7,8,9,10]`. Append ` WHERE 0` and require just the header.
* Compare `Object.entries` on the first row from D1 `all()` and DO `one()`. D1 yielded keys `1,3,__proto__,constructor,x` with values `6,5,7,8,10`. DO yielded `1,3,constructor,x` with values `6,5,8,10`. A unique name can also disappear. Both collapsed the first x.
* In a D1 batch submit the original, the empty form and a version with aliases `c0` through `c5`. The first matched D1 object loss, the second had no keys and the third preserved all six values. The adapter must use its projection map to restore all six labels by ordinal. Reject an unknown shape requiring unavailable metadata or alias replacement that changes name resolution before dispatch.

Reference [D1 raw results](https://developers.cloudflare.com/d1/worker-api/prepared-statements/#raw) and [object cursor semantics](https://developers.cloudflare.com/durable-objects/api/sqlite-storage-api/).

## BC02 · Exact bind ranges and frozen bytes (W01, W07)

Execute `SELECT typeof(?1) AS t,hex(?1) AS h,octet_length(?1) AS n` with one binding. Both hosts produced the following values.

| Input | Expected row |
| --- | --- |
| A, one embedded U+0000, é (U+00E9) | `["text","4100C3A9",4]` |
| `new Uint8Array([33,0,255,42,34]).subarray(1,4)` | `["blob","00FF2A",3]` |
| `new Uint8Array(0)` | `["blob","",0]` |
| null | `["null","",null]` |

For D1 prepare `SELECT hex(?1) AS h` once. Bind a typed array `[1,2,3]` to a first statement. Set index 1 to 4, bind the same array to a second statement, then set index 2 to 5. Execute first, second and a fresh bind in that order. Require `010203`, `010403`, `010405`. In managed tests mutate the caller's buffer after each freeze and before crossing the bridge as well. Count the copied slice, excluding bytes outside its range.

## BC03 · Active cursor and delayed failure (W05, W10)

On A execute `SELECT n FROM ledger WHERE k>=? ORDER BY k` with 1. Take one row from `cursor.raw().next()`. With that cursor live, execute the identical SQL with 2 and drain it. Read the rest of the original with `cursor.toArray()`, call the original iterator once more and then repeat the complete query with 1. Require the first value 10, the second cursor's values 20 and 30, the original's remaining values 20 and 30, a done iterator and a final result of 10, 20 and 30. Original `rowsRead` before the first pull, after it and after exhaustion was 1, 2, 3. These intermediate values describe this build. Check the final counter and prevent a reader from escaping the synchronous turn. Do not infer cache hits from these counters. The direct interleaving tests host behavior. Preserve the adapter's exclusive operation lease.

Submit the following as one D1 batch or run both commands in a DO `transactionSync`, draining all rows inside the closure.

```sql
INSERT INTO ledger VALUES(6,60);
SELECT CASE WHEN k=3 THEN abs(-9223372036854775808) ELSE n END AS n FROM ledger ORDER BY k;
```

Both reported integer overflow and retained only the seed. The raw DO iterator delivered `[10]` before the error. Treat failure during iteration as a failed operation even if setup and the first pull succeeded. Propagate it through the transaction before returning a materialized result. Do not depend on a specific number of prefetched rows for correctness.

## BC04 · Limits and stored row overhead (W08)

Generate bounded controls in a dedicated fixture. Record final UTF-8 byte counts after lowering. Issue actual over-limit SQL through the independent control only. Use explicit known sizes in the candidate rejection tests. A provider-only failure still needs an error and post-state assertion.

| Input | Observation on both local bindings |
| --- | --- |
| Concatenate `SELECT 1 AS v /*`, n−18 ASCII x characters and `*/` for n = 99,999, 100,000, 100,001 | 1, 1, SQL too long |
| Replace the filler with 33,327 copies of U+754C and n−99,999 ASCII x characters | Same three outcomes with fewer UTF-16 code units |
| `SELECT ` plus n copies of `1` joined with `+`, followed by ` AS v`, for n = 99, 100, 101 | 99, 100, expression tree too large |
| For n = 9, 10, 11 create separate `chainN(k INTEGER PRIMARY KEY)` tables and n triggers below, then insert 0 | 10, 11, 0 stored rows respectively. The last insert failed with excessive trigger depth |

For each i in 0 through n−1 substitute the decimal n, i and i+1 into this template. Send the complete trigger definition as one statement.

```sql
CREATE TRIGGER tr{n}x{i} AFTER INSERT ON chain{n} WHEN NEW.k={i}
BEGIN INSERT INTO chain{n} VALUES({i+1}); END
```

Create `width(x BLOB)`. For each n in the following ascending sequence execute `INSERT OR REPLACE INTO width(rowid,x) VALUES(1,zeroblob({n}))`, then `SELECT length(x) AS n FROM width WHERE rowid=1`. Generate the integer literal from the fixed test data. Only the length crosses the bridge.

```text
1999999 2000000 2000001 7999999 8000000 8000001 8388608
8388609 8388636 8388637 8388638 8388641 8388642 8388643
```

Each write through 8,388,637 succeeded and returned the matching length. Every larger input failed as too big, leaving 8,388,637 intact. [The pinned workerd header](https://github.com/cloudflare/workerd/blob/7eef6fae3a32acd7063619ef211bb18420e31c48/src/workerd/util/sqlite.h#L71-L72) reserves 34 bytes above 8 MiB. SQLite [encodes the complete row](https://www.sqlite.org/limits.html#max_length) and this one-column fixture uses five bytes for record overhead at the observed boundary. This test does not measure network transfer or give every schema that storage budget. Retain [D1's 2,000,000-byte ceiling](https://developers.cloudflare.com/d1/platform/limits/) and [DO's documented 8 MB ceiling](https://developers.cloudflare.com/durable-objects/platform/limits/). Distinguish known excessive inputs, a possible row-encoding failure and the smaller managed transport budget. Never promote the local engine's extra capacity to a service guarantee.

## BC05 · Schema-dependent batches (W03, W05, W09)

Use an ordered D1 batch or a DO synchronous transaction with one call per line. Build every D1 statement object before submission. For the second group let the error escape the host boundary.

```sql
CREATE TABLE born(k INTEGER PRIMARY KEY);
INSERT INTO born VALUES(1);
SELECT k FROM born;
```

```sql
CREATE TABLE gone(k INTEGER PRIMARY KEY);
INSERT INTO gone VALUES(10);
SELECT unknown FROM gone;
```

The first group returned two empty results followed by key 1. The second failed with no such column. `SELECT name FROM sqlite_schema WHERE name IN ('born','gone') ORDER BY name` returned just born. Validate structure, slots and known restrictions for the entire candidate first. Resolve against the evolving schema in execution order. D1 statement construction cannot prove SQLite resolved a table. A candidate may detect the missing field earlier for a statically known shape. Include a syntactically valid provider-resolved control with the same failure to verify rollback.

## BC06 · Deferred constraints and final confirmation (W03, W05, W10)

Use a D1 batch or a DO `transactionSync`. First issue these three operations in one scope.

```sql
PRAGMA defer_foreign_keys=ON;
INSERT INTO c VALUES(1);
INSERT INTO p VALUES(1);
```

Both committed. For the D1 negative batch repeat with 2 and omit the parent insert. The only reported category was internal error with a changing reference. Do not publish the reference or classify it as a verified constraint code. For A repeat the unresolved case and inspect `PRAGMA foreign_key_check` **inside** the outer closure. The valid group had no violations. The invalid group had `["c",2,"p",0]`. Throw inside the invalid closure. A fresh read of `SELECT k FROM p ORDER BY k` and `SELECT k FROM c ORDER BY k` must show only 1 on both D1 and A.

Separately, run the invalid group on C with empty p and c, inspect the violation but let the closure return. The calling stub received a foreign key error. A fresh request saw both tables empty. An inner return cannot establish durable success. An opaque error after submission has an unknown write outcome unless the host positively confirms rollback. Keep the observed post-state as an independent test witness. Fix missing parents before the end of the batch or outer callback. There is no external retry of a failed manual COMMIT. See [D1 deferred foreign keys](https://developers.cloudflare.com/d1/sql-api/foreign-keys/) and [object storage transactions](https://developers.cloudflare.com/durable-objects/api/sqlite-storage-api/).

## BC07 · Session identity and parameter reuse (W03, W04)

Create sessions S with `first-primary` and U with `first-unconstrained`. Only record the presence of a bookmark. On S prepare `SELECT (+CAST(? AS INTEGER)) AS n` once. Bind strings 11 and 27 independently as X and Y. Submit `S.batch([X,Y,X])`. Expect 11, 27, 11. In the adapter a duplicated logical input must remain valid through batch completion with exactly one disposal per owned handle.

Use a separate S call for `INSERT INTO ledger VALUES(7,70)`. Read the ledger on S. Then submit `INSERT INTO ledger VALUES(8,80)` and `INSERT INTO ledger VALUES(4,40),(5,10)` in one S batch. Expect a uniqueness error. S must read the same four rows as before that batch. Create a third session from S's latest bookmark and compare its initial bookmark to the supplied value within the request. The values were equal and the resumed read returned keys 1, 2, 3 and 7. Finally read `SELECT 1 AS a` on U. S and U bookmark presence before any work, after the first batch, after the successful insert, after the failed batch and follow-up read, and after U's read was `00,10,10,10,11`. Never assert a strict increment or expose an opaque value. This checks local [session behavior](https://developers.cloudflare.com/d1/worker-api/d1-database/), with no claim about replication.

## BC08 · Concurrent async callbacks and restart (W05, W06)

On both A and B create `counter(n INT)`, seed one row 0 and create `audit(id INT PRIMARY KEY,before INT UNIQUE)`. Send 17 independent requests with IDs 0 through 16 to A using eight concurrent clients. Do not retry. In each request run one `storage.transaction` callback.

1. Read `SELECT n FROM counter` into v. Await an actual `txn.get("barrier")` on that storage transaction.
2. Execute `INSERT INTO audit VALUES(?,?)` with the request ID and v, then `UPDATE counter SET n=?` with v+1.
3. For ID 0 throw an injected exception before exit. For every other request return v. Catch the injected exception outside the storage transaction only.

Require one injected failure and the multiset 0 through 15 returned exactly once. Independently read the counter and the sorted audit columns. A must have 16, IDs 1 through 16 and prior values 0 through 15. B must have 0 and empty audit columns. Do not assume completion order. Start a new Wrangler process with the same persistence directory and object names, without setup. Verify the same counters, audit columns, BC06 tables and ledgers (D1 keys 1, 2, 3, 7 and A keys 1, 2, 3). Repeat from fresh state. This measures local isolation across requests and restarts, without extrapolating concurrency or latency to a deployed service.
