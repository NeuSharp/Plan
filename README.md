# NeuSharp Plan · SQLite

[Implementation runbook](docs/sqlite/README.md) · [Current phase](CURRENT-PHASE.md) · [Evidence and handoff](ledger/evidence/sqlite/handoff.md) · [Pinned Design](https://github.com/NeuSharp/Design/tree/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite)

Plan a C# SQLite library with the jOOQ query experience on SharpFlare D1, SQLite Durable Objects and local SQLite. **Kx.Sqlite** is the proposed name. This repository contains research, implementation instructions, test controls and Python document CI. The [Kx sqlite branch](https://github.com/NeuSharp/Kx/tree/sqlite) is the implementation base. The proposed SQLite suites extend its existing NUKE build. Use the `sqlite` branch of Plan and Design. [The input manifest](docs/sqlite/design-inputs.json) selects a specific integrated Design revision for each Plan checkout.

## 从这里开始

在 SSH 工作机上，通过 HTTPS 从三个仓库的 `sqlite` 分支检出。先按[启动步骤](docs/sqlite/README.md#1-verify-the-starting-point)核对 Plan 锁定的 Design 提交。保留完整 Git 历史，以便检查祖先关系。文档集成不代表 Kx 已实现或验收。

本轮把 `Kx.Cloudflare` 分成独立的抽象包和 SharpFlare 实现包，只交付 SQLite 所需的接口。新增 [SQ-PORTS](docs/sqlite/tasks/SQ-PORTS.md)，共 27 条任务。其验收后，底层适配与上层 SQL 执行器可以并行。WebSocket 仅记录未来接入的可行性，待 Java 版本成熟后再单独规划 SignalR。

[核对派发和进度](docs/sqlite/README.md#verify-a-dispatch)后再开工。[宿主更新验收](docs/sqlite/acceptance/local.md#host-upgrade-evidence)把十项检查分配到现有任务。更换 Worker 工具链时要核对实际选中的 DLL、生成代码和运行结果。全仓 SDK 更新另行验证。

先看[全本地执行规程](docs/sqlite/acceptance/local.md)。下方命令以 SQ-SELECT 为例，替换成派发的任务 ID，就能查看本任务的对照、输入、断言、宿主分支和验收命令。实际部署与线上观测留给后续阶段。

1. 先读[交接记录](ledger/evidence/sqlite/handoff.md)，区分本次实测、宿主限制和产品验收。原型的 19 项测试没有可核对的原始报告，本次证据单独计算。
2. 运行下方命令，核对[设计版本](docs/sqlite/design-inputs.json)和[任务图](docs/sqlite/implementation-graph.json)。首次可以同时启动工程、CI、上游 API 清单、Java 对照四条任务。每个任务的入口文件、独占目录、步骤和验收命令都在[任务表](docs/sqlite/README.md)。
3. 使用[重载和调用链验收](docs/sqlite/acceptance/surface.md)、[差分测试](docs/sqlite/acceptance/oracle.md)、[生成代码与 NativeAOT](docs/sqlite/acceptance/consumer.md)、[Wrangler 双后端验收](docs/sqlite/acceptance/wrangler.md)联合判定。不能把 SQL 能打印、模拟器通过或静态清单数量当成产品全量通过。

```sh
python3 eng/ci/run.py --all
python3 eng/ci/graph.py --ready
python3 eng/ci/matrix.py --design ../Design --packet SQ-SELECT
python3 eng/ci/run.py --event pull_request --base origin/sqlite --head HEAD --list
```

With the pinned Git objects in sibling Design and Kx clones, run `python3 eng/ci/graph.py --design ../Design --kx ../Kx --ready`. See [document CI](eng/ci/README.md) for offline validation and the [product CI specification](docs/sqlite/product-ci.md) for future Kx commands.

Plan 和 Design 的文档校验继续使用 Python。只有 Kx 的构建、测试编排和 Git 钩子使用 NUKE 与 C#。复核时可以从[上游清单验收](docs/sqlite/acceptance/surface.md)查每种写法的归属，再用[多步骤测试说明](docs/sqlite/acceptance/edge-cases.md)检查报错后的实际数据和事务状态。文档检查需要 Python 3.11 及以上，Python 所用的 SQLite 需为 3.45.0 及以上并支持 JSON。
