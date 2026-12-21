# SQ-CI · Build the parallel verification runner and result gate

Design commit `39af68a0a210f1db219cc61973c9b991b40e5bfa`

Start dependencies `none`

Additional acceptance dependencies `SQ-BUILD`

## Inputs

- [ARCH revision 6](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/architecture.md)
- [SCOPE revision 2](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/surface/README.md)
- [NUKE revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/nuke.md)
- [VERIFY revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/local-verification.md)
- [QUAL revision 1](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/qualifications.md)
- [UPGRADE revision 1](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/runtime/upgrades.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [oracle](../acceptance/oracle.md).

## Exclusive writes in Kx

- `tests/Kx.Sqlite.Tests/Ci/`
- `tests/sqlite/surface/bindings/SQ-CI.json`
- `tests/sqlite/corpus/SQ-CI/`
- `.github/workflows/ci.yml`
- `.github/workflows/package.yml`
- `eng/Kx.Build/Build.cs`
- `eng/Kx.Build/Projects.cs`
- `eng/Kx.Build/Selection.cs`
- `eng/Kx.Build/Pipeline.cs`
- `eng/Kx.Build/GitHooks.cs`
- `eng/Kx.Build/Packages.cs`
- `eng/Kx.Build/PackageVerifier.cs`
- `eng/Kx.Build.Tests/ProjectsTests.cs`
- `eng/Kx.Build.Tests/SelectionTests.cs`
- `eng/Kx.Build.Tests/GitHooksTests.cs`
- `eng/Kx.Build.Tests/PackageVerifierTests.cs`
- `eng/Kx.Build/Sqlite/Runner/`
- `eng/Kx.Build.Tests/Sqlite/Runner/`
- `eng/Kx.Build/Sqlite/Suites/ci/`
- `eng/Kx.Build.Tests/Sqlite/ci/`

## Local controls

Run the [`U02`](../acceptance/local.md#host-upgrade-evidence) baseline and fault controls. Reserve the replacement column for an actual host trial.

From Plan print the frozen work for this packet. Apply the [local protocol](../acceptance/local.md) and stage `tests/sqlite/corpus/SQ-CI/local-controls.json` in Kx. This read-only command verifies inputs. The Exit command separately tests the implementation.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-CI
```

Validate local-controls.json and the full key sets before any launch. Exercise incomplete parallel results, duplicate keys and stale producer digests.

[Product CI](../product-ci.md)

## Implementation sequence

1. Implement `VerifySqlite` and its NUKE parameters in `eng/Kx.Build/Build.cs`, keeping `Verify` as the default and preserving the hook entry point. Validate raw arguments [before NUKE binding](../product-ci.md#fail-closed-on-argument-and-result-errors). Deliver the [C# runner](../product-ci.md#runner-and-evidence), case listing, test discovery and an adapter contract to SQ-BUILD first. Exercise the planner with isolated synthetic inputs in `eng/Kx.Build.Tests/Sqlite/ci/`. A synthetic bundle can test reconciliation only.
2. Update `Projects.cs` and `Selection.cs` with the [exact shared-test rule](../product-ci.md#project-discovery-and-selection). Validate all seven sources' evaluated Release and rehearsal properties. Check the six direct shared references and the separate guest fixture pairing. A change to Abstractions must select both adapter branches. An edit to either branch schedules their integrated Worker checks. Preserve the two distinct project keys `cloudflare-abstractions` and `cloudflare-sharpflare`. Test fixture templates, missing references, unpaired projects, new and removed sources, title edits, both sides of renames, shared inputs, test-only changes and the Markdown-only path. Preserve ordinary project pairing, downstream selection and existing release resolution.
3. Route the resulting plan in `Pipeline.cs` before ordinary package checks. Make `Verify` and `SelectProjects` use the same partition. The shared SQLite route runs once. Guard `Packages.cs` and `PackageVerifier.cs` against sending SQLite candidates to the net11-only verifier or skipping them because their default `IsPackable` is false. Keep `package.yml` and historical-source checks for ordinary modules. Exercise [snapshot and receipt behavior](../product-ci.md#integration-base-and-hooks) with the real build adapter in an isolated Git fixture.
4. Implement validation, process control, artifact verification and reconciliation in `eng/Kx.Build/Sqlite/Runner/`. Validate packet, mode, target, case roster, toolchain and declared producer digests before launching. Use the same C# implementation in hooks, local verification and Actions. Keep SQL expectations and product data in the owning corpus. Integrate SQ-BUILD's real suite before closing this packet. Keep one adapter per [packet](../implementation-graph.json), including `ports`. Implement `portable` as a separate aggregate in Runner, with its own result namespace.
5. Extend `ci.yml` with the [job graph](../product-ci.md#jobs-and-acceptance). Preserve existing triggers and add pushes to `sqlite`. Keep the Markdown fast path, security, pinned Actions, ordinary platform checks and required verdict. Add the reusable `sqlite-pack.yml` call in the same integration as SQ-PACKAGE supplies the file. Compare selected keys locally, in simulated Actions events and on the implementation PR.
6. Stage the [portable proof](../product-ci.md#portable-proof) with SQ-BUILD in a fresh Linux x64 environment. Register the fixed `--suite ci --shard portable-inputs` preparatory assignment in this adapter. Stage only the applicable reviewed inputs outside the proof and record their digests. Run `--suite ci --shard portable-source` inside the isolated checkout for source-only checks before later producer inputs exist. Route `--suite ports` through the same early isolated discovery. Require `--suite portable` to fail while that roster is incomplete. When real ports, executors, package and consumer checks land, enable the complete command and independent job. Require its same-revision proof in the final join. Never make this route call the full solution planner, integrated package producer or Worker.
7. Separate the pre-SDK `route` job from `SelectProjects` as specified in the [workflow proof](../product-ci.md#independent-ci-trigger). Verify the isolated job still runs when full provider discovery fails, using actual job conclusions. Enforce the [controlled source](../product-ci.md#portable-source-policy) from the very first restore. Prove a denied package cannot install through the build host or a staged consumer. Record tested SHA, configuration digests and mirror logs.

### Fault controls

| Change one input per run | Required failure |
| --- | --- |
| Unknown option, repeated `--suite`, two input roots, malformed shard, `--help` in place of a run or no result bundle | Reject the arguments or fail verification despite a zero process exit |
| Unknown or duplicate registration, unscheduled shard, missing suite, empty discovery, omitted data row or a filtered run offered as complete | Selection or reconciliation identifies the fault |
| Replace the revision, Design pin, package, fixture or case roster after planning, including a valid report from an older run | Input verification identifies the stale producer |
| Successful exit with missing TRX, empty coverage, failed, skipped or inconclusive row, duplicate shard or pass report for another host | Reject the artifact and preserve the original selection |
| One cancelled, timed-out, missing or failed job surrounded by successful jobs, or a planned job skipped | Final check fails independently of completion order |
| Commit a broken index with a repaired working copy in a throwaway hook test, then try a broken outgoing revision | Each isolated snapshot fails. No new success receipt is accepted. |
| Push a new ref where the main comparison is Markdown-only and the SQLite comparison contains code, then reverse the roles | [Both bases](../product-ci.md#integration-base-and-hooks) are checked. Also prove identical bases run once, unknown bases trigger full verification and an existing ref still uses its own previous revision. |
| Select only SQLite, only ordinary packages and then both. Remove a required flag or matrix entry separately. | No empty matrix is expanded. Every selected partition runs. Missing or inconsistent routing fails the final verdict. |
| Remove the explicit audit source from the portable configuration, then independently block the metadata read | Each fails with [audit evidence](../product-ci.md#portable-source-policy) even with every package already staged. |
| Resolve a candidate for publication, feed a tool to the ordinary library verifier or remove an enabled adapter | Fail discovery or routing before giving credit |
| Add the host project to shared tests, reverse the provider edge or omit the SharpFlare fixture after activation | Reject the graph before any eligible result |
| Request portable with empty caches and an unavailable provider SDK | The isolated graph still compiles. In an independent, deliberately broken full-build copy the required host check fails at SDK resolution. |
| Submit portable archives as candidates, use a full candidate in portable, or offer either proof as the other | Reject the scope, roster or digest mismatch |
| Restore the original inputs and reverse completion order | Same successful case set and summary counts |

## Exit

```sh
dotnet run --project eng/Kx.Build -- VerifySqlite --suite ci
```

Keep hook and local checks independent of later Actions results. Validate the runner and enabled local assignments on the integrated staged snapshot. After pushing, attach the real BUILD report, portable source isolation evidence, the selected job plan, actual workflow results with the broken and restored provider SDK, a verified hook snapshot and each injected fault's gate to close SQ-CI. Passing the runner controls leaves every unimplemented product suite pending.
