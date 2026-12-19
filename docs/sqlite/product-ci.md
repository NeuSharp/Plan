# Product verification in NeuSharp/Kx

This is the build and test specification for SQ-CI, SQ-PACKAGE and SQ-ACCEPT. The current Plan and Design workflows are [fast Python document checks](../../eng/ci/README.md). All `eng/sqlite` commands below are future Kx entry points. They run in a separate product checkout.

## First integration

Start from [Kx d047eb8](https://github.com/NeuSharp/Kx/tree/d047eb8404c27e295b2c7e400b0ce8f1f969757d) as the review reference. Diff it against the chosen implementation base, retaining its required checks, formatting, central package management, lockfiles and existing package consumers. Preserve `global.json` SDK 11.0.101, warnings as errors, Microsoft.Testing.Platform and MSTest 4.5.3 for the baseline. Use .NET 10 targeting assets for shared paths and language modes from [consumer](acceptance/consumer.md). The worker SDK, package and guest target must be resolved exactly as in [Wrangler](acceptance/wrangler.md). Do not assume the .NET host SDK chooses the guest TFM.

[Existing ci.yml](https://github.com/NeuSharp/Kx/blob/d047eb8404c27e295b2c7e400b0ce8f1f969757d/.github/workflows/ci.yml) compares **every** source project with the release registry and product selector. [build.yml](https://github.com/NeuSharp/Kx/blob/d047eb8404c27e295b2c7e400b0ce8f1f969757d/.github/workflows/build.yml) assumes a single selected library and one matching test project. [verify-package.cs](https://github.com/NeuSharp/Kx/blob/d047eb8404c27e295b2c7e400b0ce8f1f969757d/.github/ci/verify-package.cs) expects net11.0 assets and [consume.sh](https://github.com/NeuSharp/Kx/blob/d047eb8404c27e295b2c7e400b0ce8f1f969757d/.github/ci/consume.sh) copies a single package. The first project additions and CI classification must therefore land together.

* SQ-CI adds `.github/ci/sqlite/projects.json` assigning the exact five source paths to core, local, Cloudflare, bundled analyzer and local tool. Enforce equality between discovered project paths and the disjoint union of existing release projects and these five candidates. Validate packability and kind. Test unknown, missing, duplicate and misclassified libraries. Do not prune projects with a wildcard. Keep the existing release selector and tag logic for released libraries, including Hello. The SQLite rehearsal has no publish credentials.
* SQ-BUILD owns central and project edits for the full program. Keep the tool buildable as a library until the SQ-SCHEMA entry point exists. Move to a packed local tool with `ToolCommandName=kx-sqlite` then. Include all newly required lockfiles, per-host for the guest. Analyzer assets are build-time only. Refresh locks intentionally via `dotnet restore Kx.slnx --force-evaluate` and inspect the entire diff. A CI job uses locked restore.
* SQ-CI supplies the first router and SQ-BUILD a smoke suite. Run the following baseline in both tasks, independent of whether the full router has landed. From the first integration onward the wrapper must also reproduce it.

```sh
dotnet restore Kx.slnx --locked-mode
dotnet format Kx.slnx --verify-no-changes --no-restore
dotnet build Kx.slnx -c Release --no-restore
dotnet test --solution Kx.slnx -c Release --no-build --minimum-expected-tests 1
bash .github/ci/tag.test.sh
node --test .github/ci/*.test.mjs
```

## Runner and ownership

Implement `python3 eng/sqlite/verify.py --suite NAME`. Resolve `eng/sqlite/suites/<packet-suffix-lowercase>/` by explicit ID. Map `--suite differential` to the `diff` directory and `--suite wrangler` to `worker`. All other suite names match their directories. Support `--suite surface --mode inventory` and `--suite surface --mode closure`. Accept a case ID filter for developer diagnosis only, `--list` for exact selection, `--all` for a complete integrated run and `--output PATH` for a private empty output root. Reject duplicate registrations, absent suites, stale inputs and unknown names. An incomplete checkout can run individual completed suites. It must report full acceptance as pending until all suites exist.

Each packet registers required profiles, input artifacts, cases and a command adapter. A suite may consume read-only fixture files from another owner. Only the producer changes them. For MSTest, emit a TRX report and reconcile the discovered and executed test IDs against the suite inventory. A minimum test count is only a smoke check. Test logs must redact parameter contents, environment secrets and bookmarks. Store failures as small reproductions and explicit evidence, with no credentials, remote data or developer paths.

| Parallel inputs and jobs | Trigger and gate |
| --- | --- |
| Build, surface inventory, Java oracle, host capability probes | Start independently against the same source, pinned Design and checked-in corpus. Seal the identity of the protocol and every output. Oracle uses [two jOOQ profiles](acceptance/oracle.md). |
| Compiler and SQL suites | Run per packet with isolated data after its start inputs. Use actual provider tests in addition to mocks. Repeat after integration of its additional acceptance dependencies. |
| Package rehearsal | Build the complete dependency set once after product integration. Give all consumers the same digest-verified package set. |
| Managed, NativeAOT, differential, D1 and DO | After package and case inputs are ready, execute on independent hosts or process shards. The Worker can consume frozen shared sources before managed and native runs finish. Acceptance waits for all producer reports. Never share a mutable NuGet cache, bind port, object namespace or SQLite directory across writers. |
| Surface closure and final verification | Join the [member and transition ledger](acceptance/surface.md), [compiler evidence](acceptance/consumer.md), [differential results](acceptance/oracle.md) and [both HTTP profiles](acceptance/wrangler.md). Reconcile against the required manifest independently of job completion order. |

## Packaging and application gates

1. Use an isolated rehearsal version such as `0.0.0-ci.<run>.<attempt>` and a clean commit. Set the same version at restore, build and pack. Verify every internal dependency resolves to that exact version. Run `dotnet pack src/<ID>/<ID>.csproj -c Release --no-build -p:Version=<version> -o <feed>` for core, local, Cloudflare and tool. No standalone generator package. Reject accidental dependencies on loose sibling projects. Keep generated sources and experimental binaries out of the deliverables.
2. Inspect NuGet metadata, hashes, repository revision, license, README, symbols and source linkage. For core check both net10.0 and net11.0 and the analyzer assembly. For local check net11.0 and provider dependencies. For Cloudflare inspect desktop and `net10.0-netwasm1.0` guest assets and companion build targets. For the tool check `DotnetTool` package type and command under `tools/net11.0/any`. Never apply a desktop-only library check to a tool. Verify the package does not reference a build-machine file. Require clean cache consumer restores with the four exact IDs mapped to the private feed and external dependencies mapped to the ordinary NuGet source.
3. Use a separate reusable SQLite rehearsal called by the Kx CI workflow. Preserve all existing branch, platform and security gates. Require a managed Linux build, the minimum SQLite control engine, bundled 3.53.4 baseline and an actual osx-arm64 NativeAOT consumer matching the research host. Add a Linux native run with matching RID lock. An unavailable native worker cannot certify a successful native test. Run the HTTP suite with pinned Wrangler on a supported host, both D1 and SQLite DO local. Lock and report Node, npm, Wrangler, Miniflare, workerd, compatibility date, SharpFlare, NetWasm, SDK and Wasm digest.
4. Run the generator and consumer matrix through `--suite consumer`. Run the actual AOT Worker through `--suite wrangler`. Use the exact [protocol and transport cases](acceptance/wrangler.md). A replay of upstream SQL in a Worker is a separate control. Require a C# builder, typed projection and provider executor on the product path. No service credentials, `wrangler deploy`, publication or tag is part of this plan.

## Result contract

One manifest per run declares `sourceCommit`, `designCommit`, `corpusSha256`, `packageDigests`, `toolchain`, `suite` and `expectedKeys`. Generate the keys from the frozen case roster before execution. One result per key includes `caseId`, `profile`, `host`, `seed`, `surfaceIds`, `featureIds`, `expected`, `observed`, `stage`, `durationMs` and evidence hashes. Include an exact provider-call count for rejected operations. Compare structural, SQL, state and error outcomes according to the relevant suite. Only normalize documented host differences. Keep the original comparison and approved reason visible.

The final Kx job remains `CI / Verification` and runs even after failure. Require existing checks plus an exact match of selected SQLite jobs and successful reports. Missing, stale, duplicate, skipped, cancelled, inconclusive or unexpected cases fail. A tested capability refusal is a negative pass for that profile only. Keep a reproducible seed and minimized case on disagreement. Re-run consumers against the replacement digest. Qualification requires zero unresolved SQLite-capable members, unsupported approximations, missing eligible transitions and unexplained semantic deltas. Report coverage by host and operation, separately from testing on a deployed service.
