# Kx 实施总表 · 模块并行与联合验收

目标是面向 C# WASM AOT 的可组合企业后端框架。Cloudflare 是首个宿主。产品实现、云端资格和实际发布尚未完成。本计划约束未来实施，每页按一个工作单元组织，先冻结可验证的行为，再实现并验证消费者。原 SQL 研究沿用自己的[任务图](../sqlite/implementation-graph.json)，其余模块不等待 SQL 全部完成。

## 独立领取一个模块

在已提交的 Plan 根运行 `python3 eng/ci/brief.py --design ../Design --module execution --out ../review-execution`。输出目录须未存在。`--all` 代替 `--module execution` 可一次生成全部 28 份。只向实施者分发对应子目录。命令记录 Plan 与 Design 完整提交，核对锁中的文件集合和字节，从固定 Git 对象取得正文。包内包含本模块两页、项目行、阶段前置、负责的联合用例及依赖的公开章节。编译插件额外使用元数据契约。WASM 附公开宿主接口、计量约定和 U01–U10 升级合同。Core 单独交付。只有 SQLite 领取原 SQL 子图，只有 CI 领取完整调度边表和撤销预期。缺失公开章节、上游改名未同步或锁失配时不生成。链接只作溯源。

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

**调度对象**　26 个技术模块、WASM 兼容性与 Python 文档 CI 各四个阶段，加上 27 个 SQ 任务、28 个联合用例和 9 个端到端场景，共 176 项。[53 个项目](packages.tsv)对应代码归属，编译器和工具也计入。项目数、NuGet 包数、工作单元数分开统计。组件之间只能引用表中声明的直接依赖。模块内可以并行工作，必须在模块边界交接。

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
| [Sqlite](sqlite.md) | jOOQ 写法、类型与行为、三种执行环境、迁移 | F09 |
| [Cloudflare](cloudflare.md) | 运行时绑定、休眠和管理客户端 | F10 |
| [Providers](providers.md) | 对象存储、条件请求、多段上传、分页 | F11 |
| [Http](http.md) | 路由、请求响应、内容协商、SSE | F12 |
| [Rpc](rpc.md) | C# 契约、静态客户端、HTTP 与 Hub 分派 | F13 |
| [SignalR](signalr.md) | 官方客户端、JSON Hub、连接和休眠 | F14 |
| [Streaming](streaming.md) | 有界拉取、取消、重放和游标 | F15 |
| [Messaging](messaging.md) | 消息标识、逐条确认、重投与隔离 | F16 |
| [Reliability](reliability.md) | 单库原子域、幂等、Outbox、Inbox 和未知提交 | F17 |
| [Resilience](resilience.md) | 重试、熔断、预算、公平性和准入 | F18 |
| [Execution](execution.md) | 任务、定时、批处理、租约、恢复和补偿 | F19 |
| [Integration](integration.md) | 路由、转换、拆分、聚合、可靠连接器 | F20 |
| [Diagnostics](diagnostics.md) | 跟踪、指标、脱敏、故障隔离 | F21 |
| [Usage](usage.md) | 用量、价格版本、估算与供应商结算 | F22 |
| [AI](ai.md) | 模型、工具、MCP、检索、流和用量 | F23 |
| [Harness](harness.md) | 会话、状态机、工具预算、子任务与恢复 | F24 |
| [Testing](testing.md) | 时钟、ID、故障脚本、独立消费者和测量标准 | F25 |
| [WASM 兼容性](wasm.md) | NetWasm 与 .NET 12 WASI 的实际资产、运行和升级资格 | F26 |
| [Python 文档 CI](ci.md) | Plan 和 Design 的选择、校验和跨仓一致性 | F27 |
| [Serialization](serialization.md) | 可选静态 UTF-8 DTO 编解码、数值精度与版本互通 | F28 |

## 谁先做什么

| 节点 | 可启动的工作 | 结案依据 |
| --- | --- | --- |
| M1 契约 | 28 个单元同时开始。手写公开面、最小消费者、协议样本与反例。先证明坏输入可被检测 | 本模块签名与约束、用例、手写期望和失败原因齐全。未完成的依赖使用锁定签名夹具 |
| M2 主实现 | 本模块及直接依赖的主包合同齐备后启动。可独立拆分算法、手写路径、领域生成特性及对照测试 | 直接前置的实际 M2、指定 SQ 节点和所需生成器或分析器通过，手写与生成行为一致。开发过程中允许先用夹具 |
| M3 模块集成 | 本模块主包、适配层实际依赖的 M2 及指定桥就绪。验证本模块所有桥、版本升级和失败恢复 | 本模块拥有的真实实现通过，表外协作者以固定输入或端口替身重放。真实跨模块回归归对应 F，记录不能互用 |
| M4 模块验收 | M3 后可立即准备包、全新安装、裁剪、负例、成本和回退 | 依赖模块的指定验收节点齐全，按目标单独裁定。主包可被独立验证；缺桥的目标不得宣称整个组合通过 |
| F 联合验证 | [参与方](gates.tsv)全部 M3 已就绪，由 owner 组装真实组合 | 参与方 M4 和真实断言通过。F27 只使用文档夹具和两个文档仓，在 ci.M3 后开始，ci.M4 后结案 |
| E 端到端 | [场景表](flows.tsv)所列 F 全部通过。归该行首个 F 的 owner 执行 | 原始输入、故障分支、恢复和清洁重跑全部满足该行断言，未决副作用逐条有归属 |

* `--ready` 接收**已验收且含全部前置**的 ID 集合。`can_start` 允许并行准备，`can_finish` 表示证据前置已齐，仍需审查实际结果。传入孤立 M4、越过已知依赖、重复或未知 ID 都失败。不得将 `--waves` 的推演回填为实际进度。
* Core 仅凭自己的 M1→M2→M3→M4 独立推进。Security、Aop、Http 等在自身 M1 和 Core.M1 后即可并行主包工作。Serialization 无运行时前置，静态生成的验收需 generators.M2。生成驱动与分析器先交基础设施，领域实现者并行开发各自特性。F07 再用全套特性重放跨程序集、双桥和 DTO；F08 验证两个插件的诊断归属。
* sqlite.M1 后可同时准备 SQ-BUILD、SQ-CI、SQ-SURFACE 和 SQ-ORACLE。最早只有 SQ-BUILD 可独立结案。SQ-PORTS 为 Cloudflare 的契约来源，SQ-BRIDGE 为真实适配前置。平台团队不能新建同名端口。Reliability 的原子适配需要 SQ-TX。RPC 双桥需要 Http.Sse 在 http.M3 就绪。SQL 详情以 [SQLite](sqlite.md) 和原 SQ 任务逐项合取，旧分支名仅用于追溯。
* 核心、可选编解码、生成驱动、Testing 和宿主探针与 SQL 可以同时准备。若同一负责人暂时只能取一个已就绪任务，先处理阻断下游的合同修正，再取 SQ、Core、编译期工具、Testing、WASM，其他按本页表序。该优先级只用于分配空闲时间，不产生新依赖。

## 从联合用例到可实施的测试

[联合测试清单](acceptance.tsv) 给每个 F 指定一个测试入口、按参与方排列的测试编号、独立目标和一个必须能检出的错误。先用 `python3 eng/ci/schedule.py --gate F24` 领取单项。`path` 归 owner，`cases` 每组等号左侧对应同名模块文档，右侧的加号表示全部执行。F 编号指向该页具名的组合片段，不新增调度依赖。`stimulus` 和 `oracle` 是联合输入与判据，`negative_control` 指定只在测试夹具里制造的故障。先运行无故障原例，再证明夹具能令指定断言失败，最后撤销注入，换独立命名空间复跑。所有参与方出具同一关联 ID 下的记录。只给联合测试项目添加所需包，不能修改产品项目间的边。

| 目标 | 固定执行范围 |
| --- | --- |
| M、A | net10.0 与 net11.0 两个托管消费者，以及 linux-x64 NativeAOT 发布后的独立程序。涉及数据库的基准先跑本地 SQLite |
| R | 生成和分析驱动，两版编译器及真实安装。对比全新、增量、无插件和双插件输出 |
| N、N+、W | 按 [WASM](wasm.md) 的三列分别发布并在对应宿主执行，N 和 N+ 使用隔离的 workerd。W 从公开资产开始，受阻时只报告失败点，不运行不匹配的替代 DLL |
| B | 相同场景使用 .NET 和浏览器消费者，Hub 逐个验证官方 .NET、Blazor WebAssembly 及 JS 客户端。纯 HTTP 的 B 只验证 fetch 和浏览器端流 |
| C | 真实 Cloudflare 的隔离资源，列出区域、部署摘要、调用限制、清理和已消费预算。未获分配不运行，保留 blocked |
| D | 两仓纯文档校验，只有 F27。三个产品参与方只提供待损坏的 Markdown 副本，禁止将其 M 阶段作为开工条件 |

选择某个目标时固定产品提交、候选版本、Design 锁、工具链、协议版本、宿主和能力集合，一份验收集合只记录这一组配置。跨目标对照使用同一输入摘要，分列判断。组合以表内目标和本次声明能力为准，不能将某个目标的 `--ready` 列表挪到另一目标使用。R、B 和 C 是编译、消费与部署的附加证明，不能单独替代运行列。不需要公共云的配置可以单独验收，但不得把结论扩展到云端。标称所有目标通过时每一列都必须有证据。候选 W 阻塞不影响独立的 N 结果。

以 `python3 eng/ci/schedule.py --scenario E07 --target N` 取出精确清单。只给出 `--scenario E07` 时列出全部候选。用 `--passed F07@N F08@R` 追加演练，缺项非零退出；多项、重复或把 N 的证明当作 W 均失败。该参数只核对编号；用 [清单核对](ci.md) 中的 `--evidence` 进一步检查构建摘要、版本、目标归属与通过状态。两者均不登记运行结果。`--ready` 管阶段与编号前置，E 的真实通过还须逐条核对 runs 和场景断言。

* M、A、N、N+、W 的可选运行列取各运行门的交集。F08 不要求部署到目标，仅对同次构建附 R 与 M 两种证明，F07 另附 R。E02 追加 F09@M 与 F17@M 的本地 SQLite 对照。各 F 已登记的 B、C 逐项附加，未获资源保留 blocked。单列基础测试可独立保留，不据此宣布包含附加目标的场景已完成。
* 每项证明按场景 ID、候选产品提交、Plan 与 Design 提交、输入摘要、含每列工具链版本的同一构建清单摘要关联。不同列的宿主、发布包和能力记录单列；不匹配者按缺项处理。E09 的唯一输入为 F27@D。跨列对照不可将已验收的阶段集合混用。

**撤销与复验**　运行 `python3 eng/ci/schedule.py --invalidate execution.M3` 获取该阶段及验收依赖的所有后继。该命令不改记录。对目标配置的已验收集合减去报告中的编号，保留原始失败证据，用剩余集合运行 `--ready`。例如撤销 execution.M3 会撤销 F19、F24 和 E05，但 Core 和独立文档验收仍有效。接口变化以提供方 M1 为起点，另对 `framework.py --impact` 命中的非引用协作者逐项核对。独立宿主变更只撤销对应配置的结果。

## 文件归属与交接

1. 表中的项目名补前缀 Kx.。默认各占 `src/Kx.<项目>/`、`tests/Kx.<项目>.Tests/`、`tests/consumers/Kx.<项目>.cs`。模块页已写出的具体路径优先。旧 SQ 路径、七项目脚手架与既有构建文件由 [SQ-BUILD](../sqlite/tasks/SQ-BUILD.md) 及原图持有。在后续扩展阶段，由同一个构建集成人按项目名 Ordinal 合并各模块提交的项目条目、解决方案、中央版本和依赖锁。领域任务不得各自改写同一全局入口。
2. Generators 与 Analyzers 持有驱动、共享基础和注册表。领域实现只写 `Features/<领域>/` 与同名测试目录。集成顺序为驱动、各特性、注册清单、独立消费者。SQ 专用生成器隔离。测试替身放使用者的测试工程。宿主与公共管理 API、工具与运行时、验证者与被验证实现分别维护依赖清单。
3. 联合消费者目录为 `tests/framework/Fnn/` 与 `tests/framework/Enn/`。文档 F27、E09 限于两仓 `eng/ci/`。每个用例以提供者与消费者两份独立期望核对同一输入，不从真实输出生成基准。每模块页末表指定主要成熟实现、固定源码与原测试、采用或改写的边界以及判定用例。原项目无同语义公开测试时采用已注明的独立对照。表序是行为落地顺序，表后给出可并行组。
4. 验收目录为 `artifacts/framework/<产品提交>/<模块>/<阶段>/<目标>/`。联合用例使用 F 或 E 编号代替模块，阶段用 joint。每次保留 Design 锁、Plan 提交、候选包清单、目标与工具链、每个用例的前置和输入摘要、手写期望、实测值、时序、资源计数、清理结果以及原始可重放证据。性能样本、故障变体和最低阈值按 [Testing](testing.md) 与锁定的 testing.md。文档 CI 只产出文档检查记录。

## 反哺与发布

从 [用例表](gates.tsv) 的故障输入开始，沿 [场景表](flows.tsv) 核对实际消费者。E01 保护读取，E02 条件写入与投递，E03 双传输，E04 持久聚合，E05 恢复工具调用，E06 租户与资源隔离，E07 编译器迁移，E08 数据和代码升版，E09 文档迁移。每个场景依次做无故障、单点中断、重启或回退、同输入清洁重跑。计数包含已发生但未确认的外部调用，未知效果不许自动重放。

1. 先保存最小失败输入、两个边界上的观察值与先前通过的目标。对照独立手写路径与官方实现。共用的时间、取消或身份约束回写 Core，领域状态留在所属协议，供应商差异留在桥。不能用新增反向引用解决联合测试问题。
2. 先改 Design 的提供者和全部消费者、错误与版本语义、受影响的三张表。Plan 同步改实施位置、成功与反例、原始字节、迁移和回滚。按 `framework.py --impact` 复核影响范围。废止受影响阶段及所有依赖它的验收记录，未变化的独立目标保留原记录且不得改写提交。
3. 审查 Design 提交后，同步三张表，运行 `python3 eng/ci/schedule.py --design ../Design --pin <40位提交>`，再做不带 `--pin` 的对象校验和两仓全量检查。SQL 旧锁独立核对。历史证据只读。实际产品按负例、独立消费者、桥、F、E 的次序复验。
4. 目标矩阵分开记录托管、NativeAOT、NetWasm 基线和候选、官方 .NET 12 WASI、workerd 与真实云端。每个声明的能力均要有实际发布资产与调用证据。blocked、未运行、预期拒绝、通过、失败分别记录。受阻配置保持关闭，其他目标可以独立发布。回退只到能读现存数据和待决任务的版本，先停新写、再验证旧读与去重，最后恢复服务。
