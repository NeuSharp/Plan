# Product verification in NeuSharp/Kx

[SQ-BUILD](tasks/SQ-BUILD.md) owns projects and restore policy. [SQ-CI](tasks/SQ-CI.md) extends the existing C# NUKE host. [SQ-PACKAGE](tasks/SQ-PACKAGE.md) owns private package rehearsal. [SQ-ACCEPT](tasks/SQ-ACCEPT.md) reconciles product evidence. The SQLite-specific targets below are implementation requirements. Plan and Design retain their own [Python document checks](../../eng/ci/README.md).

## Integration base and hooks

The reviewed Kx revision is [cc7271ba1f76bded94879bd1c0ef5a6f3ae78ac8](https://github.com/NeuSharp/Kx/tree/cc7271ba1f76bded94879bd1c0ef5a6f3ae78ac8). For this program use topic branches from the current `origin/sqlite` and target `sqlite`. Compare the actual base with the reviewed tree before implementation. Record both revisions and reconcile changes to [repository principles](https://github.com/NeuSharp/Kx/blob/cc7271ba1f76bded94879bd1c0ef5a6f3ae78ac8/AGENTS.md), `eng/Kx.Build`, its tests, `.github/workflows`, `Kx.slnx`, central properties, SDK and lockfiles. Preserve ordinary package and main-only release behavior.

Use Git 2.54 or later, SDK 11.0.101 from `global.json`, the pinned NUKE 10.1.0 package, Microsoft.Testing.Platform and MSTest 4.5.3. Run from the physical Kx root. Install hooks once per clone, then establish the clean baseline.

```text
dotnet run --project eng/Kx.Build -- InstallHooks
dotnet run --project eng/Kx.Build -- Verify
```

Preserve [GitHooks.cs](https://github.com/NeuSharp/Kx/blob/cc7271ba1f76bded94879bd1c0ef5a6f3ae78ac8/eng/Kx.Build/GitHooks.cs). Pre-commit verifies the index, prepare-commit-msg rechecks a changed tree and pre-push verifies each outgoing revision. Retain whitespace checks, private snapshot repositories, `KX_VERIFY_BASE`, `KX_VERIFY_RECEIPT` and cleanup. For new refs retain the existing merge-base comparison with `origin/main` or a full check if unavailable. The PR planner uses the actual `sqlite` base. Never bypass verification. A hook receipt proves only that snapshot's selected checks.

Run the same C# validation from local `Verify`, hook snapshots and Actions. Give the host all required inputs in tracked Kx files or exact digest-verified dependencies. A hook cannot rely on an adjacent Plan checkout, unstaged files, ignored build outputs or a developer's package cache. Keep code, tests and XML comments in English. Generate package-only readmes during rehearsal. Do not add standalone Kx documentation or a second automation framework.

## Project discovery and selection

Land the five source projects, shared test project, minimal C# runner and discovery changes in **one compiling integration**. Discovery uses tracked files. Include new inputs and locks in the same staged snapshot. Use `[all] Add SQLite projects and verification` for this shared change.

1. In [Projects.cs](https://github.com/NeuSharp/Kx/blob/cc7271ba1f76bded94879bd1c0ef5a6f3ae78ac8/eng/Kx.Build/Projects.cs) retain `CheckSolution` exactly. The tracked `.csproj` files under `src`, `tests` and `eng` must equal the solution projects, each once. Preserve the two build-host projects and Hello. Keep the `src/<ID>/<ID>.csproj` convention. Require a complete set of the five IDs from [SQ-BUILD](tasks/SQ-BUILD.md) once SQLite integration is enabled. Reject unknown SQLite members, duplicate keys or missing paths.
2. Continue querying MSBuild in Release. Inspect `MSBuildProjectName`, `PackageId`, `IsPackable`, `IsTestProject`, `TargetFramework`, `TargetFrameworks`, `PackAsTool`, `ToolCommandName` and `ProjectReference`. Evaluate each inner target and take the union of actual dependencies. Validate the normal and private rehearsal properties separately. A build-only analyzer edge participates in affected-project selection even though its assembly stays out of runtime dependencies.
3. In `Discover` consume `tests/Kx.Sqlite.Tests/Kx.Sqlite.Tests.csproj` exactly once for just those five sources. Require a non-packable test executable with direct references to all five. Keep each module's production dependencies and the other test references as test dependencies. Preserve individual test pairing, packable consumers and release resolution for all ordinary modules. Unknown references, extra tests and missing installation examples still fail. Require four SQLite examples when package rehearsal is enabled.
4. Keep these five tracked **templates** outside the solution. Check the exact path, owner and digest when its suite lands. In a private staging tree remove only the final `.in`, preserving the directory layout. Reject unregistered templates, missing active inputs and any checked-in concrete application project. No wildcard project exclusions.

| Owner | Tracked input in Kx | Staged application |
| --- | --- | --- |
| SQ-BRIDGE | `tests/sqlite/bridge/Bridge.csproj.in` | `tests/sqlite/bridge/Bridge.csproj` |
| SQ-CONSUMER | `tests/sqlite/consumer/Compile/Compile.csproj.in` | `tests/sqlite/consumer/Compile/Compile.csproj` |
| SQ-CONSUMER | `tests/sqlite/consumer/Managed/Managed.csproj.in` | `tests/sqlite/consumer/Managed/Managed.csproj` |
| SQ-CONSUMER | `tests/sqlite/native/Native.csproj.in` | `tests/sqlite/native/Native.csproj` |
| SQ-WORKER | `tests/sqlite/worker/Worker.csproj.in` | `tests/sqlite/worker/Worker.csproj` |

[Selection.cs](https://github.com/NeuSharp/Kx/blob/cc7271ba1f76bded94879bd1c0ef5a6f3ae78ac8/eng/Kx.Build/Selection.cs) validates PR titles against the diff, including both sides of renames. Use adjacent lowercase scopes such as `[sqlite][sqlite-local] Update local binding` for directly owned paths. The remaining keys are `sqlite-generator`, `sqlite-cloudflare` and `sqlite-tool`. Packet IDs are invalid scopes. Use `[all]` for central inputs, solution, workflows, `eng/**`, `tests/sqlite/**`, removals and unrecognized paths. Use the owning module key for `src/<ID>/`, `tests/<ID>.Tests/` and `tests/consumers/<ID>.cs`. The shared `tests/Kx.Sqlite.Tests/` directory belongs to `sqlite`. A change there selects the full SQLite group. Keep the Markdown-only fast path without a required scope. Source edits propagate to dependents and affected tests. Ordinary test-only or example edits retain their narrower scope.

Partition the **validated** selection in `Pipeline.cs`. Send ordinary modules through their existing checks. If any SQLite member is selected, run the SQLite group once, even though its default projects are non-packable. Preserve project and dependency identities in the report. Reject a code change with no selected work. Do not pass SQLite through the generic per-project `Packages.Check` path, which assumes a distinct test project and can return before packaging. Retain the unmodified ordinary verification strength.

## Bootstrap and test discovery

Before the integrated route exists, SQ-BUILD can verify the solution directly. Keep `UseAppHost=false` and the repository-root working directory for the NUKE host. Use these commands on the compiling checkout, with .NET 10 targeting assets available for the shared targets.

```text
dotnet restore Kx.slnx --locked-mode
dotnet format Kx.slnx --verify-no-changes --no-restore
dotnet build Kx.slnx -c Release --no-restore
dotnet test --solution Kx.slnx -c Release --no-build --minimum-expected-tests 1
dotnet run --project eng/Kx.Build -- CheckTooling
```

`CheckTooling` verifies the locked build host, formatter, Release build and build-host tests. Rerun unscoped `Verify` after discovery integration. `Verify --projects sqlite` is a local diagnostic after the source exists. Explicit project selection does not run the tooling gate. Keep `Verify` as the default. Have it call shared runner methods directly for selected SQLite work. Neither the build adapter nor any test may recursively launch `Verify` over its own checkout.

For each product test use its packet ID as the MSTest category and declare unique display names per data row in its suite inventory. The following illustrates the two child invocations for the build suite after Release compilation. The C# adapter captures discovery stdout as JSON and supplies a fresh absolute results directory.

```text
dotnet test --project tests/Kx.Sqlite.Tests/Kx.Sqlite.Tests.csproj -c Release --no-build --list-tests json --filter TestCategory=SQ-BUILD
dotnet test --project tests/Kx.Sqlite.Tests/Kx.Sqlite.Tests.csproj -c Release --no-build --filter TestCategory=SQ-BUILD --minimum-expected-tests 1 --report-trx --coverage --coverage-output-format cobertura --results-directory <results>
```

Match `testContainers[].tests[]` to the declared display names and join each `uid` to TRX `UnitTestResult.testId` for that build. Require one Passed result per discovered row, matching counters, successful exits and nonempty Cobertura evidence. Compare unfiltered discovery of the shared assembly to the union of registered packet rows so uncategorized tests cannot disappear. Apply equivalent exact inventories to Java, compiler, native and HTTP drivers. Redact machine names, paths, user values, secrets and bookmarks in retained reports.

## Runner and evidence

Extend [Build.cs](https://github.com/NeuSharp/Kx/blob/cc7271ba1f76bded94879bd1c0ef5a6f3ae78ac8/eng/Kx.Build/Build.cs) with `VerifySqlite`. Use the following product command forms.

```text
dotnet run --project eng/Kx.Build -- VerifySqlite --suite build
dotnet run --project eng/Kx.Build -- VerifySqlite --suite surface --mode inventory
dotnet run --project eng/Kx.Build -- VerifySqlite --suite surface --mode closure --inputs <root>
dotnet run --project eng/Kx.Build -- VerifySqlite --suite all --list-cases
dotnet run --project eng/Kx.Build -- VerifySqlite --suite consumer --shard linux-x64 --inputs <root> --output-dir <empty-directory>
dotnet run --project eng/Kx.Build -- VerifySqlite --suite all --inputs <root>
```

### Fail closed on argument and result errors

In `Build.Main` preserve the existing Git hook dispatch first. Before `Execute<Build>` binds parameters, validate the original argument array for SQLite invocations. Leave other targets and their existing NUKE arguments unchanged. Require exactly one canonical `VerifySqlite` target followed by `--suite NAME` and only the options below. Reject attempts to reach the target through alternate target syntax or mixed targets. Reject duplicates, unknown options, missing or empty values, stray operands, help-only execution, skip/resume options and invalid combinations. Use a Boolean switch for `--list-cases` and exactly one value per other option. Check that the bound NUKE parameters agree with the validated arguments, including the absence of unspecified inputs. Reject a direct invocation that bypassed preflight.

Validate suite and mode against the roster. Resolve `--case-id` to a declared case and `--shard` to exactly one **named string** in the computed assignment set. Do not coerce a bad name to a default partition. Reject either filter on `all`, or a request using both filters. Require one directory per path option. Never accept multiple input roots or output placed inside read-only inputs. Listing writes `selection.json` and returns without a passing test report. For execution require a fresh manifest, matching selection and validated results as well as a successful process exit. A help screen, an ignored flag, an empty directory or a stale report cannot certify a check.

### Adapter contract

* Put common planning, artifact validation, process lifetime and reporting in `eng/Kx.Build/Sqlite/Runner/`. Maintain the pinned [26-packet roster](implementation-graph.json), Plan and Design revisions and input hashes there. Include the verified machine inputs during integration. Compare them to the pinned Git objects before updating a pin. Never infer the denominator from existing reports.
* Each packet supplies one C# adapter in `eng/Kx.Build/Sqlite/Suites/<lowercase suffix>/` and C# self-tests in `eng/Kx.Build.Tests/Sqlite/<lowercase suffix>/`. Register by packet ID, with a descriptor of supported modes, profiles, producer outputs, fixtures, test names and case registries. Require exact agreement with the enabled roster. Map `differential` to `diff` and `wrangler` to `worker`. Other names match the suffix. Require `--mode inventory` or `--mode closure` for `surface` only.
* `--list-cases` emits the machine-readable selection without executing tests. `--case-id ID` diagnoses a case only. `--shard ID` selects one preplanned assignment. Both filtered and partial results stay ineligible for overall success. Use one read-only `--inputs` bundle root containing the plan and producer subdirectories, and an empty `--output-dir` or a fresh private directory printed on completion. Never search old output trees. Missing required inputs must be produced once on a compatible host or reported as missing. A supplied bundle must match the plan.
* Use `--suite all` to coordinate all required shards, both surface modes and the final acceptance pass. Distributed runs collect completed shards under one input root. Verify their exact union before running the remaining closure and acceptance work once. `--suite accept` consumes the other suites' evidence and final closure. It never depends on an earlier acceptance result. An unavailable host or missing profile cannot yield full acceptance. Import each completed producer report exactly once after verification. Never aggregate two runs with different candidate or source identities.
* During implementation enable suites explicitly when integrated. Run all selected enabled checks with the same code locally and in Actions. Mark outstanding packets and other host lanes pending. A local hook checks the selected local assignment, including actual package consumption once enabled. Do not silently omit a planned local check because a tool is missing. Reject removal of enabled suites. Listing pending work is allowed. Requesting an absent suite or claiming aggregate success with pending work fails.
* Run external tools directly with argument lists, explicit working directories, bounded waits and cleanup of owned child processes. C# owns selection, process launch, HTTP comparison and verdicts. Java supplies independent test witnesses. Node runs pinned Wrangler and the guest uses its required interop. Keep automation in NUKE and C#. Do not introduce alternate scripts. Each writer gets isolated build outputs, package caches, generated files, databases, ports, object names and reports.

### Bundle format

Freeze each job's inputs and expected keys before execution. Generate the portable case roster before product comparisons. Carry it unchanged to all dependents. Invalidate downstream consumers on any producer digest change.

Write `manifest.json`, `results.jsonl` and an `evidence/` tree per shard. Use UTF-8, normalized relative paths and SHA-256 of file bytes. Reject absolute paths, traversal, duplicate JSON keys and unexpected fields. Hash the corpus by UTF-8 path order over concatenated `path + NUL + lowercase file hash + LF` records including generated descriptors and fixtures.

| Record | Required fields and reconciliation |
| --- | --- |
| Manifest | `sourceCommit`, `planCommit`, `designCommit`, `corpusSha256`, `packageDigests`, `toolchain`, `suite`, `mode`, `shard`, `inputDigests`, `expectedKeys`. Verify the actual tested revision, producer and assignment. Allow empty package digests only for jobs independent of packaged assets. |
| Key | Ordered tuple `(suite, caseId, seed, host, profile, runner, step, variant)`. Map [oracle](acceptance/oracle.md) descriptor `id` to `caseId`. Distinguish local, D1 and DO, both JVM settings, controls and product, ordered steps and variants such as TFM, language, RID and mode. Use `none` and seed or step 0 where inapplicable. |
| Result | Key fields plus `surfaceIds`, `reviewKeys`, `featureIds`, `expected`, `observed`, `stage`, `dispatches`, `durationMs`, `verdict` and `evidenceDigests`. Resolve expectations independently from frozen inputs. Keep original comparisons and approved reasons for differences. Record exact provider counts including zero for pre-dispatch refusals. |

Partition expected keys into nonempty disjoint shards. Recompute their union independently at the join. Missing, duplicate, stale, unexpected, skipped, cancelled and inconclusive results fail. Resolve `reviewKeys` through the [surface protocol](acceptance/surface.md). Retain each observed step, including every [state control](acceptance/edge-cases.md) step. A tested refusal qualifies only its declared negative key. Keep the first failing seed and minimized reproducer.

## Build one candidate set

[Packages.cs](https://github.com/NeuSharp/Kx/blob/cc7271ba1f76bded94879bd1c0ef5a6f3ae78ac8/eng/Kx.Build/Packages.cs) uses a net11.0 application. [PackageVerifier.cs](https://github.com/NeuSharp/Kx/blob/cc7271ba1f76bded94879bd1c0ef5a6f3ae78ac8/eng/Kx.Build/PackageVerifier.cs) expects `lib/net11.0`. Preserve both for ordinary products. SQ-PACKAGE supplies kind-specific checks in `eng/Kx.Build/Sqlite/Packaging/`. Use the same code for local rehearsal and `sqlite-pack.yml`.

1. Require all five SQLite sources to evaluate as non-packable by default. Assert `Projects.Resolve` rejects each key. Only the three libraries and completed tool may opt in with `SqliteRehearsal=true` for a private prerelease. Keep the generator non-packable. Scope the opt-in to the exact rehearsal version pattern with no release properties set. Guard the five IDs in release resolution even when an ambient property requests packing. Reject attempts to route these candidates through publication. Preserve approved historical builds and normal package validation.
2. On one clean tested revision use `0.0.0-ci.<run>.<attempt>`, generated from Actions run ID and attempt or the existing local NUKE convention. Clear inherited `VERSION` from child processes. Generate `obj/rehearsal/README.md` per deliverable from metadata and the tested example. Set `PackageReadmeFile=README.md` and explicitly include this generated item with `Pack=true` and `PackagePath=/`. Retain the existing single LICENSE item. Require MIT metadata, nonempty description, matching repository URL and commit, XML docs, portable symbols and source linkage.
3. Pass `-p:Configuration=Release`, `-p:SqliteRehearsal=true` and `-p:Version=<candidate>` to restore, build and pack only in this isolated SQLite graph. Restore locked from the shared tests and check each source target's assets. Build the complete projects with `--no-restore`, including both multi-target libraries' full framework lists. Building only the net11.0 test executable can omit the guest target. Run the selected tests against this build. For each of the four IDs invoke `dotnet pack src/<ID>/<ID>.csproj -c Release --no-build -o <feed>` with the same properties. Keep one candidate set per integrated run.
4. Verify exactly four `.nupkg` and four `.snupkg` files. Record ID, version, commit, SHA-256 and NuGet content hashes (base64 SHA-512 for unsigned candidates). Reject duplicate paths, loose sibling binaries, machine-local references and undeclared dependencies. Require library DLL and XML per `lib/<TFM>/` and corresponding PDB in the symbol archive. Check internal dependency lower bounds against the candidate version and exact resolutions in staged consumers.

| Package | Assets and dependencies |
| --- | --- |
| Core | `net10.0` and `net11.0`, no runtime package dependency. Include `analyzers/dotnet/cs/Kx.Sqlite.Generator.dll` from the Release netstandard2.0 build with required private analyzer helpers. Exclude compiler assemblies and a standalone generator package. |
| Local | `net11.0` with core and Microsoft.Data.Sqlite 11.0.1. Verify native assets for each tested RID after restore. |
| Cloudflare | `net10.0` and `net10.0-netwasm1.0` with core and SharpFlare 0.2.1 in both groups. Require `buildTransitive/Kx.Sqlite.Cloudflare.targets` and companion inputs. Activate the bridge only for guest applications. Inspect actual asset selection. |
| Tool | [DotnetTool](https://learn.microsoft.com/en-us/dotnet/core/tools/global-tools-how-to-create) with `tools/net11.0/any/DotnetToolSettings.xml` naming `kx-sqlite`, entry DLL, runtime config, deps file, XML, managed and native dependencies and corresponding tool PDB in symbols. Check bundled implementation dependencies directly. |

Stage each consumption test outside Kx with private `DOTNET_CLI_HOME`, `NUGET_PACKAGES` and `NUGET_HTTP_CACHE_PATH`. Copy SDK and central pins, enable locks, clear inherited feeds and [map](https://learn.microsoft.com/en-us/nuget/consume-packages/package-source-mapping) `Kx.*` to the verified candidate directory and `*` to nuget.org. Permit only the four candidate IDs under that prefix. Pin direct package versions exactly with `[version]`. Consumers using generation reference core directly. Refuse project references or workspace binaries on package paths.

Run `dotnet new tool-manifest` in the staged root and `dotnet tool install Kx.Sqlite.Tool --local --version <candidate> --source <feed>`. Verify the installed package hash and preserve the manifest. Keep separate reviewed baseline locks for the source-referenced bridge and the package smoke. Store the package smoke locks with its C# suite inputs so SQ-PACKAGE does not modify SQ-BRIDGE files. Materialize disposable app locks with `--force-evaluate` only to substitute new candidate identities. Compare those hashes against the feed and third-party versions and content hashes against reviewed locks. Reject any other dependency or asset drift. Restore locked in a fresh cache before the [installation cases](tasks/SQ-PACKAGE.md). Reuse the immutable bundle for [consumer](acceptance/consumer.md), [differential](acceptance/oracle.md) and [Worker](acceptance/wrangler.md) runs.

## Jobs and acceptance

Extend [ci.yml](https://github.com/NeuSharp/Kx/blob/cc7271ba1f76bded94879bd1c0ef5a6f3ae78ac8/.github/workflows/ci.yml) to include `sqlite` alongside `main` for pushes. Keep PR title edits, merge groups, manual dispatch, cancellation and full-history planning. Preserve the pre-SDK Markdown-only decision. On code changes `SelectProjects` emits the ordinary matrix, tooling flag, SQLite selection and required job plan. Use explicit conditions for empty partitions. Keep Actions pinned to immutable revisions, checkout credentials disabled and SQLite jobs read-only. Do not use the release workflow or pass publish credentials.

| Job | Inputs and boundary |
| --- | --- |
| Existing checks | Run `CheckTooling` and `LintWorkflows` when selected, security for code changes and `package.yml` for every ordinary module selected. Keep its trusted-revision checks, isolated consumption, platform monitor and cleanup. |
| SQLite baseline and producer jobs | Use the same tested Git SHA and pinned inputs. Run build, surface inventory, JVM profiles and direct controls independently where inputs permit. Each packet starts on its graph inputs and repeats with actual acceptance dependencies. |
| Package rehearsal | After source integration, `sqlite-pack.yml` runs `VerifySqlite --suite package` through NUKE with planned shard IDs. Produce the set once on Linux x64. Return an immutable artifact ID and digest manifest. Verify the run and artifact ID before download and every file digest, commit and package identity before use. Check desktop installation on Linux, Windows and macOS, and the packaged bridge on a supported host. |
| Application jobs | Once the candidate and frozen descriptors exist, run managed Linux, actual linux-x64 and osx-arm64 NativeAOT, local differential, D1 and DO lanes independently. Execute on each required RID with its own lock. Build the AOT Worker once and share its verified bytes with both HTTP lanes. A deferred runner cannot supply native evidence. |
| Join | SQ-DIFF closes local comparisons. SQ-WORKER consumes the shared sources and descriptors early, then joins both HTTP reports with the completed consumer and differential results. Run surface closure against final assemblies. SQ-ACCEPT reconciles all evidence last. A partial implementation reports its outstanding work separately. |

### Dispatch and reconciliation

Use small job outputs for selection flags, matrix entries and immutable artifact IDs. Store the complete selection and input hashes in a plan artifact. The C# runner reads `selection.json` at the input root with producer directories keyed by suite, mode and shard. Generate separate selections for expanded cases only after their required descriptor inputs are frozen. Attach each selection digest to its dependents. Reject a producer outside the plan or a mismatch between the staged selection and the adapter's independently computed roster.

* The package workflow accepts the tested commit, private version and plan artifact ID. Its `pack` shard builds and verifies the four pairs. Its `linux-x64`, `win-x64`, `osx-arm64` and `bridge` consumption shards require that same candidate artifact. They never repack. Return the candidate and evidence IDs only after the workflow's required jobs succeed.
* The consumer and differential producers freeze shared sources and generated cases before local comparisons. The Worker build needs those inputs and the candidate. D1 and DO consume the same verified Worker bundle in separate directories. Enable each job with its first real producer. Preserve the distinct execution and acceptance dependencies in the [packet graph](implementation-graph.json).
* The join downloads outputs by ID into disjoint directories, verifies hashes and collects the original selection and all dependent selections under one root. Run `VerifySqlite --suite all --inputs <root>` on a complete integration. For an incremental PR run only the enabled gates and publish the outstanding roster. No coordinator may recreate a missing assigned result to mask a failed job.

### Minimum SQLite control

SQ-LOCAL supplies a Linux x64 control harness. SQ-DIFF reuses it to compare the bundled 3.53.4 engine with a separate copy of the managed app using SQLite 3.45.0. Verify the [amalgamation archive](https://sqlite.org/2024/sqlite-amalgamation-3450000.zip) SHA-256 `bde30d13ebdf84926ddd5e8b6df145be03a577a48fd075a087a5dd815bcdf740` and `sqlite3.c` against the [release SHA3-256 and source ID](https://www.sqlite.org/releaselog/3_45_0.html). From the C# adapter invoke the compiler in the extracted directory with these [options](https://sqlite.org/compile.html).

```text
cc -O2 -fPIC -shared -DSQLITE_ENABLE_FTS5 -DSQLITE_ENABLE_RTREE -DSQLITE_ENABLE_MATH_FUNCTIONS sqlite3.c -o libe_sqlite3.so -lm -ldl -lpthread
```

Replace only the selected linux-x64 native asset in the disposable control output. In a new process assert `sqlite_version()`, `sqlite_source_id()`, compile options and feature probes through the loaded provider before replay. Record compiler and binary digests. Keep the original package, shared cache and Worker unchanged.

### Final verdict

Keep `CI / Verification` with `always()` and explicit results from every planned job. A successful plan is mandatory. For a Markdown-only change require all build, test and security jobs skipped as planned. For code require success on every selected job and permit a skip only for an explicitly unselected partition. Add all SQLite dependencies to the final job and require its evidence reconciliation when selected. Reject missing, stale, failed, cancelled, unexpectedly skipped or timed-out work.

The [local protocol](acceptance/local.md) is mandatory inside the existing suites. SQ-CI discovers every per-packet local-controls.json, validates its closed schema and ownership and checks the baseline feature, host, variant and comparison keys. Each owner registers cases through the shared adapter. Stage frozen inputs inside Kx. A build may never read a sibling checkout. Do not add a parallel product runner. Give full measurement jobs exclusive runner time, with raw controls and product variants in the same job. Run other independent jobs concurrently.

Require 351 per-profile decisions including all 64 conditional cells, 126 comparison records plus their individual variants, the 81 direct case IDs and 80 hosted state variants, 256 initial compositions and their faulty variants, and the full NC, BC, call, payload and timing protocols. Do not double-count shared references or treat failed raw SQL as a typed refusal. Include expected failure of each corrupted corpus, missing producer and changed policy in the NUKE self-tests.

Full acceptance requires all 26 packets on one tested revision, the 31,732 baseline review keys plus discoveries, all 117 features, all 69 local controls including 117 multi-step observations and corresponding host decisions. Unresolved SQLite-capable members, missing eligible transitions, unsafe approximations and unexplained differences block closure. Report local Wrangler evidence separately from deployed behavior. No release, tag, remote mutation or deployment is part of this rehearsal.
