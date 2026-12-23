# 2026-12-23 · 全框架实施计划

本轮交付为[模块规划、TestSpec 与联合场景](docs/framework/README.md)。`--ready` 的空集是从未验收任何产品任务开始的推演。计划里要编写的目标文件和实验是后续实施说明。Python 路由、文档检查与独立向量对照可以立即运行。

[旧 SQLite 交接记录](ledger/evidence/sqlite/handoff.md)与[历史输入锁](docs/sqlite/design-inputs.json)保留原貌。旧指令中的 sqlite 分支作为历史证据使用。框架工作使用[当前 Design 锁](docs/framework/design.lock.json)并面向 main 提交文档 PR。旧 27 个工作包和 117 项行为继续作为数据模块内部子图，不能把旧审阅数或原型测试标成产品覆盖率。

跨仓复核先确认 Design 本地已有锁定提交，再分别执行 `python3 eng/ci/schedule.py --design ../Design` 和 `python3 eng/ci/graph.py --design ../Design`。目录升级时同步更新负例、契约、表与锁，不能只重算摘要。
