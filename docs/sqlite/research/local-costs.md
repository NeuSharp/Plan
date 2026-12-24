# Fixed SQL probes and local request costs

These are dated controls from 2026-12-20, distinct from Kx results. Use the [local Worker versions and bindings](../acceptance/wrangler.md) and the [NativeAOT controls](command-controls.md). Both local Wrangler bindings ran on macOS arm64, Apple M6, compatibility date 2026-12-01. Each control uses only fixture input, local storage and loopback. [Worker modes](https://developers.cloudflare.com/workers/local-development/bindings-per-env/) differ. Require a launch configuration with placeholder resource identifiers, local bindings, no remote mode and a unique persistence root. Fail on a real account binding or silent config redirection.

## Replay 81 direct cases

The [frozen records](binding-cases.json) contain ID, owner feature, ordered setup SQL, query, positional parameters, expected rows, optional labels, group and three actual outcomes. SQ-ORACLE keeps these exact inputs. SQ-BRIDGE runs raw controls. SQ-WORKER and the feature owners add typed calls. Keep any shared E- IDs under the original scenario. Preserve a different runner and variant for the direct check.

1. For each case use a fresh FK-enabled SQLite database, an isolated D1 fixture and an object named after the case. Execute setup in order, with each string as one statement including trigger bodies. Do not bind absent parameters. Reject setup errors. Use only named routes and fixed SQL. Never accept SQL over HTTP.
2. Run the query and collect the [raw ordinal rows](binding-controls.md#bc01--ordinals-and-blocked-object-shapes-w01), including headers. Encode binary data as lower-case hex under `blob`. Compare specified labels exactly, otherwise only the row values were pinned. Keep literal NULLs and duplicates. A JavaScript number comparison alone does not prove INTEGER versus REAL. Add `typeof` and a lossless typed path for candidate acceptance.
3. Start again with a different persistence directory. The binding observations in both runs matched. Compare error categories and failed operations without matching incidental diagnostic wording. A stored `match` means the specified rows and requested labels matched. For a failed query the stored text records the actual exception. Its expected rows are a reference payload, never a fabricated host result.
4. On Python SQLite 3.55.0 and both raw local bindings 69 queries matched. Missing REGEXP and unsupported FOR UPDATE failed on all three. Only Python's SQLite succeeded for `math-power`, `median-native`, two restricted PRAGMAs, slot or column 101, compound term 6, two 51-byte LIKE cases and argument 128. The other desktop engines and floor remain separate from this observation. Use the exact QUAL decision for each build.
5. Feed each over-limit case to the typed compiler as well, expecting the approved rewrite or exact refusal **before dispatch**. In particular DO accepted 33 through the sampled 127 arguments but the [published ceiling](https://developers.cloudflare.com/durable-objects/platform/limits/) is 32. Preserve the [D1 ceiling](https://developers.cloudflare.com/d1/platform/limits/) of 127 and lower byte limit even when the local runtime allows more. Verify BC04 separately.

## Replay 52 cost cells

The [cost table](costs.json) keys are `worker.host.query.mode.count`. Each `ns` array contains two runs of 50 measured HTTP round-trip durations in nanoseconds, with matched indices across variants. The [checker](../../../eng/ci/matrix.py) recomputes each median and nearest-rank p95 from those measurements. Keep end-to-end HTTP, guest allocations and SQL counters distinct. No assertion about production latency follows from this machine.

Create a SharpFlare 0.2.1 Release Wasm Worker and an independent JS control process. Use Node 24.23.0, Wrangler 4.176.0, Miniflare 5.20261216.0 and workerd 1.20261216.1. Seed each host once per run as follows.

```sql
CREATE TABLE item(id INTEGER PRIMARY KEY,v INTEGER NOT NULL);
WITH RECURSIVE seq(n) AS (VALUES(1) UNION ALL SELECT n+1 FROM seq WHERE n<20000)
  INSERT INTO item SELECT n,n*3 FROM seq;
CREATE TABLE orders(id INTEGER PRIMARY KEY,v INTEGER NOT NULL,status INTEGER NOT NULL);
INSERT INTO orders SELECT id,v,id%5 FROM item;
CREATE INDEX only_active ON orders(v) WHERE status=1;
```

For zero-based iteration i in a request bind `k=1+(75*i)%2000` as invariant decimal text in slot 1. Use these single statements, respectively p, w, o, c and t. For t also bind text 1 in slot 2. Require exactly one v per execution. Return the count and sum. The expected term for each k is `3*k` except for w where it is `3*(16*k+120)`. Zero work must return two zeroes.

```sql
SELECT v FROM item WHERE id=(+CAST(?1 AS INTEGER));
WITH x AS (SELECT a.id, sum(b.v) OVER (ORDER BY a.id ROWS UNBOUNDED PRECEDING) AS running FROM item a JOIN item b ON b.id=a.id WHERE a.id BETWEEN (+CAST(?1 AS INTEGER)) AND (+CAST(?1 AS INTEGER))+15) SELECT max(running) AS v FROM x;
SELECT v FROM item WHERE ?1 IS NULL OR id=(+CAST(?1 AS INTEGER));
SELECT v FROM orders WHERE status=1 AND v=3*(+CAST(?1 AS INTEGER));
SELECT v FROM orders WHERE status=(+CAST(?2 AS INTEGER)) AND v=3*(+CAST(?1 AS INTEGER));
```

* For p and w append the fixed comment ` /*000000000*/` before termination. Rebuild reconstructs identical bytes on every iteration. Miss uses a different nine-digit comment derived from request serial times 1000 plus i. Vary replaces the suffix by ORDER BY v ASC, DESC, ASC LIMIT 1 and DESC LIMIT 1 in rotation. For o, c and t use no suffix. Compare the final emitted text as well as the AST path.
* Fixed, rebuild, miss and vary issue one D1 prepare, bind and AllAsync per iteration, or one DO Exec. Reuse starts with a single unbound statement and binds afresh. Raw and rawreuse use RawJsonAsync(true) and check the header. Batch submits all bindings together, then validates every ordered result. Release all bound handles even on failure. JS uses the equivalent single-column calls. The product replay additionally checks the full result sequence, not only the sum.
* Use one persistent HTTP connection per process and an external monotonic clock through the complete response. Shuffle the same case set once per round, with a reproducible order recorded in the product run. For historical reference the two schedules used Python Random seeds 9501 and 9502. Discard six warmup rounds then measure 50, twice. Save serials, individual observations, fresh process and restart evidence. Record cold startup separately. Use one client at a time for these latency comparisons and a different fixture for [concurrency](binding-controls.md).
* For paired comparisons subtract each baseline from its matching candidate, within run and round. Report median difference, number faster and a descriptive 95% interval from 5,000 resamples of the 100 paired differences with replacement. Record generator and seed. Treat an interval crossing zero or conflicting runs as inconclusive. Require unbiased sample collection and semantic equality on every trial. Use the same two-run protocol for new steady-state HTTP optimizations unless a fixture prescribes another sample count. For the payload sweep use [the 41-cell protocol](transport-controls.md).

| Observed SharpFlare control | Historical median ms | Required decision |
| --- | ---: | --- |
| D1 p fixed / reuse / batch, 32 | 6.91 / 6.96 / 1.69 | Keep reuse scoped. No clear repeat-call win. One explicit transaction-compatible batch reduced dispatches and beat fixed in all 100 pairs. |
| DO w fixed / rebuild / miss, 128 | 2.75 / 2.82 / 4.31 | Keep stable parameterized text. The [workerd implementation](https://github.com/cloudflare/workerd/blob/7eef6fae3a32acd7063619ef211bb18420e31c48/src/workerd/api/sql.c%2B%2B#L18-L85) can cache by text. Do not claim a hit count. |
| D1 p / o, 32 and DO p / o, 32 | 6.91 / 11.68 and 1.48 / 6.19 | At k=1 p read one row, o read 20,000 on both hosts. Omit the guard for the present predicate and render absence separately. |
| D1 c / t, 32 and DO c / t, 32 | 7.01 / 18.09 and 1.49 / 12.30 | At k=1 c read two rows, t read 20,000. Preserve a fixed business predicate. For variable status compare a composite (status,v) index. Never inline user input or remove codec protection. |

For the last two comparisons examine plan classes and reads at k=1 on identical fixtures. Enforce key search on p and applicable covering lookup on c against the frozen indexed reference, with no full table scan. Record actual changes for the alternative index without creating indexes automatically. For D1 retain the [official batch contract](https://developers.cloudflare.com/d1/worker-api/d1-database/#batch). One 32-statement batch still executes 32 statements. Assert a single submission, order, rollback on failure and no shared live bindings across requests. A callback consuming a previous result cannot be folded into a predetermined batch.
