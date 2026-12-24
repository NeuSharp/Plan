# Kx 实施总表 · 模块并行与联合验收

新专项从 [Parallel](parallel.md) 开始，按需增加 [Governance](governance.md)、[Usage](usage.md) 和 [Credits](credits.md)。Cloudflare 按负载分配实例。应用只登记计算定义、资源与策略，无需编写线程调度器。

**先读[产品需求与交付条件](product.md)** · [42 项用户结果与验收追踪](requirements.tsv) · [26 条跨模块场景](flows.tsv)

目标是面向 C# WASM AOT 的可组合企业后端框架。Cloudflare 是首个宿主。产品实现、云端资格和实际发布尚未完成。本计划约束未来实施，每页按一个工作单元组织，先冻结可验证的行为，再实现并验证消费者。原 SQL 研究沿用自己的[任务图](../sqlite/implementation-graph.json)，其余模块不等待 SQL 全部完成。

## 先交付一条可用的应用路径

[模块消费清单](experience.tsv) 与各页的四个阶段一起执行。运行 `python3 eng/ci/schedule.py --experience http` 可取得模板、首个业务动作、替换或破坏条件、可观察结果及正文用例号。每份独立实施包也附本行。交付对象按本表划定，包括独立的工具、宿主与 CI。产品命令当前均是验收合同。

1. **M1 写用户程序和独立期望。** 以 [Boot](boot.md) 的 minimal、web、data、worker、jobs、ai 之一建独立 Shop。先录模板原样的输出，再加入本模块要求的声明。第一组使用默认值，第二组只改一处显式项，第三组制造正文反例。正例核对返回值和实际调用，对拒绝路径核对定位、零额外调用与清理。模块不引用启动器的，M1 至 M3 用本页直接调用或签名夹具，真实模板只作应用消费测试。
2. **M2 对照成熟实现。** 按本页末表逐个打开固定版本的源文件和测试，保留上游测试的前置、刺激和结果，单列 Kx 在静态装配、取消、资源限制和能力不足时的差异。先跑手写路径，再跑生成路径。改空白、改一个声明、删一个依赖各重建一次，核对增量输出与全新构建。无生成器的模块核对公开面和可执行结果。
3. **M3 接入真实边界。** 从应用根运行 `dotnet tool restore`、`dotnet kx build`、`dotnet kx test-slice <slice>` 和 `dotnet kx explain --format json`。先跑 app，非 minimal 再跑本行指定切片。检查解释报告与编译产物同源，再换回生产构建确认零测试替身。需要其他产品尚未就绪时，本阶段只签收本模块端口证据，真实组合按 F、E 验收。文档 CI 的 DX01 只核对命令文本和调度结果。
4. **M4 固定可复现材料。** 按 [Testing](testing.md) 在干净目录锁定依赖并核对消费程序。随每个目标记录输入、程序和构建清单摘要、实际输出、调用序列、失败定位、剩余资源、重启前后持久值及成本。先证明反例被拒再用原输入重跑。缺目标证据保留未通过，不能拿本地桩或另一个目标顶替。

## 独立领取一个模块

在已提交的 Plan 根运行 `python3 eng/ci/brief.py --design ../Design --module execution --out ../review-execution`。输出目录须未存在。`--all` 代替 `--module execution` 可一次生成全部 42 份。只向实施者分发对应子目录。命令记录 Plan 与 Design 完整提交，核对锁中的文件集合和字节，从固定 Git 对象取得正文。包内包含本模块两页、项目行、阶段前置、负责的联合用例及依赖的公开章节。编译插件额外使用元数据契约。WASM 附公开宿主接口、计量约定和 U01–U10 升级合同。Core 单独交付。只有 SQLite 领取原 SQL 子图，只有 CI 领取完整调度边表和撤销预期。缺失公开章节、上游改名未同步或锁失配时不生成。交接文件内的相对链接优先指向已交付材料，未交付的引用只保留名称。成熟项目的外部链接用于溯源。

先打开 `Plan.md` 的领取范围与 `Design.md` 的签名。用 `contracts/packages.tsv` 确认要改的项目和直接边，`dependencies/` 提供项目、编译器与宿主所用的公开面，`joint/` 只供消费者和联合测试。以 Core 为例，空项目只装 Core，`joint/security.md` 在 F01 另装。每人回传 `contracts/assignments.tsv` 中自己的一列用例。场景负责人另外收到 `contracts/scenarios.json`、`contracts/drivers.json` 和对应的应用验收步骤。文件指纹与两仓来源在 `manifest.json`。对相同的导出命令追加 `--verify`，从两仓对象重新生成预期并逐字节核对，禁止改写包内清单来认可变更。

在 Plan 根运行以下命令。第一条返回锁定的 Design 文件链接、四个阶段的启动与验收条件、全部相关 F 和 E 编号。第二条模拟 Core 合同刚完成的时刻。第三条只推演最早可验收的批次。核验 Design 时需要同级仓库中已有[版本锁](design.lock.json)指定的 Git 对象。

```sh
python3 eng/ci/schedule.py --module core
python3 eng/ci/schedule.py --ready core.M1
python3 eng/ci/schedule.py --waves
python3 eng/ci/schedule.py --gate F24
python3 eng/ci/schedule.py --invalidate execution.M3
python3 eng/ci/schedule.py --design ../Design --module harness
python3 eng/ci/framework.py --impact serialization
```

**调度对象**　40 个技术模块、WASM 兼容性与 Python 文档 CI 各四个阶段，加上 84 个独立项目检查、27 个 SQ 任务、42 个联合用例和 26 个端到端场景，共 347 项。[84 个项目](packages.tsv)对应代码归属，编译器和工具也计入。项目数、NuGet 包数、工作单元数分开统计。组件之间只能引用表中声明的直接依赖。模块内可以并行工作，必须在模块边界交接。

| 工作单元 | 设计及独立验收边界 | 联合验收 |
| --- | --- | --- |
| [Core](core.md) | 静态装配、槽与生命周期，已核验身份、取消和截止时间 | F01 |
| [Aop](aop.md) | 接口代理、同步、异步与流式拦截，事务重入与短路 | F02 |
| [Configuration](configuration.md) | 强类型配置、更新、密钥、功能开关 | F03 |
| [Validation](validation.md) | 规则生成、嵌套路径、错误与多语言 | F04 |
| [Security](security.md) | 核验、授权、撤销、恢复和重入 | F05 |
| [Cache](cache.md) | 作用域、失效、并发填充、本地与 KV | F06 |
| [Generators](generators.md) | 增量生成、DI 图、输出确定性、代码膨胀控制 | F07 |
| [Analyzers](analyzers.md) | 静态误用诊断、错误定位与重复报告 | F08 |
| [Sqlite](sqlite.md) | jOOQ 写法、类型与行为、三种执行环境和离线快照 | F09 |
| [Cloudflare](cloudflare.md) | 运行时绑定、休眠和调用生命周期 | F10 |
| [Providers](providers.md) | 对象存储、条件请求、多段上传、分页 | F11 |
| [Http](http.md) | 路由、请求响应、内容协商、SSE | F12 |
| [Rpc](rpc.md) | C# 契约、静态客户端、HTTP 与 Hub 分派 | F13 |
| [SignalR](signalr.md) | 官方客户端、JSON Hub、连接和休眠 | F14 |
| [Streaming](streaming.md) | 有界拉取、取消、重放和游标 | F15 |
| [Messaging](messaging.md) | 消息标识、逐条确认、重投与隔离 | F16 |
| [Reliability](reliability.md) | 单库原子域、幂等、Outbox、Inbox 和未知提交 | F17 |
| [Resilience](resilience.md) | 重试、熔断、预算、公平性和准入 | F18 |
| [Execution](execution.md) | 持久任务、租约、恢复和补偿 | F19 |
| [Integration](integration.md) | 路由、转换、拆分、聚合、可靠连接器 | F20 |
| [Diagnostics](diagnostics.md) | 跟踪、指标、脱敏、故障隔离 | F21 |
| [Usage](usage.md) | 用量、价格版本、估算与供应商结算 | F22 |
| [AI](ai.md) | 模型与工具接口，可选检索、供应商和用量适配 | F23 |
| [Harness](harness.md) | 会话、状态机、工具预算、子任务与恢复 | F24 |
| [Testing](testing.md) | 时钟、ID、故障脚本、独立消费者和测量标准 | F25 |
| [WASM 兼容性](wasm.md) | 当前 NetWasm 的锁定构建、宿主运行与升级边界 | F26 |
| [Python 文档 CI](ci.md) | Plan 和 Design 的选择、校验和跨仓一致性 | F27 |
| [Serialization](serialization.md) | 可选静态 UTF-8 DTO 编解码、数值精度与版本互通 | F28 |
| [Boot](boot.md) | 新建 Shop、静态装配、默认项让位、解释报告、启动与关停 | F29 |
| [Data](data.md) | 请求级会话、单资源事务、可靠写入和恢复准入 | F30 |
| [Repositories](repositories.md) | Schema 先编译，业务接口生成查询、投影、分页与并发控制 | F31 |
| [Routing](routing.md) | 已授权租户到单资源的精确路由、代际和缺省拒绝 | F32 |
| [Sharding](sharding.md) | 桶到库与受信表槽的映射、迁移、写屏障和核对 | F33 |
| [Projection](projection.md) | 跨对象查询模型、重放、删除、确认、水位和重建 | F34 |
| [Migrations](migrations.md) | 独立部署工具、历史核对、中断接管和开写准入 | F35 |
| [Scheduler](scheduler.md) | UTC 触发、漏跑策略、单机回调与可选持久游标 | F36 |
| [Batch](batch.md) | 内存分页、分区、跳过上限与可选原子检查点 | F37 |
| [MCP](mcp.md) | 显式客户端、目录审核、调用授权与断线核对 | F38 |
| [Management](management.md) | 独立运维宿主、只读清单与分页授权 | F39 |
| [Parallel](parallel.md) | 跨 Worker 分片、任务依赖、树形归并与增量复用 | F40 |
| [Governance](governance.md) | 跨实例容量、租户限额与公平调度 | F41 |
| [Credits](credits.md) | 预留、核销、退还、周期权益与审计 | F42 |

## 按需领取一个项目

运行 `python3 eng/ci/schedule.py --package Data` 获取最小验收前置，换为 `--package Data.Routing Data.Projection` 可合并两个根。`PK.<项目>` 是项目级安装和消费检查。主包、编译插件和桥分开验证。各 PK 在所属及直接依赖的模块 M1 后就能写消费测试，只等直接项目证明和列明的 SQ 子任务。实际的项目实现、正例、拒绝与移除重装也须通过，不能仅凭前置齐全签收。覆盖各自页中适用的 M2、M3、M4 行为。模块 M2 汇合主契约，M3 汇合其余项目，M4 对模块整体签收。PK 可以先于同域可选桥单独交付。一个 PK 失败只撤销其后继，跨模块组合以 F、E 计。不得从整模块未完成推断每个 PK 都失败。

[安装与交接矩阵](product.md#按需安装与功能交接)指定替换路径。框架直接使用的类型必须有直接边。生产项目设 `DisableTransitiveProjectReferences=true`，独立消费项目另做正常 NuGet 还原，比较锁定目标的直接依赖、框架传递项目、编译输入、运行和发布文件。每个根单独构建，先检查不存在可选能力，再显式装入，删除并从干净目录重装。编译期驱动、独立命令和测试进程分别按 G16、BT12、T12 验，Worker 按 W9 验。

## 谁先做什么

| 节点 | 可启动的工作 | 结案依据 |
| --- | --- | --- |
| M1 契约 | 42 个单元同时开始。手写公开面、最小消费者、协议样本与反例。先证明坏输入可被检测 | 本模块签名与约束、用例、手写期望和失败原因齐全。未完成的依赖使用锁定签名夹具 |
| M2 主实现 | 本模块及直接依赖的主包合同齐备后启动。可独立拆分算法、手写路径、领域生成特性及对照测试 | 直接前置的实际 M2、指定 SQ 节点和所需生成器或分析器通过，手写与生成行为一致。开发过程中允许先用夹具 |
| M3 模块集成 | 本模块主包、适配层实际依赖的 M2 及指定桥就绪。验证本模块所有桥、版本升级和失败恢复 | 本模块拥有的真实实现通过，表外协作者以固定输入或端口替身重放。真实跨模块回归归对应 F，记录不能互用 |
| M4 模块验收 | M3 后可立即准备包、全新安装、裁剪、负例、成本和回退 | 依赖模块的指定验收节点齐全，按目标单独裁定。主包可被独立验证；缺桥的目标不得宣称整个组合通过 |
| F 联合验证 | [参与方](gates.tsv)全部 M3 已就绪，由 owner 组装真实组合 | 参与方 M4 和真实断言通过。F31 为 RP17 另等 PK.Data.Projection。F39 只与 PK.Cloudflare.Runtime 比对清单。F27 只使用文档夹具和两个文档仓，在 ci.M3 后开始，ci.M4 后结案 |
| E 端到端 | [场景表](flows.tsv)所列 F 全部通过。由该行独立的 owner 执行 | 原始输入、故障分支、恢复和清洁重跑全部满足该行断言，未决副作用逐条有归属 |

* `--ready` 接收**已验收且含全部前置**的 ID 集合。`can_start` 允许并行准备，`can_finish` 表示证据前置已齐，仍需审查实际结果。传入孤立 M4、越过已知依赖、重复或未知 ID 都失败。不得将 `--waves` 的推演回填为实际进度。
* Core 仅凭自己的 M1→PK.Core→M2→M3→M4 独立推进。Security、Aop、Http 等在自身 M1 和 Core.M1 后即可并行主包工作。Serialization 无运行时前置，静态生成的验收需 generators.M2。生成驱动与分析器先交基础设施，领域实现者并行开发各自特性。F07 再用 17 个特性重放跨程序集、双桥、DTO 与 REL17 的提交后监听。F08 验证两个插件的诊断归属，并用真实 Data 和 Repositories 重放同步与不透明委托。F17 加入 DA08 对照 REL20 的两条原子写入口。
* sqlite.M1 后可同时准备 SQ-BUILD、SQ-CI、SQ-SURFACE 和 SQ-ORACLE。最早只有 SQ-BUILD 可独立结案。SQ-PORTS、SQ-BRIDGE 仅是数据库端口和实现的前置。普通 Worker 独立推进，F10 才合验两侧的生命周期。Reliability 的原子适配需要 SQ-TX。流式 RPC 的 HTTP 桥需要 Http.Sse 在 http.M3 就绪，单项 Rpc.Http 消费不等待它。SQL 详情以 [SQLite](sqlite.md) 和原 SQ 任务逐项合取，旧分支名仅用于追溯。
* Boot 的运行时只接 Core。Scheduler 和 Batch 共用 Execution 的编译特性，两者 M2 各自对接 generators.M2，双桥同装只在 E19 进行。boot.M2 与 repositories.M2 需要 generators.M2，后者同时需要 SQ-GEN。data.M2 等待分析器的同步写入诊断，data.M3 等待 SQ-TX、sqlite.M3 与 reliability.M3，迁移工具的 M4 另验 PK.Boot.Tool 兼容入口与 PK.Sqlite.Tool 的快照交接。Reliability 的生成声明复用 Messaging 特性。分析器的元数据夹具只读取 Data、Projection 和 Repositories 等公开声明，不等待相应运行时包，避免循环。
* 核心、可选编解码、生成驱动、Testing 和宿主探针与 SQL 可以同时准备。若同一负责人暂时只能取一个已就绪任务，先处理阻断下游的合同修正，再取 SQ、Core、编译期工具、Testing、WASM，其他按本页表序。该优先级只用于分配空闲时间，不产生新依赖。

## 从联合用例到可实施的测试

[联合测试清单](acceptance.tsv) 给每个 F 指定一个测试入口、按参与方排列的测试编号、独立目标和一个必须能检出的错误。先用 `python3 eng/ci/schedule.py --gate F24` 领取单项。`path` 是 owner 维护的唯一联合测试入口，对应 `tests/framework/Fnn/<driver>Tests.cs`，只负责装配本页列明的独立测试类与固定输入，不重复实现其逻辑。F27 直接运行 `eng/ci/tests`。`cases` 每组等号左侧对应同名模块文档，右侧的加号表示全部执行。F 编号指向该页具名的组合片段，不新增调度依赖。`stimulus` 和 `oracle` 是联合输入与判据，`negative_control` 指定只在测试夹具里制造的故障。先运行无故障原例，再证明夹具能令指定断言失败，最后撤销注入，换独立命名空间复跑。所有参与方出具同一关联 ID 下的记录。只给联合测试项目添加所需包，不能修改产品项目间的边。

| 目标 | 固定执行范围 |
| --- | --- |
| M、A | net10.0 与 net11.0 两个托管消费者，以及 linux-x64 NativeAOT 发布后的独立程序。涉及数据库的基准先跑本地 SQLite |
| R | 生成和分析驱动，两版编译器及真实安装。对比全新、增量、无插件和双插件输出 |
| N | [WASM](wasm.md) 固定 NetWasm 0.17.1、SharpFlare 0.2.1 与构建机锁。运行隔离 workerd，云端 C 只接受同次 N 产物 |
| B | 相同场景使用 .NET 和浏览器消费者，Hub 逐个验证官方 .NET、Blazor WebAssembly 及 JS 客户端。纯 HTTP 的 B 只验证 fetch 和浏览器端流 |
| C | 真实 Cloudflare 的隔离资源，列出区域、部署摘要、调用限制、清理和已消费预算。未获分配不运行，保留 blocked |
| D | 两仓纯文档校验，只有 F27。三个产品参与方只提供待损坏的 Markdown 副本，禁止将其 M 阶段作为开工条件 |

选择某个目标时固定产品提交、候选版本、Design 锁、工具链、协议版本、宿主和能力集合，一份验收集合只记录这一组配置。跨目标对照使用同一输入摘要，分列判断。组合以表内目标和本次声明能力为准，不能将某个目标的 `--ready` 列表挪到另一目标使用。R、B 和 C 是编译、消费与部署的附加证明，不能单独替代运行列。不需要公共云的配置可以单独验收，但不得把结论扩展到云端。标称所有目标通过时每一列都必须有证据。N 的本地结果不能用于宣告云端通过。

以 `python3 eng/ci/schedule.py --scenario E07 --target N` 取出精确清单。只给出 `--scenario E07` 时列出全部候选。用 `--passed F07@N F08@R` 追加演练，缺项非零退出；多项、重复或把 N 的证明当作 C 均失败。该参数只核对编号；用 [清单核对](ci.md) 中的 `--evidence` 进一步检查构建摘要、版本、目标归属与通过状态。两者均不登记运行结果。`--ready` 管阶段与编号前置，E 的真实通过还须逐条核对 runs 和场景断言。

* M、A、N 的可选运行列取各运行门的交集。E20–E22 在宿主外独立运行 M 和 A。E12 与 E18 的 F35 及 E26 的 F39 是宿主外证明，仅附 M、A，不装进 N。F08 不要求部署到目标，仅对同次构建附 R 与 M 两种证明，F07 和 F29 各另附 R。包含 F25 或 F29 的场景须各有同一构建的开发机 M 证明，M 主列只记一次。E02、E11、E12、E14 和 E18 追加 F09@M 与 F17@M 的本地 SQLite 对照。各 F 已登记的 B、C 逐项附加，E23 至 E26 各加本场景独立的 N、C，E26 再加 cost、margin 两件 M 证明。每个 C 必带对应门或组合的同次 N 证明和来源摘要，未获资源保留 blocked。单列基础测试可独立保留，不据此宣布包含附加目标的场景已完成。
* 每项证明按场景 ID、候选产品提交、Plan 与 Design 提交、输入摘要、含每列工具链版本的同一构建清单摘要关联。不同列的宿主、发布包和能力记录单列；不匹配者按缺项处理。E09 的唯一输入为 F27@D。跨列对照不可将已验收的阶段集合混用。

**撤销与复验**　运行 `python3 eng/ci/schedule.py --invalidate execution.M3` 获取该阶段及验收依赖的所有后继。该命令不改记录。对目标配置的已验收集合减去报告中的编号，保留原始失败证据，用剩余集合运行 `--ready`。例如撤销 execution.M3 会撤销 F19、F24 和 E05，但 Core 和独立文档验收仍有效。接口变化以提供方 M1 为起点，另对 `framework.py --impact` 命中的非引用协作者逐项核对。独立宿主变更只撤销对应配置的结果。

## 文件归属与交接

1. 表中的项目名补前缀 Kx.。默认各占 `src/Kx.<项目>/`、`tests/Kx.<项目>.Tests/`、`tests/consumers/Kx.<项目>.cs`。模块页已写出的具体路径优先。旧 SQ 路径、七项目脚手架与既有构建文件由 [SQ-BUILD](../sqlite/tasks/SQ-BUILD.md) 及原图持有。在后续扩展阶段，由同一个构建集成人按项目名 Ordinal 合并各模块提交的项目条目、解决方案、中央版本和依赖锁。领域任务不得各自改写同一全局入口。
2. Generators 与 Analyzers 持有驱动、共享基础和注册表。领域实现只写 `Features/<领域>/` 与同名测试目录。集成顺序为驱动、各特性、注册清单、独立消费者。SQ 专用生成器隔离。测试替身放使用者的测试工程。宿主与公共管理 API、工具与运行时、验证者与被验证实现分别维护依赖清单。
3. 联合消费者目录为 `tests/framework/Fnn/` 与 `tests/framework/Enn/`。文档 F27、E09 限于两仓 `eng/ci/`。每个用例以提供者与消费者两份独立期望核对同一输入，不从真实输出生成基准。每模块页末表指定主要成熟实现、固定源码与原测试、采用或改写的边界以及判定用例。原项目无同语义公开测试时采用已注明的独立对照。表序是行为落地顺序，表后给出可并行组。
4. 验收目录为 `artifacts/framework/<产品提交>/<模块>/<阶段>/<目标>/`。联合用例使用 F 或 E 编号代替模块，阶段用 joint。每次保留 Design 锁、Plan 提交、候选包清单、目标与工具链、每个用例的前置和输入摘要、手写期望、实测值、时序、资源计数、清理结果以及原始可重放证据。性能样本、故障变体和最低阈值按 [Testing](testing.md) 与锁定的 testing.md。文档 CI 只产出文档检查记录。

## 应用级联合验收

所有路径由场景表指定的负责人保留整组输入，按 [场景表](flows.tsv) 的故障点复验。每次在全新目录重建并先跑无故障对照。各 F 的目标与独立证明由 `schedule.py --scenario Enn` 展开。每个场景开始前先运行它列出的全部 F。

| 编号与负责人 | 输入、顺序与故障 | 通过条件和回退 |
| --- | --- | --- |
| E10 Boot | 先跑 minimal 的 `order 42`，另建 web，显式加 RPC 与相同订单样本。固定时钟，交换注册顺序，再放两个相同键的手工项。分别传合法、未授权和验证失败的请求 | 注册换序不改选择，冲突阻断构建。坏请求零业务调用。成功响应逐字节比对各协议自己的信封。切片关停两次只清理一次，恢复生产构建再核对解释报告 |
| E11 Repositories | data 增配可靠桥和投递消费者，先按 DA08 做 Local，再对同组数据做 D1 和 DO。首次提交并发送后、确认前杀进程，重开再用原 v1 递交 o2，读下一页并复投原消息 | A 为 1/v2，B 为 7/v1，只有 o1 事件。另建翻页库，o1 时间 99，初页 03、02，续页 01、o1。复投不增业务效果。去掉直接计数校验必须看到孤立 o2，恢复校验后重建新库 |
| E12 Data | 按 S8 为两库留存旧结构、恢复点、外部回执和工具确认记录。先迁一库，再中断另一库。对首库回档，在旧消费者仍持租约时请求恢复 | 逐库封写，失效游标和旧租约不得使用。按外部记录逐项对账，未知结果保留人工核对，禁止自动重放。用新代际验证兼容读、写、事件和恢复，再开放对应库 |
| E13 Boot | 三个独立目录分别创建 jobs、ai、worker。加入各自的恢复夹具，交错运行应用与切片。分别在提交未确认、参数未收完、下一次事件切换绑定时打断 | 各自重启并比对命名空间、进程、效果次数、回执、用量和状态。复投仅一次业务效果，残缺参数零工具调用，旧绑定零调用。生产程序集无测试授权，再从新目录全跑 |

**失败归属**　默认装配改变手工语义时回到 Boot 和 Generators。错误的租户或时间线回到入口与 Core。SQL 影响行数、账本和交付按 Sqlite、Data、Reliability 分别复现。测试污染回到 Testing 和生成器。每个修复同时保留一个直接调用和一个应用入口反例，重新计算失效范围。

[按需安装与功能交接](product.md#按需安装与功能交接)标出每项能力的最小组合和原验收去向。E18 验证整桶迁移，E19 验证定时导入和作业恢复。E20–E22 分别验证远程工具、管理清单与部署命令，独立验收 M 和 A。E23–E26 验证多 Worker 的分片执行、容量、跨服务权益和成本归集。E26 的 F39 在部署外核对，只有 M、A 两份清单。

## 反哺与发布

从 [用例表](gates.tsv) 的故障输入开始，沿 [场景表](flows.tsv) 核对实际消费者。E01 保护读取，E02 条件写入与投递，E03 双传输，E04 持久聚合，E05 恢复工具调用，E06 租户与资源隔离，E07 编译器迁移，E08 数据和代码升版，E09 文档迁移。E10–E13 覆盖新应用、下单、回档和恢复，E14–E17 覆盖跨库投影、旧项目接入、版本化读取与只读排障。每个场景依次做无故障、单点中断、重启或回退、同输入清洁重跑。计数包含已发生但未确认的外部调用，未知效果不许自动重放。

1. 先保存最小失败输入、两个边界上的观察值与先前通过的目标。对照独立手写路径与官方实现。共用的时间、取消或身份约束回写 Core，领域状态留在所属协议，供应商差异留在桥。不能用新增反向引用解决联合测试问题。
2. 先改 Design 的提供者和全部消费者、错误与版本语义、受影响的四张共享表。Plan 同步改实施位置、成功与反例、原始字节、迁移和回滚。按 `framework.py --impact` 复核影响范围。废止受影响阶段及所有依赖它的验收记录，未变化的独立目标保留原记录且不得改写提交。
3. 审查 Design 提交后，同步四张共享表，运行 `python3 eng/ci/schedule.py --design ../Design --pin <40位提交>`，再做不带 `--pin` 的对象校验和两仓全量检查。SQL 旧锁独立核对。历史证据只读。实际产品按负例、独立消费者、桥、F、E 的次序复验。
4. 目标矩阵分开记录托管、NativeAOT、当前 NetWasm、workerd 与真实云端。每个声明的能力均要有实际发布资产与调用证据。blocked、未运行、预期拒绝、通过、失败分别记录。受阻配置保持关闭，其他目标可以独立发布。回退只到能读现存数据和待决任务的版本，先停新写、再验证旧读与去重，最后恢复服务。
