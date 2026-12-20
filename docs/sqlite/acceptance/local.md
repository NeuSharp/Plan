# Execute the local plan

This protocol applies to every packet. The current scope ends with three local profiles and the matching package-backed runs. No production credentials, D1 database ID, remote binding, deployed Worker, paid account or external state is an input. Preserve the existing CI runner and platform assignments in [product CI](../product-ci.md). The two document repositories continue to validate with Python.

## Start from a packet

From Plan, use the checked out candidate or integrated version selected in the [runbook](../README.md). Substitute the dispatched ID in both commands below. The first command reads exact Design Git objects and lists the relevant fixtures, failure stages and measurements. The second is the **future Kx command** emitted by the first for this example.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-SELECT
(cd ../Kx && dotnet run --project eng/Kx.Build -- VerifySqlite --suite select)
```

1. Read the packet, its pinned inputs and the rows printed above. Freeze expected IDs **before** running the implementation. The [matrix](local-matrix.tsv) attaches one owner and one primary witness to every feature. The comparison and conditional records are read from the exact Design commit and verified by hash. Do not choose a new framework, substitute a weaker algorithm or use the internet to reconstruct expected values.
2. In the packet's exclusive `tests/sqlite/corpus/SQ-…/` directory materialize `local-controls.json` as versioned data. Use the actual packet ID. Keep supplementary reference and composition files under their own assigned paths. SQ-CI validates the common schema. SQ-ORACLE stages the independent controls. Copy the relevant locked input records and digests at implementation time. Never require adjacent Plan or Design trees for a Kx build.
3. Implement the baseline and a controlled failure in the test assembly first. Confirm the failure reaches the designated assertion. Then build the actual C# path, prove it equivalent and evaluate any optimization. Preserve both controls. Record branch, source and candidate digests. Test-only fixtures may isolate earlier owners from downstream tasks. A final decision needs actual integrated execution.
4. Use the existing packet Exit command, without a case filter, and the appropriate package replay in [consumer](consumer.md) or [Wrangler](wrangler.md). SQ-WORKER takes both hosted profiles. SQ-DIFF takes the local differential. SQ-ACCEPT joins all reports. Starting a suite, listing cases or performing reference research grants no product verdict.

## Expected records

Use an object with `schema_version` 1, `packet`, `designCommit`, `inputDigests` and `cases`. Each case has `caseId`, `featureId`, `host`, `policy`, `witness`, `comparisonId`, `variant`, `stage`, `expected`, `controlIds` and `metrics`. Use a stable `local.<feature>.<form>` case name and the [full result key](../product-ci.md#bundle-format) for host, runner, step and variant. Use `none` for a host-independent infrastructure test, its packet ID as the comparison ID and null for its feature and policy. An infrastructure packet must include all comparison arms even when no feature is assigned. Require each metric's unit and source. Preserve individual outcomes and digests in result attachments. Fail a counter measured by the wrong layer.

The 117 feature rows give 351 **minimum** host decisions. Expand every eligible spelling and typed variant, all listed controls and all applicable fault cases. N requires a positive statement, R a semantic control and faulty rewrite, A a compiled consumer or traced resource test, P the exact positive and counterexample from QUAL plus each defined fallback, X a missing provider-only API or an exact pre-dispatch refusal. Use `control` and `candidate` variants plus separately named `fault-…` cases. In particular, a direct host permission error and a typed preflight refusal have different stages and dispatch counts. Shared compiler evidence may be referenced by digest across targets only for the same immutable compiler inputs. Host effects still need separate runs.

| Primary witness | Steps and hard failure |
| --- | --- |
| compile | Compile the positive and illegal next call separately against target references. Resolve symbol and inferred type. An unrelated error cannot witness the intended diagnostic. Replay the public call against the package. |
| trace | Freeze two branches. Capture ordered SQL tokens, aliases, slots, events or relevant intermediate model and old snapshot, then inject a visitor or listener failure. Verify exact cleanup. |
| generate | Compare clean, unchanged and single-edit runs. Hash generated files individually. Compile a stale consumer to the specified diagnostic, then execute the repaired consumer under AOT. |
| query | Freeze typed rows with duplicates, missing matches and NULL. Compare the full ordered sequence where specified and multiplicity otherwise. Mutate one operation, require the intended difference and compare the plan on the same fixture. |
| state | Capture before, RETURNING or failure, trigger effects, transaction end and fresh read. Hold the same input identity set across the comparison. Preserve unknown outcomes when the response is lost. |
| schema | Rebuild from migrations in a disposable database. Compare definitions, hidden columns, keys, dependencies, high-water marks, constraints and fresh reads after injected failure. |
| lease | Check acquire, execute, read, complete and dispose in order on a real provider. Repeat on cancellation, after closing and reopening, and after a provider error. Require zero live handles. |
| service | Exercise the actual parser, loader, mapper, metadata or record API, verify labels, state, counters and selected format. Inject a duplicate, malformed input or converter failure as specified by the row. |

The 37 vectors and 32 scenarios reference 45 families. The [81 direct cases](../research/binding-cases.json) reference 53. Nine are shared single-step case IDs. Count 141 unique reference IDs with 83 families in their union. The 34 remaining rows have two dashes in the last columns of the matrix. Execute their named witness and experiment even when no SQL case applies. Additional studies below overlap these groups. Never add study counts to claim product coverage.

### Portable bindings and real providers

[SQ-PORTS](../tasks/SQ-PORTS.md) owns one infrastructure comparison with `host=none`. Freeze the independent call scripts, capability flags, dispatch and disposal counters and expected failures before implementing the real adapter. SQ-D1 and SQ-DO use these scripts to develop independently of the runtime. SQ-BRIDGE replays the applicable cases against the actual bindings. Comparison IDs may be shared, but a fake result, a source probe and an installed package result have distinct identities. Require the [portable check](../product-ci.md) and actual packaged Wrangler reports separately. Never count either fake as a fourth SQLite profile.

## Frozen reference packs

| Inputs | Owner and exact transfer |
| --- | --- |
| [Calls and manual](../research/call-controls.md) and [surface rules](surface.md) | SQ-SURFACE retains every source ID and receiver projection. SQ-API compares selected overloads. Relevant owners replay each assigned symbol and repair missing context for negative guide fragments. No silent exclusion after a compile or render error. |
| [Native provider](../research/command-controls.md) | Transfer all NC controls, including command counts, ALTER, lock handoff, cleanup, cancellation and post-dispose errors. SQ-LOCAL supplies provider observations to the downstream owners. |
| [State trajectories](../research/edge-hosts.md) | SQ-ORACLE imports [32 sources](edge-cases.md) and all 117 positions per host. SQ-BRIDGE replays the 11 distinct raw denials and 42 D1 plus 38 DO variants with separate reads. SQ-TX preserves actual batch and callback boundaries. |
| [Direct binding cases and timings](../research/local-costs.md) | SQ-ORACLE imports the 81 fixtures. SQ-BRIDGE maintains raw launch and reference inputs. SQ-D1 and SQ-DO implement each eligible route and typed refusal. |
| [Binding details](../research/binding-controls.md) and [transport](../research/transport-controls.md) | Replay BC01 through BC08, the 41 payload combinations and the shape controls. SQ-MAPPING owns cardinality and conversions. SQ-WORKER repeats them in the packaged AOT guest. |
| [Generated cases](../research/compositions.md) and [jOOQ replay](../research/compositions-jvm.md) | SQ-ORACLE preserves both JVM outcomes. SQ-DIFF ports all descriptors and wrong rewrites. SQ-WORKER runs each eligible form and mandated negative on both bindings. Also apply the complete [axis and mutation rules](oracle.md). |

## Optimization and closure

1. Record the 117 behavior comparisons and ten engineering comparisons separately. For each proposal freeze the reference, candidate, deliberate failure, data generator, seed and observable effects. Run correctness and effect assertions before timing. An incorrect result is a failure regardless of speed. An unsupported or unnecessary speedup never removes required public functionality.
2. Use empty, singleton, duplicate, all-NULL and skewed fixtures. For a scale sweep use 0, 1, 64, 256 and 20,000 rows where the operation permits. Populate id=1…n, bucket=0 except every hundredth row, then bucket=1. Compare indexed and unindexed shapes, a hit, a miss and an absent filter. Use the smaller exact fixtures in the linked protocols for expensive host limits and mutation sweeps. Recreate state for each write trial. Do not time setup as execution.
3. For each fixed limit use n−1, n and n+1 including UTF-8 byte counts, projection helpers and post-rewrite slots. Run a narrower local test profile for overridable limits. Include busy writer, lost response, repeated use, early disposal, concurrent object access, cold start, warm call and restart with retained storage. No automatic write retry on uncertainty. Separate background lock contention from latency comparisons.
4. Correctness, shape and structural counters are required on affected suites. Run the full paired local measurements on the final candidate and when the affected optimization, provider, bridge or toolchain changes. Use the [sampling protocol](../research/local-costs.md) and per-fixture overrides. Preserve baseline and candidate IDs, repetitions, order, units, p50, p95, paired differences and allocation or I/O evidence. For purely static checks such as rejection or signature resolution require deterministic counts and diagnostics, with build time and artifact size as context. No timing threshold for a compiler error.
5. Mark an optional fast path `enabled` only after equivalence, bounded ownership and demonstrated benefit. If indeterminate retain the reference path, record `baseline-retained` and the evidence. Use `contract-only` for a static invariant with no runtime candidate. None of these decisions waives the negative or the required implementation. Fail on a missing comparison, insufficient samples, missing metrics without a stated platform limitation, full scan regression on a frozen selective lookup or additional dispatches against a specified budget. Use the actual reversible comparison when rejecting an optimization.
6. Join expected, discovered, executed and accepted **sets of full keys**. Reject duplicates before set conversion. Inject one omitted key, one shifted stage, one wrong host, stale commit or binary, a skipped case, an invented pass and an unexpected success. Each must independently turn the join red. Report applicable positives, verified refusals, rejected variants, outstanding cases and remote-only observations separately. Keep unresolved local cells at zero to close the scope.

Future cloud measurement has no role in the local gate. Leave replica placement, managed retries, real quotas, billing, network and production traffic unmeasured. Local approximations and official limits still constrain the implementation now. No packet asks an implementer to provision resources or run against production.
