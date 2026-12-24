# Document CI

Run from the repository root with Python 3.11+ and Git. All checks use the standard library. The optional compatibility flag `--install-dependencies` currently installs nothing.

```sh
python3 eng/ci/run.py --all
python3 eng/ci/run.py --event pull_request --base origin/main --head HEAD --list --json
python3 eng/ci/run.py --event push --base HEAD^ --head HEAD
```

[Framework checks](../../docs/framework/ci.md) follow the proposed project graph, route joint cases and validate module documents. Inspect one impact set with `python3 eng/ci/framework.py --impact ai`. The event plan reports `framework_modules`, `framework_gates` and `framework_flows` when applicable. The framework and the older SQL catalogs have separate checks. Use `python3 eng/ci/schedule.py --experience repositories` to read the [starter, test slice and expected application result](../../docs/framework/experience.tsv). Changes to either database application module also run the small SQLite order and outbox controls. Use `python3 eng/ci/schedule.py --gate F24` to read a [joint test assignment](../../docs/framework/acceptance.tsv). Use `python3 eng/ci/schedule.py --invalidate execution.M3` to compute which accepted steps to reopen after a failed handoff. Neither command records a product result.

Use `python3 eng/ci/schedule.py --requirement testing` for one user outcome and `python3 eng/ci/product.py` to list all requirements and scenarios. [Product acceptance](../../docs/framework/product.md) describes the separate offline evidence check. The document workflow exercises it with disposable fixtures only.

Each module plan maps upstream implementation and test lines to a local decision and an existing acceptance case. The checker verifies the shape and pins offline. [Sample checks](samples.py) validate selected byte and event examples as data. They never run commands from the documents. Run `python3 eng/ci/schedule.py --design ../Design` to verify the separate framework lock against its exact Git objects.

[registry.py](registry.py) associates paths with types and affected checks. [run.py](run.py) follows those dependencies and runs each selected command once in parallel. Unreferenced prose can select no content checks. Active documents select their consumers. Unknown added paths fail. Changes to the workflow or Python CI run the whole set including temporary Git, damage, concurrency and final-verdict tests. Stage new paths before `--all` to include them in the registration audit.

The graph check validates the schema, dual dependencies, task ownership, contract and feature bindings, acceptance links, handoff and case references. The vectors check executes the independent SQL controls in fresh in-memory databases with SQLite 3.45+ and JSON. The edges check verifies 32 multi-step scenarios with extended errors, column identities, read-back and transaction state. Both select graph validation. The graph binds each case and review queue to a packet. Its behavior digest hashes lexically sorted UTF-8 records `packet TAB full behavior-table row LF`. The cross-repository check also matches the text to the pinned feature catalog and queue digests. To verify immutable Design objects from an existing checkout use `python3 eng/ci/graph.py --design ../Design`. Add `--kx ../Kx` after fetching `origin/sqlite` to compare the Kx baseline, SDK and NUKE targets via Git. No live sibling repository or .NET SDK is needed for ordinary document CI.

Use [dispatch.py](dispatch.py) with the [verified ledger](../../docs/sqlite/README.md#verify-a-dispatch) to check a parallel assignment offline. It reuses the graph check and distinguishes start prerequisites from pending acceptance inputs. No ledger is committed here.

[matrix.py](matrix.py) joins the [117-row matrix](../../docs/sqlite/acceptance/local-matrix.tsv) with all packet inputs, hosted state positions, direct case references, guide outcomes and timing distributions. It checks recorded facts offline. To inspect one packet against pinned Git objects run `python3 eng/ci/matrix.py --design ../Design --packet SQ-CORE`. [compositions.py](compositions.py) independently recomputes the fixed descriptors and row expectations and replays the control, deliberate fault and clean rerun on SQLite. Neither command requires a Worker installation for document CI. The packaged Worker remains mandatory in Kx.

The [workflow](../../.github/workflows/ci.yml) checks out the actual event head. PRs use the merge base. Pushes use the complete before/after range, including an empty tree on branch creation. NUL-separated Git paths with rename detection disabled preserve deleted and added names. Missing endpoints and shallow merge bases use bounded fetches. A final job always evaluates [verification.py](verification.py). Only one successful documents result passes. `CI / Verification` identifies PRs and `Branch verification` identifies pushes. The workflow publishes checks. No repository ruleset change is implied.

The workflow, dispatcher, verification and parts of the registry and self-tests adapt the MIT-licensed [Korda-Plan CI](https://github.com/IzuLoom/Korda-Plan/tree/f46dc25615da8278c73e3d9b2cf6c126688272d8/eng/ci) and [Korda-Design CI](https://github.com/IzuLoom/Korda-Design/tree/07c7798234b10a14c1d8bace16970843af16d057/eng/ci). See the [original license](LICENSE).

## 单项目检查

`python3 eng/ci/framework.py --package Rpc.Http` 输出手工选择的框架项目及传递依赖。多个项目用空格分隔。`python3 eng/ci/framework.py --impact rpc` 检查工作单元、相关消费者和联合验收。前者只查询引用表，后者运行文档校验。改变项目归属、角色、增加同层引用或删去直接边都须独立审核 [允许的直接引用](boundaries.py)。

`python3 eng/ci/schedule.py --package Data.Sharding` 列出最小前置。`python3 eng/ci/schedule.py --invalidate PK.Data.Sharding` 列出应重验的项目及其后继。`python3 eng/ci/schedule.py --scenario E20 --target M` 返回宿主外验证及其 AOT 证明。CI 不以 NuGet 标记包探针或合成记录签收真实产品。
