# Python 文档 CI · 独立验收

范围仅为 Plan 和 Design。两个仓的 Python 校验完全可分开运行。以下四步记录文档工具的实现与复核方法。F27 只需要文档夹具，不需要框架产品或云环境。

## M1 固定输入和拒绝路径

两仓各自维护 `eng/ci/registry.py`、`run.py`、`checks.py`、`framework.py` 和 `tests/test_framework.py`。历史 SQL 子图沿用自己的检查。Plan 单独维护 [schedule.py](../../eng/ci/schedule.py)、[outbox.py](../../eng/ci/outbox.py)、[调度负例](../../eng/ci/tests/test_schedule.py)。文档模块以小写文件名作唯一 key。先在完整 Git checkout 取得两仓 `python3 eng/ci/run.py --all` 输出，保留 Git SHA、Python / SQLite 版本和耗时，仅保留检查结果，不提交缓存和临时目录。

在内存副本分别插入 Core→Http、AI→AI.Mcp、AI→Harness、Rpc→Testing、Sqlite→Sqlite.Generator、重复引用和缺失引用，必须拒绝。标记无输入的项目用单个减号。删除 F01、把 F01 参与者改成不含维护者或重复 F02，必须拒绝。文档中存在模块名不能代替项目表中的边。

## M2 并行路由

`run.py` 从真实 PR 或 push 取变更路径，单次求检查集合，传模块选择给 framework.py。以 `python3 eng/ci/framework.py --impact ai` 检查 AI、Harness 和命中用例的归属者。对只改 ai.md 的事件，`checks` 必须恰为 framework，不触发 SQL 重放。只改 reliability.md 时 Plan 另跑 outbox。变更四张共享表、框架首页或锁文件触发全框架检查，改 CI Python 触发全部检查与自测。混合变更取并集。验证 `--list --json` 中的 reasons、framework_modules、framework_gates 和 framework_flows 与执行结果相同。

独立 SQL 对照用 `python3 eng/ci/outbox.py`。A、B 各一个版本 1 的实体，A 首次提交 e，旧版本被 CHECK 拒绝，版本 2 重复 e 被唯一键拒绝，B 同键成功。故意去掉守卫，A 旧版本可产生 phantom。读回两个实体版本均为 2、audit 仅两行、intent 恰三行、guard 空、整数与文本 2^53+1 精确。此对照证明待验收断言能检出错误，不计入宿主通过数。

### Plan 路径和命令清单

`fnmatchcase` 在完整仓内路径匹配，星号可跨斜杠。所有匹配类型合并，递归取 affected types，再取去重的 checks。减号表示空集合。prose 只免自己的检查，不能排除其他匹配。现存文件没有任何类型即失败。已删除路径按仍有效的注册取并集，连同旧注册一起删除时允许零匹配。清单与本仓 registry 逐字校验。

```text
[paths]
docs/framework/sqlite.md, docs/framework/reliability.md, docs/framework/data.md, docs/framework/repositories.md, docs/framework/routing.md, docs/framework/sharding.md, docs/framework/projection.md, docs/framework/migrations.md, docs/framework/gates.tsv, docs/sqlite/acceptance/vectors.json -> outbox
docs/framework/*, README.md, CURRENT-PHASE.md, docs/sqlite/implementation-graph.json -> framework
LICENSE, .gitignore, .gitattributes, eng/ci/LICENSE, docs/*.md -> prose
eng/ci/README.md, README.md, CURRENT-PHASE.md, docs/sqlite/*.md -> graph
eng/ci/*.py, .github/workflows/*.yml -> infrastructure
docs/sqlite/tasks/*.md, docs/sqlite/implementation-graph.json, docs/sqlite/design-inputs.json, ledger/evidence/sqlite/handoff.md -> graph
docs/sqlite/acceptance/edge-cases.json, docs/sqlite/design-inputs.json -> edges
docs/sqlite/acceptance/local-matrix.tsv, docs/sqlite/research/edge-hosts.json, docs/sqlite/research/costs.json, docs/sqlite/research/call-controls.json, docs/sqlite/research/binding-cases.json -> graph
docs/sqlite/research/compositions.json, docs/sqlite/research/compositions*.md, docs/sqlite/acceptance/oracle.md -> compositions
docs/sqlite/acceptance/vectors.json -> vectors
[types: checks / affected types]
compositions -> compositions / graph
edges -> edges / graph
framework -> framework / -
graph -> graph, matrix / -
infrastructure -> ci-self-test / framework, outbox, vectors, edges, compositions
outbox -> outbox / -
prose -> - / -
vectors -> vectors / graph
[commands]
ci-self-test = python3 -m unittest discover -s eng/ci/tests -v
compositions = python3 eng/ci/compositions.py
edges = python3 eng/ci/edges.py
framework = python3 eng/ci/framework.py
graph = python3 eng/ci/graph.py
matrix = python3 eng/ci/matrix.py
outbox = python3 eng/ci/outbox.py
vectors = python3 eng/ci/vectors.py
```

### DX01 应用入口的机器检查

[应用表](experience.tsv) 按 F 的 owner 逐一绑定首个消费用例。对 minimal 固定 app，另五种取同名切片。执行 `python3 eng/ci/schedule.py --experience repositories`，断言 data、data、RP04 以及入口、变体和结果三项非空且互异。`brief.py` 仅附该模块行。故意删除行、把 web 改配 app、用别的模块用例代替或复制变体作断言，必须失败。表中模板名仅用于确定业务夹具，Python 不执行产品 CLI。

给 Boot 增加领域引用、让数据主包直接接桥、删仓库的 Data 依赖，分别失败。把 E01 的 owner 改成 Core、去掉 E11 的 F30 或交换 E13 首项，虽有其他场景覆盖仍须失败。E10、E11、E13、E15 要 F29@R，E02、E11、E12、E14、E18 要 F09@M、F17@M。测试撤销 SQ-TX 时重新打开 Data 的集成和 E11、E12、E14，保持 Core 的独立结论。

变更 data.md、repositories.md、routing.md、sharding.md、projection.md 或 migrations.md 时除 framework 还触发 outbox。DA08 的 `shop_controls()` 用两个文件库分别重跑有无行数保护的批次，每次关闭重开。固定 A 库存 (1,2)、B (7,1)，首批多取一行 03、02、01，返回 03、02，以 02 继续得 01、o1。去掉保护，陈旧版本更新影响零行却产生 o2 及事件。恢复保护后再用新库重跑。人工制造事件唯一键冲突，订单和库存必须一同回滚。该检查只验证本地 SQLite 断言的区分能力。

## M3 F27 故障注入与跨仓复核

* 在 Plan 核对实施表每行的连续顺序、源码和测试的完整提交与行链接、落点及验收首个编号或用例名。将源码改为可变分支、拿掉测试行号、删除表格中间行、给验收换上不存在的编号均须失败。只检查引用结构。源码语义仍由上游对照审查确认。
* 样本复核是 framework 进程内部的一步，不单独注册命令。按影响集分别检查 harness、usage、diagnostics。命中 serialization、rpc、cache、messaging 任一项就复算 F28 的组合字节。ai 自身没有独立样本步骤，命中的下游 Harness 仍在同一进程检查。
* [样本复核](../../eng/ci/samples.py) 只读取固定数据。改动事件顺序、操作键、审批失败的终态、提交前输出、预算扣减、观测关联、用量精度和 DTO 头部各自应失败。触及相应文档时与 framework 一起运行，不装载用户代码，不执行 Markdown 里的命令。

* 真实 Git 夹具将一条变更从 core.md 更名到 sqlite.md，必须同时选两侧，旧模块丢失导致目录清单失败。复原并拆成两文件真实内容修改后选择并集，清单通过。另用多提交 push、首推、含空格与汉字、删除和错误 head 验证边界。
* 在 Plan 对 [锁](design.lock.json) 的内存副本删一个路径、把 gates.tsv 摘要换成全零，分别失败。用旧版 Design 对象替换完整提交值后，`--design` 校验拒绝内容不符。污染同级工作目录不改变 Git 对象读数。
* 调度单测从空集开始，首次独立启动所有 M1。仅接受 sqlite.M1 后 SQ-BUILD、SQ-CI、SQ-SURFACE、SQ-ORACLE 均可启动，后三项暂不可结案。传入孤立的 core.M4、SQ-ORACLE 或 F01 必须失败。重复加入可结案集合直至覆盖 347 项，无剩余节点。调度演算不登记完成状态。
* 并行单测让两个检查互相等候，一个返回 1，另一个成功。两者都必须写完独立结果，入口最终失败。对 verification.py 注入 missing、skipped、cancelled、failure、额外 job 与格式错误，均不得给出通过。

### F27 确定性输入

- Design 的锁定路径必须恰为 42 个模块对应的同名 md、README.md、product.md、packages.tsv、gates.tsv、flows.tsv、requirements.tsv。模块全集从门的唯一 owner 列与两仓独立声明的 MODULES 交叉验证。跨仓从固定 Git 对象重新枚举，缺页、多页、嵌套同名文件和表字节变化均失败。Plan 的 acceptance.tsv 独立核对 42 组目标，F10 末尾 C 改成 B 在此失败。E09 的 105→106 仅改共享 gates.tsv 的 F01 stimulus，旧锁拒绝。
- 独立 CI 实施包附完整调度边、最早波次及撤回对照。每个节点的验收前置为 start 与 extra 的并集。下一轮取前置均已完成的全部节点，编号排序，与登记顺序无关。SQ-ORACLE 的验收前置为 sqlite.M1、SQ-CI、SQ-SURFACE，单独通过 SQ-BUILD 不能签收。撤销 SQ-TX 保留 integration.M3 与 harness.M3 的替身结果，撤销实际运行的 F20、F24。
- 本地 Outbox 使用 item(tenant 主键,v)、intent(tenant,id 联合主键)、guard(ok 非空且 CHECK=1)、audit(tenant,v)，仅 AFTER UPDATE 写 audit。每步独立 BEGIN IMMEDIATE，按 tenant、版本更新后立即写 guard(changes())，再插 intent、清 guard 并提交，任一错误回滚整步。顺序是 A/1/e、A/1/stale、A/2/e、B/1/e、跳过 guard 的 A/1/phantom。第二步 CHECK 拒绝，第三步主键拒绝。两行 audit 为 A/2、B/2，三个意图 A/e、B/e、A/phantom。另以 9007199254740993 的整数及十进制文本转 INTEGER 对照浮点失真。REL14 在 SQL 内注入 30099/30100/30101 毫秒与槽版本 6/7，只有到期前且版本一致可以提交。删除时间条件的变体在等号处产生额外写入。

### 联合清单和反哺的负例

在 `eng/ci/tests/test_schedule.py` 覆盖 [联合测试清单](acceptance.tsv) 的完整编号、参与者顺序、每组用例引用与执行目标。删除一个参与者、将已知用例改成不存在的编号、把文档 D 掺入产品、删除负对照和篡改路径名须分别失败。以 F24 输出核对 HA-10、审批替身、原子存储、流和建连后的授权。测试撤回 execution.M3 和 SQ-PORTS 两条路径，只有各自的验收后继重新打开。验证 F27 不受任一产品重验影响。

对两仓分别验证无环非法引用以及 E02、E05 的必要前置。保留 F02 在 E01 中但从 E02 删除，必须独立失败。以 J08 的中文输入按原始 UTF-8 复算偏移；把 37 改为字符位置、调换码与路径、破坏缓存或消息帧的精确边界均不得通过。

### F27 场景证据混用

以 `python3 eng/ci/schedule.py --scenario E07 --target N --evidence evidence.json` 核对候选清单。JSON 根只含 scenario、target、build、proofs。build 固定 product、plan、design 三个 40 位小写提交号与 input、toolchains 两个 64 位小写摘要。D 不涉及产品，product 固定使用 Plan 提交。proofs 为数组，每项共有 id（例如 F08@R）、lane（所服务的运行列 N）、完整同值 build、status（仅 passed）、evidence（本项原始证据 64 位摘要）。必须与 runs.N 一一对应，禁止重复键。仅以 @C 结尾的行还必须有 sourceLane 和 sourceEvidence。sourceLane 固定为 N，sourceEvidence 等于同一场景、同一门 @N 记录的 evidence，且与云端证据不同。即使场景比较列 lane 为 M 或 A 也须附相应的 N 记录。负控交换不同门的摘要、重复本地证据、删任一字段均拒绝。受审原件还须有一致的 Worker 构建摘要，文件间语义由实物复核。Design 须与锁一致。更换单行工具链、替换列、删项、重复、blocked 或错摘要格式均失败。检查只核对清单一致性，实际验收需同时核对制品、原始报告和提交来源。

E23 至 E26 各自另交组合入口的 `E编号@N` 和 `E编号@C`（如 E23@N、E23@C）。N 记录组合构建、绑定、输入和本地恢复，C 以 sourceLane=N 和 sourceEvidence 指向该 N，保留同候选真实部署的独立记录。F 门的结果不能充当整场实测。E26 还须单独归档 `E26.cost@M` 的账期用量、完整发票和差额复核，以及 `E26.margin@M` 的净收入、成本、风险准备、批准目标、测算与开关裁决。两项均由管理宿主取证，lane 仍为服务的主列。审阅真实完成且正确拒绝不达标价格可以通过拒绝用例，不能开放定价。缺环境、证据或审批时保持 blocked，不生成 passed 替代件。各组合证据在同场内须有唯一摘要。

### DX02 从产品需求到实物证据

1. 两仓的 `framework.py` 分别读取 [需求表](requirements.tsv)。对 PRD01 修改优先级、负责人、场景或 case，删整行或用任务文本填充结果，分别失败。移除 T11 但保留 T10、把 CF17 从 F11 移出、让 E15 遗漏 F29@M，同样失败。工作单元的验收程序可以用 `schedule.py --requirement testing` 查看。
2. Plan 的 [产品核验工具](../../eng/ci/product.py) 和 [独立反例](../../eng/ci/tests/test_product.py) 使用 [完整交付协议](product.md)。在临时目录生成合成成功清单，再分别删 PRD01、删非主路径 E03、替换候选提交、跨构建混用、重复引用一次观察、令故障未被检出、修改文件而保留原摘要，各轮必须单独失败。恢复干净输入后通过。仅验证文档工具行为，永不上传合成结果。
3. 文档修改常规检查不启动 SDK，不读取云端，不需要产品证据目录。真实交付检查由发布负责人明确指定已归档材料。缺失环境仍保留未通过，不得生成占位报告。

### DX03 · 引用变异、独立安装和撤销

1. M1 在两仓 `eng/ci/boundaries.py` 独立登记 84 个项目，逐一删除直接边、换归属和插入无关的同层引用。禁止因可传递到达而删去直接使用的 API 依赖。另用 `Cache → Security` 验证无环图也被拒。只有维护者确认公开契约、测试转移与闭包差异后才同步变更策略。文档 CI 只运行 Python，不安装 SDK。
2. M2 按 `--package` 输出分别还原。Plan 用 `python3 eng/ci/schedule.py --package Rpc.Http` 获取所有前置，检查没有 Streaming、Http.Sse 和云桥。用 `--invalidate PK.Rpc.Http.Sse` 复验 F13，PK.Rpc.Http 保持有效。另撤销 PK.Data.Sharding、PK.Batch.Execution、PK.Harness.Approvals、PK.Cloudflare.Management，分别保留 Data、Batch、Harness.Execution、Cloudflare.Runtime。只改数据领域文档附加轻量 outbox，单改 AI 无此项。
3. M3 用临时本地源给每个项目打同版唯一标记 DLL，依赖用精确版本，先为每个根各做一次独立还原。读每份 project.assets.json，比对项目集合。对下列每组，在左侧根中编译访问右侧类型，先因找不到类型失败，再显式增加右侧包，编译成功。再在 Data 消费项目额外装 Security，闭包多一个项目必须被检出。该夹具验证声明图，不授予产品资格。

```text
Data -> Data.Sharding
Rpc.Http -> Rpc.Http.Sse
Rpc.SignalR -> Rpc.SignalR.Streaming
Scheduler -> Scheduler.Execution
Batch -> Batch.Execution
Integration.Reliable -> Integration.Groups
Cloudflare.Runtime -> Cloudflare.Abstractions
AI -> AI.Mcp
AI.Retrieval -> AI
Usage -> Usage.Pricing
Diagnostics -> Diagnostics.Health
Harness.Execution -> Harness.Approvals
Cache -> Cloudflare.Cache
Cloudflare.Cache -> Cache.Memory
Cache.Memory -> Cloudflare.Cache
Configuration -> Cloudflare.Configuration
Repositories -> Data.Projection
Security -> Http
Validation -> Rpc
Core -> Testing
Parallel -> Parallel.Execution
Parallel.Execution -> Parallel.Cloudflare
Parallel.Cloudflare -> Credits
Governance -> Governance.Cloudflare
Credits -> Credits.Cloudflare
Credits.Cloudflare -> Governance.Cloudflare
Usage.Pricing -> Usage.Cloudflare
```

4. M4 复核版本、每个根的清单、编译诊断和修复输出。本地 SDK 11.0.101、net11.0，84 个单根、27 个双根和 1 个污染对照共 112 次还原，27 个缺包样本均为 CS0234，补包后全部通过。实际产品交付按角色重新执行。普通库关闭隐式项目传递引用并检查编译输入，工具在独立进程安装和调用，生成器按 G16 验证 PrivateAssets，真实 Worker 按 W9 核对裁剪和绑定。混入只应出现在构建期的资产必须在运行前拒绝。

### DX03 的商业应用对照

`python3 -B eng/ci/commercial.py` 打印 E26 的 Decimal 参考值，`python3 -B -m unittest discover -s eng/ci/tests -p test_commercial.py` 离线检查 E23 至 E26。手工输入独立于产品实现。覆盖排列和缺片、重复及过早归还、双胜者次序和重扣、缺测非零价、消息跨块以及独子上提。CI 与 Usage 领取目录都带有按 Plan 提交锁定的这两份脚本及 checks.py，计入文件摘要。其余模块不收到脚本。用两个目录分别离线复算并比较原始输出。该文件与测试按工具变更路由。单改业务页保持差量。真实验收把候选的区间、票据时序、钱包回执与原生资源数量归一到同一字段后再比，不能把参考输出填入产品证据。

### DX04 · 从空目录复原交接

在锁定的两仓完整提交上运行。日常单仓 CI 只用 Python 夹具，不拉对方的源码。发起交接时另用本地两仓验证实际输入，输出写在项目内的新目录。

```sh
python3 -B eng/ci/brief.py --design ../Design --all --out ../.kx-research/handoff
python3 -B eng/ci/brief.py --design ../Design --all --out ../.kx-research/handoff --verify
```

1. 两轮均应给出相同 Plan、Design、42 个模块。按模块交付的 `--module core` 与全量包的 core 子树逐文件相同。每份只读本模块正文、共享规则、负责的应用场景、直接依赖与独立夹具所需的公开章节。逐项删标题、复制标题、换入另一模块正文、增加未登记文件、用链接代替正文、改动清单和正文再核验，逐个失败。对照 `core` 无项目依赖，F01 的 SEC03 单独交付。`routing` 的 Sqlite 只在成功租约消费者使用。`boot` 收到全项目图以复算六模板。
2. 将所有 assignments 以 (gate,module) 归并，必须与 acceptance 的每一个参与项双向相等。检查顺序、每个 case 与每一列目标。每个 E 只出现在一份负责人清单内，按 gates 顺序逐一对应驱动，预期缺项必须指明门和运行列。将 F02 的 RS14、F16 的 REL17、F13 的 SEC08 任一删除，或把 F03 的测试切片改成生产直调，前者由清单守卫拒绝，后者必须由真实驱动的调用证据检出。单独撤回 Boot 和 Testing，分别复算 F02/F03/F04/F06/F21 与 F03，不能误伤 PK.Core。
3. CI 的 `contracts/` 独占六张完整 TSV 和 `policy.txt`。后者是人工评审的独立引用基线，按模块、角色、项目与有序直接依赖读取。拿同一行投影生成预期和被测两份会掩盖归属错误。仅把 Cloudflare.Cache 的归属换成 cloudflare，图仍无环也须拒绝。保留 F10 的 C 而去掉 N 也须失败。E21 另附 F22 的 M、A，管理面独立包仍只引用 Core。
4. 联合产物按 `artifacts/framework/<产品提交>/<F>/joint/<目标>/<参与模块>/<case>/` 写入，只存脱敏数据。每个 case 保留有序的正常、故障、恢复与干净重建记录。目标为 R、B、C 时，只收集对应的编译、消费或部署事实，禁止把同门所有运行行为机械移植给附加目标。用例名中的点与连字符原样保留。负责人按参与者与用例顺序归档原始证据和联合驱动负对照，计算 SHA-256 作为该次证明的 evidence。F27 使用 Plan 提交作为文档版本。仅有编号和摘要不能替代实测。

## M4 两仓验收

```sh
python3 eng/ci/run.py --all
python3 eng/ci/run.py --event pull_request --base origin/main --head HEAD --list --json
python3 eng/ci/run.py --event pull_request --base origin/main --head HEAD
```

以上在两仓分别执行。Plan 再执行 `python3 eng/ci/schedule.py --design ../Design --waves` 和 `python3 eng/ci/graph.py --design ../Design` 核对两组独立对象。首次引入旧分支历史的 PR 预期全量，后续叶文档按差量校验。比较同机相同版本运行 5 次的中位耗时和检查数，记录冷启动，不能把本地耗时换算成 GitHub 排队时间。PR 的 Document checks 和 CI / Verification 必须都成功。失败时在同一文档分支修复并以新 head 复验。

## 上游行为与实施映射

框架调度的唯一算法主参照为 CPython [graphlib.py](https://github.com/python/cpython/blob/ebb6414ec0328e48c08f8d6a5226b24a7cfecbb4/Lib/graphlib.py) 和[原测试](https://github.com/python/cpython/blob/ebb6414ec0328e48c08f8d6a5226b24a7cfecbb4/Lib/test/test_graphlib.py)。事件路由沿用仓内已有的 [Korda-Plan 文档工具](https://github.com/IzuLoom/Korda-Plan/tree/f46dc25615da8278c73e3d9b2cf6c126688272d8/eng/ci)。只调用公开标准库接口，锁定测试语义。Python 环境不引入产品 SDK。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [TopologicalSorter.add](https://github.com/python/cpython/blob/ebb6414ec0328e48c08f8d6a5226b24a7cfecbb4/Lib/graphlib.py#L59) | [test_the_node_multiple_times](https://github.com/python/cpython/blob/ebb6414ec0328e48c08f8d6a5226b24a7cfecbb4/Lib/test/test_graphlib.py#L86)、test_add_dependencies_for_same_node_incrementally | framework.catalog 在建图前拒绝重边和隐式新节点，避免拼写错误引入另一项目 | F27，缺失、重名或重复依赖都应退出失败 |
| 2 | [TopologicalSorter.prepare](https://github.com/python/cpython/blob/ebb6414ec0328e48c08f8d6a5226b24a7cfecbb4/Lib/graphlib.py#L86) / _find_cycle | [test_cycle](https://github.com/python/cpython/blob/ebb6414ec0328e48c08f8d6a5226b24a7cfecbb4/Lib/test/test_graphlib.py#L116) | catalog 校验引用环，schedule.schedule 在验收依赖合并后再做独立拓扑检查 | F27，单一反边使计划无法通过 |
| 3 | [TopologicalSorter.get_ready](https://github.com/python/cpython/blob/ebb6414ec0328e48c08f8d6a5226b24a7cfecbb4/Lib/graphlib.py#L112) / done | [test_invalid_nodes_in_done](https://github.com/python/cpython/blob/ebb6414ec0328e48c08f8d6a5226b24a7cfecbb4/Lib/test/test_graphlib.py#L158)、test_done | schedule.ready 区分启动和结案，调用方传入的整组已完成节点必须闭合 | F27，独立 core.M4 和越过 SQ-BUILD 的 SQ-ORACLE 均拒绝 |
| 4 | [TopologicalSorter.static_order](https://github.com/python/cpython/blob/ebb6414ec0328e48c08f8d6a5226b24a7cfecbb4/Lib/graphlib.py#L242) | [test_order_of_insertion_does_not_matter_between_groups](https://github.com/python/cpython/blob/ebb6414ec0328e48c08f8d6a5226b24a7cfecbb4/Lib/test/test_graphlib.py#L213) | framework.impact 按图传播，输出排序，调度以可完成集合分层，允许同层并行 | F27，调换项目表行序不改影响集合与 347 个节点的验收分组 |
| 5 | [文档入口 run.py](https://github.com/NeuSharp/Plan/blob/bce311be80cedc2ab23e8f39c0150d00ebfca8ad/eng/ci/run.py#L69) 与 registry.py | [test_routes.py](https://github.com/NeuSharp/Plan/blob/bce311be80cedc2ab23e8f39c0150d00ebfca8ad/eng/ci/tests/test_routes.py#L45)、[test_parallel.py](https://github.com/NeuSharp/Plan/blob/bce311be80cedc2ab23e8f39c0150d00ebfca8ad/eng/ci/tests/test_parallel.py#L17) | changed_paths 保留重命名两端，run_checks 合并命令后并行，验证入口只读最终结论 | F27，任一子检查失败时同伴仍完成，汇总拒绝，修复后清洁重跑成功 |
| 6 | [TopologicalSorter.static_order](https://github.com/python/cpython/blob/ebb6414ec0328e48c08f8d6a5226b24a7cfecbb4/Lib/graphlib.py#L242) | [test_order_of_insertion_does_not_matter_between_groups](https://github.com/python/cpython/blob/ebb6414ec0328e48c08f8d6a5226b24a7cfecbb4/Lib/test/test_graphlib.py#L213) | 按直接边拓扑求单个项目的验收闭包，撤销只取反向可达节点 | DX03 |

1–2 和 5 互不写共享文件，3–4 在图合法后合并。若新路由漏选，先在事件对应提交做全量，回退该次选择逻辑并加入同形负例，再恢复差量。不得通过移除失败类型、重算旧 Design 记录或跳过最终判定来恢复绿色。
