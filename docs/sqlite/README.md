# Kx.Sqlite implementation runbook

Start with the [evidence ledger](../../ledger/evidence/sqlite/handoff.md), the [pinned Design chapters](https://github.com/NeuSharp/Design/tree/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite) and [product CI](product-ci.md). This batch plans the product. Commands inside packets describe the Kx code and test runner to build. Commands below against Plan already run.

Read [local execution and optimization](acceptance/local.md) before dispatch. All local fixtures and decisions apply now. Deployed service measurements belong to a later phase.

## Boundary for this batch

[The seven-project contract](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/projects.tsv) keeps the two platform packages independent of SQL. Only the application joins the SQL executor to the concrete runtime. The [binding specification](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/runtime/cloudflare.md#binding-contracts) defines the handoff. Start with local SQLite, D1 and Durable Object SQLite only. Defer WebSocket and SignalR work until the Java implementation matures. A transport feasibility note grants no implementation scope.

The [portable proof](product-ci.md#portable-proof) uses only the six managed projects and five portable packages. Full verification also requires the separate SharpFlare package, source probes and the installed Worker. A future compiler change must pass the same SQL cases without changing the consumer.

## 1. Verify the starting point

Use Git, Python 3.11+ linked to SQLite 3.45.0+ with JSON, and adjacent full Git checkouts of Plan, Design and Kx for the cross-check. Ordinary document CI runs in Plan alone with Python. Start in a new working directory on the SSH machine with HTTPS credentials configured. Use the three `sqlite` branches. The verifier reads Git objects directly. Keep the document checkouts clean. Use the selected Plan revision's Design pin even if Design has advanced.

```sh
git clone --branch sqlite https://github.com/NeuSharp/Plan.git Plan
git clone --branch sqlite https://github.com/NeuSharp/Design.git Design
git clone --branch sqlite https://github.com/NeuSharp/Kx.git Kx
```

In an existing assignment, retain the verified Plan revision and local Kx work. For a new assignment select the current Plan `origin/sqlite` in a clean checkout. Run the following from the Plan root. Keep the printed Plan and Design SHAs with the handoff. For offline document replay omit the network fetches and verify both bundled `origin/sqlite` refs. Omit `--kx ../Kx` only when replaying documents without the product checkout.

```sh
git fetch origin sqlite
git merge-base --is-ancestor HEAD origin/sqlite
git rev-parse HEAD
git -C ../Design fetch origin sqlite
git -C ../Kx fetch origin main sqlite
pin="$(python3 -c 'import json; print(json.load(open("docs/sqlite/design-inputs.json"))["commit"])')"
git -C ../Design merge-base --is-ancestor "$pin" origin/sqlite
git -C ../Design switch --detach "$pin"
git -C ../Design rev-parse HEAD
python3 eng/ci/run.py --all
python3 eng/ci/graph.py --design ../Design --kx ../Kx --ready
python3 eng/ci/matrix.py --design ../Design --packet SQ-SELECT
review="$(mktemp -d)"
git -C ../Design archive "$pin" eng/surface docs/sqlite/surface docs/sqlite/contracts/index.json | tar -xf - -C "$review"
python3 "$review/eng/surface/queue_index.py"
```

Keep `$review` for this shell. The archive reads the exact verified Git tree. Each assigned packet prints its initial rows with the command under **Review inputs**. The three sources contain 25,679 runtime, 4,719 tooling and 1,334 manual keys. They belong to 14 initial review queues. The other packets own infrastructure, provider integration and independent verification. Use the [assignment protocol](acceptance/surface.md) to resolve actual owners and account for extensions. No design task is accepted by merely routing the keys.

Check [design-inputs.json](design-inputs.json) for the complete pin, revision, SHA-256 of each document, extractor and inventory, and the 117 feature → contract and packet assignments. The binding has state `integrated`. For a future change fetch the Design `sqlite` branch, compare all input hashes and use its reviewed integration commit. Update the pin, status, graph digest, links, packet inputs and handoff together. An integrated binding must be an ancestor of `origin/sqlite`. Requalify changed semantics before accepting dependent work. The product branch is [Kx sqlite](https://github.com/NeuSharp/Kx/tree/sqlite), created at [this baseline](https://github.com/NeuSharp/Kx/tree/cc7271ba1f76bded94879bd1c0ef5a6f3ae78ac8). Inspect its current instructions and diff before implementation. This handoff covers documentation only.

### Read the build contract before the first code change

Read [Kx AGENTS.md](https://github.com/NeuSharp/Kx/blob/cc7271ba1f76bded94879bd1c0ef5a6f3ae78ac8/AGENTS.md), the [Design NUKE contract](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/nuke.md) and [product CI](product-ci.md). Use the current `origin/sqlite` instructions and compare them to the reviewed revision. The optional `--kx` check verifies baseline ancestry, SDK, NUKE package, existing targets and the required check name by reading Git objects. It never executes Kx.

| Where to run | Existing command | What it verifies |
| --- | --- | --- |
| Plan or Design | `python3 eng/ci/run.py --all` | Document checks only. No .NET, Java or Worker required. |
| Plan | `python3 eng/ci/graph.py --design ../Design --kx ../Kx --ready` | Immutable Design inputs, Kx build baseline and ready tasks. |
| Kx | `dotnet run --project eng/Kx.Build -- InstallHooks` | Install and verify the three Git hook registrations once per clone with Git 2.54+. |
| Kx | `dotnet run --project eng/Kx.Build -- Verify` | Existing C# build host, tests and applicable package rehearsals. |

**Every packet's Exit command refers to future work in Kx.** SQ-CI adds `VerifySqlite` to that same host. Keep the C# adapters, self-tests and expected artifacts under the owner's write scopes. Do not add an alternative product runner. Use the configured SDK and central package management. Preserve the default `Verify`, project discovery through MSBuild, PR title scopes, downstream checks, Markdown-only behavior and isolated Git snapshots. Shared integration goes through a task branch and an English `[all]` PR to `sqlite`. Do not route a candidate to the release workflow.

### Verify a dispatch

Run the checks above first. For an offline Plan and Design bundle, use the verified bundle objects in place of the Design fetch. Fetch and inspect the real Kx base before integration. A frozen handoff describes the research revision. It never certifies progress on later product branches.

Start with an empty ledger only for the first assignment. Otherwise reconstruct it from verified packet reports or check a supplied ledger. Keep it outside all three trees. If no record is available, do not infer acceptance from the position of a packet in a group. From the Plan root run the first command for initial work. Use the second example only after SQ-BUILD has been accepted.

```sh
python3 eng/ci/dispatch.py --packet SQ-BUILD --packet SQ-CI --packet SQ-SURFACE --packet SQ-ORACLE
python3 eng/ci/dispatch.py --state "$WORK/tmp/accepted.json" --packet SQ-CORE --packet SQ-PORTS
```

Use exactly two JSON keys, `design` equal to the full Design SHA in [design-inputs.json](design-inputs.json) and `accepted` containing all accepted tasks including prerequisites. Each array element has exactly these fields.

| Field | Verified source |
| --- | --- |
| `id` | The unique packet ID and its actual Exit report. |
| `commit` | Full lowercase 40-digit Kx Git object ID of the accepted producer revision. Require the necessary input commits in the receiving branch with `git merge-base --is-ancestor`. |
| `pr`, `run` | Positive integer Kx PR and Actions run IDs. Check the PR targets sqlite, successful required jobs, source head, tested merge tree and artifact manifest. Distinguish the tested revision from a later squash. Revalidate changed trees. |
| `evidence` | Lowercase SHA-256 of the downloaded packet verdict file. Verify its inputs and linked artifact bytes. A green status alone is insufficient. |

The script checks shape, pin, duplicate IDs and dependency closure offline. It does not authenticate a report, grant permission or accept a task. Exclude stale entries and their dependents. Repeat `--packet` for starts only. One blocked member fails the batch. Recheck each separately and proceed with independent work. A packet in the same request cannot supply a completed prerequisite. Recheck the ledger before sign-off.

### Combine the first build and CI changes

SQ-CI integrates the first runnable branch from one agreed Kx base. If working separately, SQ-BUILD stages only its listed paths, checks new files and runs `git diff --cached --check` then `git diff --cached --binary --full-index --no-color --no-ext-diff HEAD -- > "$WORK/tmp/SQ-BUILD.patch"`. Transfer the patch, base, path list, SHA-256 and test notes through an authorized handoff. SQ-CI checks base, digest, content and exclusive paths including `git apply --stat`. Run `git apply --check --index` then `git apply --index` with the verified patch path. Preserve both authors' work on drift and regenerate against a common base. Never disable hooks or publish a partial bootstrap.

Stage all combined inputs and run the [bootstrap](product-ci.md#bootstrap-and-test-discovery), both packet exits and the isolated source check. Follow normal tooling and full verification, then verify the actual CI jobs on the joint PR. Record SQ-BUILD first and SQ-CI second, each with its own report. A patch or local rehearsal alone cannot establish either acceptance.

## 2. Start independent work

The [graph](implementation-graph.json) is the schedule. Each row links to the complete packet. **Start** requires the listed producer interfaces and inputs from accepted tasks. **Additional acceptance** permits development and isolated tests in parallel, then requires the listed integrated results before sign-off. Both sets must be satisfied for acceptance. A clean task fixture is sufficient for development before the additional dependencies arrive. Repeat the suite with the actual implementation before sign-off. The order below is one valid order of completion. It imposes no wave barrier.

| Packet | Deliverable | Start | Additional acceptance |
| --- | --- | --- | --- |
| [SQ-BUILD](tasks/SQ-BUILD.md) | Establish the Kx solution and restore boundaries | none | none |
| [SQ-CI](tasks/SQ-CI.md) | Build the parallel verification runner and result gate | none | SQ-BUILD |
| [SQ-SURFACE](tasks/SQ-SURFACE.md) | Resolve every JVM declaration and legal fluent transition | none | SQ-CI |
| [SQ-SCHEMA](tasks/SQ-SCHEMA.md) | Capture canonical SQLite schemas and migration history | SQ-BUILD | SQ-CI |
| [SQ-PORTS](tasks/SQ-PORTS.md) | Define the portable Cloudflare database ports | SQ-BUILD | SQ-CI |
| [SQ-BRIDGE](tasks/SQ-BRIDGE.md) | Qualify the SharpFlare and workerd interop boundary | SQ-PORTS | SQ-CI |
| [SQ-ORACLE](tasks/SQ-ORACLE.md) | Establish independent Java and SQLite expected outcomes | none | SQ-CI, SQ-SURFACE |
| [SQ-CORE](tasks/SQ-CORE.md) | Implement the immutable query model and SQLite compiler | SQ-BUILD | SQ-CI, SQ-SURFACE |
| [SQ-API](tasks/SQ-API.md) | Generate C# signatures, overloads and step transitions | SQ-CORE, SQ-SURFACE | SQ-CI |
| [SQ-LOCAL](tasks/SQ-LOCAL.md) | Implement the Microsoft.Data.Sqlite executor | SQ-CORE | SQ-CI |
| [SQ-D1](tasks/SQ-D1.md) | Execute prepared commands, atomic batches and sessions on D1 | SQ-CORE, SQ-PORTS | SQ-CI, SQ-BRIDGE |
| [SQ-DO](tasks/SQ-DO.md) | Execute object-local commands and callback transactions | SQ-CORE, SQ-PORTS | SQ-CI, SQ-BRIDGE |
| [SQ-MODEL](tasks/SQ-MODEL.md) | Provide model editing, settings, diagnostics and mocks | SQ-CORE | SQ-API |
| [SQ-EXPR](tasks/SQ-EXPR.md) | Build typed expressions, functions, aggregates and windows | SQ-API | SQ-LOCAL, SQ-ORACLE |
| [SQ-SELECT](tasks/SQ-SELECT.md) | Compose nested SELECT, CTE, grouping, set and pagination queries | SQ-API | SQ-EXPR, SQ-LOCAL, SQ-ORACLE |
| [SQ-DML](tasks/SQ-DML.md) | Implement mutations, conflict behavior and returned records | SQ-API | SQ-EXPR, SQ-SELECT, SQ-LOCAL, SQ-ORACLE |
| [SQ-DDL](tasks/SQ-DDL.md) | Implement SQLite schema, maintenance and extension statements | SQ-API | SQ-EXPR, SQ-SELECT, SQ-LOCAL, SQ-SCHEMA |
| [SQ-PARSER](tasks/SQ-PARSER.md) | Parse SQL, templates and custom query parts | SQ-CORE | SQ-EXPR, SQ-SELECT, SQ-DML, SQ-DDL, SQ-MODEL |
| [SQ-MAPPING](tasks/SQ-MAPPING.md) | Map results and implement record lifecycle operations | SQ-API | SQ-DML, SQ-LOCAL, SQ-MODEL |
| [SQ-GEN](tasks/SQ-GEN.md) | Emit incremental schema types, analyzers and AOT readers | SQ-SCHEMA, SQ-API | SQ-MAPPING |
| [SQ-TX](tasks/SQ-TX.md) | Compose transaction scopes, result callbacks and batch APIs | SQ-CORE | SQ-LOCAL, SQ-D1, SQ-DO, SQ-DML, SQ-MAPPING |
| [SQ-SERVICES](tasks/SQ-SERVICES.md) | Implement loader, formats, metadata and migration operations | SQ-MODEL | SQ-PARSER, SQ-TX, SQ-GEN, SQ-DDL |
| [SQ-PACKAGE](tasks/SQ-PACKAGE.md) | Rehearse package consumption and asset selection | SQ-BUILD | SQ-SERVICES, SQ-D1, SQ-DO |
| [SQ-CONSUMER](tasks/SQ-CONSUMER.md) | Qualify real consumers, schema drift and NativeAOT | SQ-SCHEMA, SQ-API | SQ-GEN, SQ-MAPPING, SQ-TX, SQ-PACKAGE |
| [SQ-DIFF](tasks/SQ-DIFF.md) | Differentially test generated complex compositions | SQ-ORACLE, SQ-CORE | SQ-SERVICES, SQ-TX, SQ-SELECT, SQ-PACKAGE |
| [SQ-WORKER](tasks/SQ-WORKER.md) | Exercise both Cloudflare bindings through the packaged AOT Worker | SQ-BRIDGE, SQ-ORACLE | SQ-D1, SQ-DO, SQ-TX, SQ-GEN, SQ-SELECT, SQ-PACKAGE, SQ-CONSUMER, SQ-DIFF |
| [SQ-ACCEPT](tasks/SQ-ACCEPT.md) | Reconcile all evidence and close the SQLite parity ledger | SQ-CI, SQ-SURFACE | SQ-CONSUMER, SQ-WORKER, SQ-DIFF |

Dispatch SQ-BUILD, SQ-CI, SQ-SURFACE and SQ-ORACLE immediately when product work begins. SQ-BUILD and SQ-CI collaborate on the first compiling integration. The CI owner delivers the NUKE target and build adapter interface first. BUILD can run the baseline commands independently. Send the frozen core model, provider interface and sink to the local, D1, DO, parsing, transaction, API and model owners as soon as their start inputs are available. In parallel the schema owner produces the schema fixture and SQ-PORTS freezes executable port contracts. After SQ-PORTS, start SQ-BRIDGE immediately. With SQ-CORE also accepted, start both SQL executors without waiting for the bridge. Publish shared test sources and case manifests before the native and Worker runners begin their final comparisons. A dependency on final signed results does not require serializing those builds.

```sh
# Example only, after these tasks have passed their own exit criteria
python3 eng/ci/graph.py --ready SQ-BUILD SQ-CI SQ-SURFACE SQ-ORACLE
```

Supply **all** accepted IDs on each invocation. The command is read-only. It rejects an impossible completed set. The first line of scheduling output identifies tasks eligible to start or continue. The next identifies tasks with all input dependencies met. Neither result grants a passing verdict.

### Avoid waiting on a downstream packet

A packet exit accepts only its own deliverables. Use these boundaries wherever a feature needs later integration. A complete product result always comes from the final source and package digests.

| Earlier owner | Deliver now | Downstream proof |
| --- | --- | --- |
| SQ-BUILD and SQ-CI | Land the compiling project graph, discovery rules and the minimal build adapter together. Until the NUKE suite exists, BUILD runs the exact commands in [bootstrap](product-ci.md#bootstrap-and-test-discovery). Re-run via VerifySqlite before closing CI. | Later edits to projects, targets or locks go through BUILD. Rerun affected gates including final solution and package checks. |
| SQ-SURFACE and SQ-ORACLE | Publish the reviewed assignment map and independent inputs, including required failures. Neither gate consumes Kx results. SQ-SCHEMA can prepare metadata from its initial queue while final transfers are reviewed. | Feature packets prove actual symbols and effects. SQ-ACCEPT joins their complete manifests, transfers and late discoveries. |
| SQ-SCHEMA | Hand off migrations, normalized snapshot, options, expected symbols and diagnostics. These are sufficient to start SQ-GEN. | Review per-file hashes during SQ-GEN integration with a second clean build. A mismatch reopens the affected owner. |
| SQ-CORE and SQ-API | Provide the execution port and compiler model, then compile interface signatures against test-only consumers. The core owns lease and transaction primitive interfaces. SQ-TX owns callback orchestration. | SQ-EXPR, SQ-SELECT, SQ-DML and SQ-DDL exercise their real compiler plus local rows before record mapping exists. SQ-MAPPING and SQ-GEN prove the corresponding typed objects. Repeat every positive signature on a package. |
| SQ-PORTS | Supply the managed contract, fake bindings, scripted failures and public API snapshot. The managed build can include empty SQL projects at bootstrap. No completed SQL implementation or Worker build is required for these traces. | SQ-BRIDGE replays the scripts on SharpFlare. SQ-D1 and SQ-DO test SQL policy independently, then require that real bridge for acceptance. |
| SQ-BRIDGE, SQ-D1, SQ-DO and SQ-LOCAL | Qualify actual raw provider operations and errors with prepared plans and a disposable source-referenced host. Reuse the bridge fixture for early hosted tests. | SQ-TX tests the integrated callback API. SQ-CONSUMER and SQ-WORKER qualify the packaged AOT binaries. A source fixture cannot satisfy these jobs. |
| SQ-DIFF and SQ-CONSUMER | Publish descriptors and shared sources before local/native runs. The Worker can consume the same immutable inputs concurrently. | SQ-WORKER joins both completed comparisons with the two actual HTTP reports. SQ-ACCEPT starts early only to build the checker. It signs off last. |

On the first implementation checkpoint run `python3 eng/ci/graph.py --ready SQ-BUILD SQ-CI SQ-SURFACE SQ-ORACLE` from Plan. Expect SQ-SCHEMA, SQ-CORE and SQ-PORTS to have all inputs. After SQ-CORE and SQ-PORTS also pass, SQ-BRIDGE, SQ-D1 and SQ-DO can start together. Only SQ-BRIDGE has all its inputs among those three. SQ-PACKAGE and SQ-ACCEPT can prepare harnesses only. Run the exact `dotnet run --project eng/Kx.Build -- VerifySqlite` invocation in each packet from the Kx root after SQ-CI implements the target. Record the accepting command, required upstream report hashes and newly unblocked tasks before moving on.

## 3. Work one packet

1. Read only the pinned inputs, shared root conventions and relevant acceptance pages first. Check the actual upstream descriptor, generics, annotation, dialect behavior and inherited call path through [surface closure](acceptance/surface.md). Work all owned declarations, including aliases and overloads. The behavior table is a minimum set of counterexamples. It cannot shrink the surface denominator.
2. Write only the listed files and subtrees. A trailing slash denotes exclusive recursive ownership. Every task owns a suite directory, MSTest directory, corpus fragment and optional per-member binding file. Non-API tasks with no assigned declarations leave the binding file absent. No shared source append lists. Use partial types and deterministic generated files rooted under the appropriate owner. Route a needed central change through its single owner, including project and lock changes after the initial build. Never hand-edit generated output.
3. Begin with a failing control, implement one legal path and its failure path, then expand the entire assigned set. Add an actual Java consumer, C# consumer, independent expected behavior and host decision where applicable. For SQL families include composition with a neighboring clause. For providers include failure after dispatch and new-request state verification. Run the named suite, validate every expected case key and report immutable inputs.
4. Keep separate writable build, restore, database, Wrangler and report directories per job. Consume verified artifacts read-only. Reject fixture substitutions in integrated runs. If an upstream output changes, invalidate the affected results and all reachable acceptance consumers. Keep independent work moving. Report an unavailable capability through a tested decision, never a green skip.

## 4. Prove completion

Apply the [oracle and generated-composition rules](acceptance/oracle.md), [compile and AOT matrix](acceptance/consumer.md) and [Wrangler protocol](acceptance/wrangler.md). Replay [vectors.json](acceptance/vectors.json) from a fresh copy of its fixture per case. Execute setup in order with SQLite autocommit enabled, bind the values in array order, compare ordered rows and exact storage classes. Translate transaction vectors to the provider's legal mechanism for positive cases and keep direct SQL denials as explicit negative cases. Link the resulting product manifests by vector ID. Independently constructed Kx queries must drive final product tests.

Replay the [32 multi-step scenarios](acceptance/edge-cases.md) from independent fixtures. The matching packet owns the C# witness, SQ-ORACLE owns the independent baseline and SQ-WORKER owns the adapted execution or demonstrated refusal on each hosted profile. Require an outcome for all 117 steps including post-failure checks. Use the [recorded host controls](research/edge-hosts.md) as the independent reference. Require actual packaged replays before product credit.

Only SQ-ACCEPT reconciles all required results and closes the [surface ledger](acceptance/surface.md). Record remaining gaps by member, feature, provider and observed behavior. An unresolved SQLite-capable API, unsafe approximation, edition mismatch with no equivalent control, skipped required target or untested behavior blocks the corresponding parity claim.
