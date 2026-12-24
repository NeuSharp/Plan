# NeuSharp Plan · Kx

**Cloudflare 专项**　[分布式并行计算](docs/framework/parallel.md) · [多租户容量](docs/framework/governance.md) · [资源计量](docs/framework/usage.md) · [预付账本](docs/framework/credits.md) · [业务闭环](docs/framework/product.md)

**[按需安装与功能交接](docs/framework/product.md#按需安装与功能交接)** · [用户验收条件](docs/framework/requirements.tsv) · [当前 NetWasm 构建与验证](docs/framework/wasm.md) · [84 个项目的引用边界](docs/framework/packages.tsv)

[模块实施与联合验收](docs/framework/README.md) · [调度器](eng/ci/schedule.py) · [各参与方的测试清单](docs/framework/acceptance.tsv) · [Design 版本锁](docs/framework/design.lock.json) · [当前阶段](CURRENT-PHASE.md)

本仓给出 C# WASM AOT 企业框架的模块实施顺序、文件归属、失败样本与验收条件。每个模块都有单独的合同、实现、集成和发布检查点。Core 可独立交付，上层可以先写自己的契约和反例。共享协议的更改同时追踪提供者和消费者。

**按应用验收**　从 [42 条业务和工具用例](docs/framework/experience.tsv) 按行选取模块。新应用从 [Boot](docs/framework/boot.md) 进入，沿 [Repositories](docs/framework/repositories.md) → [Data](docs/framework/data.md) → [SQLite](docs/framework/sqlite.md) 追到提交与回档。每行给出具体模板、测试切片、正常调用、变体及可观察结果。下列 Python 命令可在文档仓运行。各页 `dotnet kx` 是未来产品的验收接口。

1. 从 [Core](docs/framework/core.md)、[Serialization](docs/framework/serialization.md) 或[任一模块](docs/framework/README.md) 进入。按该模块的 Design 提交、实施步骤和测试向量执行。
2. 在 Plan 根运行下列 Python 命令。查看 `can_start` 可并行开工的步骤，`can_finish` 仅表示验收前置已齐。`--waves` 展示依赖推演，不会创建进度记录。
3. 按 [联合用例](docs/framework/gates.tsv) 和 [全链路故障恢复](docs/framework/flows.tsv) 找到需要一起复验的上下游。涉及数据库时叠加 [SQLite 新增要求](docs/framework/sqlite.md) 及[原 27 个任务](docs/sqlite/README.md)。

```sh
python3 eng/ci/run.py --all
python3 eng/ci/schedule.py --module core --ready
python3 eng/ci/schedule.py --module execution --waves
python3 eng/ci/schedule.py --gate F24
python3 eng/ci/schedule.py --experience repositories
python3 eng/ci/schedule.py --scenario E11 --target N
python3 eng/ci/schedule.py --invalidate execution.M3
python3 eng/ci/framework.py --impact serialization
python3 eng/ci/run.py --event pull_request --base origin/main --head HEAD --list --json
```

文档检查只需要 Git 与 Python 3.11+，内置 SQLite 需 3.45+ 并支持 JSON。两仓分别向 main 提交文档 PR。日常离线校验不访问产品仓。对已有的同级 Design 完整克隆可运行 `python3 eng/ci/schedule.py --design ../Design`，逐文件核对 Git 对象。详见[文档 CI](docs/framework/ci.md) 和 [Python 工具](eng/ci/README.md)。
