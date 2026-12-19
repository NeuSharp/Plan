# Product verification in NeuSharp/Kx

Use this specification when implementing [SQ-BUILD](tasks/SQ-BUILD.md), [SQ-CI](tasks/SQ-CI.md), [SQ-PACKAGE](tasks/SQ-PACKAGE.md) and [SQ-ACCEPT](tasks/SQ-ACCEPT.md). The `eng/sqlite` commands describe future entry points in a separate Kx checkout. Plan and Design run [Python document checks](../../eng/ci/README.md).

## Choose the integration path

The reviewed base is [Kx d047eb8](https://github.com/NeuSharp/Kx/tree/d047eb8404c27e295b2c7e400b0ce8f1f969757d). From a fresh Kx clone, record the full implementation base, read its instructions and compare the files below. Use a topic branch from the current main when authorized. Preserve the actual base's checks and resolve any new discovery rules before adding projects.

```sh
base=$(git rev-parse origin/main)
git diff d047eb8404c27e295b2c7e400b0ce8f1f969757d "$base" -- \
  AGENTS.md CONTRIBUTING.md .github Kx.slnx global.json NuGet.config \
  Directory.Build.props Directory.Build.targets Directory.Packages.props src tests
```

**Registry base.** At the reviewed revision [ci.yml](https://github.com/NeuSharp/Kx/blob/d047eb8404c27e295b2c7e400b0ce8f1f969757d/.github/workflows/ci.yml) equates source project names with the release registry. Keep registry keys equal to the release selector. In `.github/ci/sqlite/projects.json` enumerate the five exact `src/<ID>/<ID>.csproj` paths from SQ-BUILD and their kinds. Require the discovered source paths to equal the disjoint union of that list and the registered paths. For every candidate verify evaluated Release properties and references, default non-packability and its rehearsal behavior. Keep the original rehearsal matrix restricted to registered packages. Add a separate SQLite lane on every existing CI trigger. No change to the publication selector, tags or Hello.

**MSBuild discovery base.** The separate [Kx topic at 65be1fb](https://github.com/NeuSharp/Kx/tree/65be1fbb4662b646e24a7fcddf00ba5793ef249b/.github/ci) illustrates this path. Use it only if those changes reach the chosen base. Do not recreate `products.json`. Use `projects.mjs`, `select.mjs` and the base's active package workflow. MSBuild remains authoritative.

1. Extend discovery for just the five named SQLite sources. Validate the one shared `tests/Kx.Sqlite.Tests` project once, require direct references to all five sources and include its other source references as test dependencies for each member. Keep the ordinary one-to-one rule elsewhere. The only extra applications allowed outside `Kx.slnx` are the exact fixture paths registered with their suite. Compare tracked project files to the union of solution and approved fixture paths, rejecting overlaps, unknowns and duplicates. Never exempt `tests/sqlite/**` as a group.
2. Preserve PR title validation, edits, direct owners and affected dependents. Use `[all]` for the initial shared integration. Run the existing selector before splitting its output. Pass only ordinary modules to the existing package matrix. When at least one SQLite member is selected, run the shared test project and SQLite lanes once for that selection. Skip a matrix only on an explicitly empty partition. Keep the existing Markdown-only fast path. Require success for every selected job.
3. Test release resolution with default MSBuild properties. All five SQLite IDs must fail resolution as non-publishable. Confirm normal package resolution, historical tag fixtures and platform rechecks still pass. Keep rehearsal properties scoped to the private pack process.

For project classification use `dotnet msbuild "$project" -nologo -p:Configuration=Release -getProperty:MSBuildProjectName,PackageId,TargetFramework,TargetFrameworks,IsPackable,IsTestProject,PackAsTool,ToolCommandName -getItem:ProjectReference`. Repeat with `-p:SqliteRehearsal=true` and for each inner `-p:TargetFramework=<tfm>`. Compare these edges with [SQ-BUILD](tasks/SQ-BUILD.md). Reject missing, duplicate and unknown sources or a wrong kind, including accidental packability of the analyzer. Before the tool entry point lands, expect a non-packable library in both evaluations.

On either base land source discovery and the first compiling solution together. SQ-CI owns workflow routing, SQ-BUILD owns the solution, central properties, six projects and their locks. The fixture owners lock external applications independently. Keep code, tests and XML comments in English.

## Bootstrap and test discovery

Use `global.json` SDK 11.0.101, Microsoft.Testing.Platform, MSTest 4.5.3, .NET 10 targeting assets and the language matrix from [consumer](acceptance/consumer.md). Keep warnings as errors. Run from the physical checkout path, avoiding different symlink spellings for the same restore directory. The first BUILD and CI tasks can run these checks before the router is complete.

```sh
set -eu
test "$(dotnet --version)" = 11.0.101
dotnet restore Kx.slnx --locked-mode
dotnet format Kx.slnx --verify-no-changes --no-restore
dotnet build Kx.slnx -c Release --no-restore
dotnet test --solution Kx.slnx -c Release --no-build --minimum-expected-tests 1
bash .github/ci/tag.test.sh
node --test .github/ci/*.test.mjs
```

Use the packet ID as the MSTest category, for example `[TestCategory("SQ-BUILD")]`. Assign unique display names per row within the packet and declare them in its case inventory. From a Release build run the same selection twice, first for discovery, then execution. Set `OUT` to a private empty absolute directory.

```sh
packet=SQ-BUILD
project=tests/Kx.Sqlite.Tests/Kx.Sqlite.Tests.csproj
dotnet test --project "$project" -c Release --no-build --list-tests json \
  --filter "TestCategory=$packet" > "$OUT/discovery.json"
dotnet test --project "$project" -c Release --no-build --minimum-expected-tests 1 \
  --filter "TestCategory=$packet" --report-trx --coverage \
  --coverage-output-format cobertura --results-directory "$OUT"
```

Check `testContainers[].tests[]` against the declared display names. Join `uid` to TRX `UnitTestResult.testId` within this build. Require one Passed result per discovered row, matching counters, successful process exit and nonempty Cobertura evidence. Compare unfiltered discovery with the union of packet inventories so an uncategorized row cannot disappear. Apply the same inventory discipline to compiler, Java, native and HTTP drivers with their own result formats. Redact paths, machine names, parameters, secrets and bookmarks from published reports.

## Runner and evidence

Implement `python3 eng/sqlite/verify.py --suite NAME`. The router owns a checked-in roster from the [26 packets](implementation-graph.json), the reviewed Plan and Design revisions and input hashes. Copy the required pinned machine inputs during integration and compare them to the Git objects before approving a pin change. No sibling checkout is needed in ordinary Kx CI.

* Resolve `eng/sqlite/suites/<lowercase packet suffix>/` by explicit ID. Map `differential` to `diff` and `wrangler` to `worker`. Require `--mode inventory` or `--mode closure` for `surface`. Each directory supplies `suite.json` with packet ID, modes, required producer outputs, profiles, fixture paths, test names and case registries, plus `run.py`. Invoke the adapter through the running Python interpreter with `--manifest PATH --output DIR`. Require exit zero and a result file. Registration, selection and verdicts stay in the router.
* Support `--list` for machine-readable selection, `--case ID` for diagnosis, `--output PATH` for an empty private directory and repeatable `--inputs DIR` for immutable producer bundles. Default to a fresh private output root and print its path. Resolve missing producer inputs by running the indicated producer once on a compatible host or fail with the missing producer and profile. Never search old build directories. A filtered run cannot qualify a packet.
* A full `--all` run includes both surface modes and the final reconciliation. The job plan must use the full required host matrix even if generated case rows are only available after the producers run. Use `--list --all` to plan host jobs, then `--suite NAME --shard ID` for each planned assignment. Collect their bundles with `--all --inputs DIR` on the coordinator. Do not rerun independent consumers on that coordinator. For partial implementation SQ-CI explicitly enables each suite with its first integrated adapter. An unimplemented suite remains pending. Removing an enabled suite, requesting an absent suite or claiming `--all` while any packet is pending fails.
* Before execution, freeze each producer's input hashes and expected rows. Generate deterministic case rosters before any result comparison. Carry the same roster into all dependent jobs. Use read-only inputs and separate writable checkouts, package caches, generated files, databases, ports, object names and report directories per writer. A new producer digest invalidates every downstream consumer.

### Bundle format

Write `manifest.json`, `results.jsonl` and a relative `evidence/` tree per shard. Use UTF-8, SHA-256 of file bytes and normalized relative paths. Reject absolute paths, traversal, duplicate JSON keys and unexpected fields. For the corpus hash, sort by UTF-8 path and hash concatenated `path + NUL + lowercase file hash + LF` records. Include generated descriptors and fixture inputs in that inventory.

| Record | Required fields and reconciliation |
| --- | --- |
| Manifest | `sourceCommit`, `planCommit`, `designCommit`, `corpusSha256`, `packageDigests`, `toolchain`, `suite`, `mode`, `shard`, `inputDigests`, `expectedKeys`. Verify source and producer identity against the coordinator's plan. Empty package digests are legal only before packaging or for jobs independent of those packages. |
| Key | Ordered tuple `(suite, caseId, seed, host, profile, runner, step, variant)`. Map [oracle](acceptance/oracle.md) descriptor `id` to `caseId`. Distinguish local, D1 and DO, both JVM settings, direct control and product runs, step order and variants such as TFM, language, RID and mode. Use explicit `none` and seed or step 0 when inapplicable. A native result cannot fill a managed key. |
| Result | Key fields plus `surfaceIds`, `reviewKeys`, `featureIds`, `expected`, `observed`, `stage`, `dispatches`, `durationMs`, `verdict` and `evidenceDigests`. Resolve expectations independently from the frozen input. Preserve raw comparisons and reviewed reasons for allowed differences. Require exact provider counts including zero for pre-dispatch refusals. |

Plan a nonempty, disjoint partition of the expected keys. Recompute the union independently when joining reports. A missing, duplicate, stale, unexpected, skipped, cancelled or inconclusive case fails the selected gate. Resolve `reviewKeys` through the [surface protocol](acceptance/surface.md). Retain one evidence row for each observed step, including every [state control](acceptance/edge-cases.md) step. A tested capability refusal qualifies only its declared negative key. Keep the first failing seed and minimized reproducer.

## Build one candidate set

Use a clean integrated source revision. [Hello's package verifier](https://github.com/NeuSharp/Kx/blob/d047eb8404c27e295b2c7e400b0ce8f1f969757d/.github/ci/verify-package.cs) assumes `lib/net11.0`. Its [consumer](https://github.com/NeuSharp/Kx/blob/d047eb8404c27e295b2c7e400b0ce8f1f969757d/.github/ci/consume.sh) stages one package. SQ-PACKAGE supplies a separate verifier, external consumers and reusable `sqlite-pack.yml` workflow. Never give them publish credentials.

1. Generate `obj/rehearsal/README.md` per deliverable from its metadata and tested example. Set `PackageReadmeFile=README.md` and explicitly include the generated file with `Pack=true` and `PackagePath=/`. An item update alone misses files outside the default glob. Include the root LICENSE once, accounting for any inherited `Directory.Build.targets`. Require MIT metadata, a nonempty description, matching repository URL and source commit, XML docs, portable symbols and source linkage.
2. Use one version `0.0.0-ci.<run>.<attempt>` throughout restore, build and pack. Supply positive integers for `RUN` and `ATTEMPT` and an empty absolute `FEED`. Use [MSBuild pack items](https://learn.microsoft.com/en-us/nuget/reference/msbuild-targets) to carry the analyzer and bridge. Build once before packing.

```bash
set -euo pipefail
unset VERSION
candidate="0.0.0-ci.$RUN.$ATTEMPT"
props=(-p:Configuration=Release -p:SqliteRehearsal=true "-p:Version=$candidate")
dotnet restore Kx.slnx --locked-mode "${props[@]}"
dotnet build Kx.slnx --no-restore "${props[@]}"
for id in Kx.Sqlite Kx.Sqlite.Local Kx.Sqlite.Cloudflare Kx.Sqlite.Tool
do
  dotnet pack "src/$id/$id.csproj" -c Release --no-build "${props[@]}" -o "$FEED"
done
```

3. Inspect exactly four `.nupkg` and four `.snupkg` files. Record SHA-256, NuGet content hashes (base64 SHA-512 of each unsigned candidate), ID, version and commit. Reject duplicate paths, loose project binaries, machine-local references and undeclared dependencies. Require each library's DLL and XML under each specified `lib/<TFM>/` and corresponding PDB in the symbol archive. Compare internal dependency lower bounds to the candidate version and verify exact resolution in consumers.

| Package | Assets and dependency checks |
| --- | --- |
| Core | `net10.0` and `net11.0`, no runtime package dependency. Include `analyzers/dotnet/cs/Kx.Sqlite.Generator.dll` from the Release netstandard2.0 build with required private analyzer helpers. Exclude compiler assemblies and a standalone generator package. |
| Local | `net11.0` with core and Microsoft.Data.Sqlite 11.0.1. Verify native assets for each tested RID after restore. |
| Cloudflare | `net10.0` and `net10.0-netwasm1.0` with core and SharpFlare 0.2.1 in both groups. Require `buildTransitive/Kx.Sqlite.Cloudflare.targets` and its companion inputs. Activate bridge generation only for guest applications. Inspect actual guest asset selection. |
| Tool | [DotnetTool](https://learn.microsoft.com/en-us/dotnet/core/tools/global-tools-how-to-create) with `tools/net11.0/any/DotnetToolSettings.xml` naming `kx-sqlite`, entry DLL, runtime config, deps file, XML, managed and native dependencies and corresponding tool PDB in symbols. Validate dependencies against the bundled implementation and deps file. The SDK suppresses tool dependency groups. |

4. In a new directory outside Kx, set private `DOTNET_CLI_HOME`, `NUGET_PACKAGES` and `NUGET_HTTP_CACHE_PATH`. Copy SDK and central pins, enable locks, clear inherited feeds and [map](https://learn.microsoft.com/en-us/nuget/consume-packages/package-source-mapping) `Kx.*` only to the verified candidate directory and `*` to nuget.org. Allow only the four candidate IDs under that prefix. Use exact `[version]` pins for package consumers and direct core references for generation. Verify no project references, cached fallback or unapproved third-party drift.
5. Run `dotnet new tool-manifest` in the staged root and `dotnet tool install Kx.Sqlite.Tool --local --version "$candidate" --source "$FEED"`. Record the generated manifest and verify the tool package hash. For each app restore with `--force-evaluate` only in the disposable fixture to substitute the new candidate identities. Compare candidate hashes against the feed and external coordinates and content hashes against the reviewed lock, then restore with `--locked-mode` in a fresh cache. Fail changes to dependencies or asset groups outside those candidate substitutions. Reject drift before running the [package cases](tasks/SQ-PACKAGE.md). Reuse this bundle for [consumer](acceptance/consumer.md), [differential](acceptance/oracle.md) and [Worker](acceptance/wrangler.md) runs.

## Jobs and acceptance

| Job | Inputs and boundary |
| --- | --- |
| Baseline, surface inventory, Java and direct controls | Start independently with the same checkout and pinned inputs. Run both jOOQ profiles. Freeze the member and test inventories before dependent comparisons. |
| Per-packet suites | Run isolated checks as soon as start inputs exist. Repeat with actual acceptance dependencies. Include real database tests where applicable. |
| Package rehearsal | Build on Linux x64 after source integration. Distribute one immutable candidate set by artifact ID and digest. Validate desktop installation on Linux, Windows and macOS. |
| Managed and native consumers | Run managed on Linux and NativeAOT on linux-x64 and osx-arm64 concurrently. Require execution on each matching RID and its reviewed lock. An unassigned macOS runner supplies no native evidence. |
| Differential, D1 and DO | Freeze portable queries and seeds before comparisons. Run local comparisons and both local Wrangler profiles in parallel once the package and shared inputs exist. Verify the actual C# Worker AOT module and pinned tools per the [HTTP protocol](acceptance/wrangler.md). |
| Surface closure and acceptance | Reconcile final assemblies, [member and transition witnesses](acceptance/surface.md), consumer matrix, JVM controls, local comparisons and both HTTP reports. No Java dependency in any deployed artifact. |

### Minimum SQLite control

SQ-LOCAL supplies a Linux x64 control harness in its suite. SQ-DIFF reuses it for the packaged managed comparison against both the untouched bundled 3.53.4 engine and a separate copy of the app using SQLite 3.45.0. For the latter verify the [amalgamation archive](https://sqlite.org/2024/sqlite-amalgamation-3450000.zip) SHA-256 `bde30d13ebdf84926ddd5e8b6df145be03a577a48fd075a087a5dd815bcdf740`, then verify `sqlite3.c` against the [release SHA3-256 and source ID](https://www.sqlite.org/releaselog/3_45_0.html). Compile in the extracted amalgamation directory with the [declared options](https://sqlite.org/compile.html).

```sh
cc -O2 -fPIC -shared -DSQLITE_ENABLE_FTS5 -DSQLITE_ENABLE_RTREE \
  -DSQLITE_ENABLE_MATH_FUNCTIONS sqlite3.c -o libe_sqlite3.so -lm -ldl -lpthread
```

Replace only the selected linux-x64 native asset in the isolated control output. Start a new process. Assert `sqlite_version()`, `sqlite_source_id()`, compile options and feature probes through the loaded provider before replay. Record compiler and binary digests. Never modify the package, shared cache or Worker. A second run on the bundled engine cannot stand in for the floor.

### Final verdict

Keep `CI / Verification` running with `always()`. Validate the plan, original Kx jobs and every selected SQLite job against explicit outcomes, including any deliberate non-selection. A green partial implementation cannot certify full acceptance. SQ-ACCEPT requires every registered product packet and profile on one revision, zero unresolved SQLite-capable members, missing eligible transitions, unsafe approximations or unexplained differences. Report local Wrangler coverage separately from deployed service behavior. No release, tag, remote mutation or deployment is part of this work.
