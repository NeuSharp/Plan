# SQ-CI · Build the parallel verification runner and result gate

Design commit `f86d7d44d802ed1d065c278e46ec28f15628ce0d`

Start dependencies `none`

Additional acceptance dependencies `SQ-BUILD`

## Inputs

- [ARCH revision 2](https://github.com/NeuSharp/Design/blob/f86d7d44d802ed1d065c278e46ec28f15628ce0d/docs/sqlite/contracts/architecture.md)
- [SCOPE revision 2](https://github.com/NeuSharp/Design/blob/f86d7d44d802ed1d065c278e46ec28f15628ce0d/docs/sqlite/surface/README.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [oracle](../acceptance/oracle.md).

## Exclusive writes in Kx

- `eng/sqlite/verify.py`
- `eng/sqlite/runner/`
- `.github/workflows/ci.yml`
- `.github/ci/sqlite/`
- `tests/Kx.Sqlite.Tests/Ci/`
- `eng/sqlite/suites/ci/`
- `tests/sqlite/surface/bindings/SQ-CI.json`
- `tests/sqlite/corpus/SQ-CI/`
- `.github/ci/projects.mjs`
- `.github/ci/projects.test.mjs`

## Implementation sequence

1. Freeze the [integration path](../product-ci.md#choose-the-integration-path), project classification and suite IDs with SQ-BUILD. Deliver `eng/sqlite/verify.py`, the schema, list route, test discovery and a working `build` adapter interface first. Exercise them with a temporary corpus and dummy reports. This unblocks BUILD before the CI packet needs its result. Do not include dummy reports in an integrated verdict.
2. Implement [runner and evidence handling](../product-ci.md#runner-and-evidence) once in `eng/sqlite/runner/`. Keep adapters in their owning suite directories. Validate packet and mode, pinned inputs, expected keys, producer digests and target before starting a process. Forward only declared inputs. Compare actual exits, reports and evidence against the original selection even on cancellation. Keep SQL expectations in the corpus.
3. Implement exactly the base-specific discovery changes. For the registry base use `.github/ci/sqlite/` and `ci.yml`. On a base with MSBuild discovery extend `projects.mjs` and its tests for the shared MSTest project and exact application fixture paths. Preserve every existing module's own tests and installation checks. Exercise deleted and renamed paths, title edits, shared imports, new projects, test-only changes and the Markdown-only path when present.
4. Wire the [job graph](../product-ci.md#jobs-and-acceptance) into `ci.yml`. Keep existing permissions, SHA-pinned Actions, source checks, security and platform jobs. Exchange immutable artifacts with explicit IDs, hashes and declared producers. Introduce the reusable call to `sqlite-pack.yml` only when SQ-PACKAGE supplies the file. Add all new jobs to `CI / Verification` and check expected success or an explicitly unselected job. Do not make any SQLite task a publish path.
5. Run paired pass and failure controls below through the same planner and verdict code used by Actions. Integrate SQ-BUILD's real smoke suite, compare the selected keys between the CLI and simulated event, then validate the real workflow results on the implementation PR.

### Fault controls

| Change one input per run | Required failure |
| --- | --- |
| Duplicate ID, unexpected key, unsupported profile, missing suite, empty discovery, omitted data row or a filtered run offered as complete | Selection or reconciliation rejects the exact ID |
| Replace the commit, Design pin, package, fixture or case roster after planning, including a valid report from a prior run | Input verification names the stale producer |
| Exit zero with missing TRX, empty coverage, failed, skipped or inconclusive row, duplicate shard, or pass report for another host | Reporter rejects the artifact and preserves the original selection |
| One failed, cancelled, missing or timed-out job surrounded by successful jobs, or an unexpected skip | Final check fails independently of job completion order |
| Replace a private candidate by a public release entry or route a tool through Hello's verifier | Discovery rejects the classification before build |
| Restore the original inputs and reverse shard completion order | Same successful case set and summary counts |

## Exit

```sh
python3 eng/sqlite/verify.py --suite ci
```

Keep a passing real BUILD report, the selected job list and each injected failure's expected and actual gate. An initial CI pass establishes runner behavior only. All unimplemented product suites remain pending.
