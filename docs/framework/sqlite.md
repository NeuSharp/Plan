# SQLite · 将已审查的 27 个工作包接入框架

保留[包图](../sqlite/implementation-graph.json)、[合同锁](../sqlite/design-inputs.json)、[命令与证据](../sqlite/README.md) 和旧分支。旧图的 branch 表示历史输入，框架实施时从该轮产品任务记录的 main 提交派生，旧 Kx 提交只用于历史差分。新验收增量归 `tests/Kx.Sqlite.Tests/Framework/`、`tests/sqlite/corpus/Framework/`。不修改旧脚本依赖的源快照，不将旧报告改标为新结果。新 M1–M4 是模块汇总检查点，包间开工边和验收边仍按每个 SQ 节点执行，不能用汇总检查点人为串行化。

## M1 · 锁定端口和失败样例

* 先在两个文档 checkout 跑 `python3 eng/ci/run.py --all`，再在 Plan 跑 `python3 eng/ci/graph.py --design ../Design --ready`，对 [SQ-PORTS](../sqlite/tasks/SQ-PORTS.md) 跑 `python3 eng/ci/matrix.py --design ../Design --packet SQ-PORTS`。校验 25,679 条运行时记录和工具、手册合计 31,732 个审查项，117 项行为、64 条资格和 U01–U10 均有归属。任一漂移停止汇总，不能直接重算摘要。
* M1 冻结后 SQ-SURFACE、SQ-ORACLE、SQ-BUILD 与 SQ-CI 可并行准备。七项目白名单只限 SQLite 子图。Kx.Sqlite 由 SQ-CORE 建立，Kx.Sqlite.Generator 与 Kx.Sqlite.Tool 分别由 SQ-GEN 和 SQ-SCHEMA 交付，Kx.Sqlite.Local 归 SQ-LOCAL，Kx.Sqlite.Cloudflare 由 SQ-D1、SQ-DO 分文件拥有，Kx.Cloudflare.Abstractions 归 SQ-PORTS，Kx.Cloudflare.SharpFlare 归 SQ-BRIDGE。Release 工程图逐边比 projects.tsv，Sqlite 必有 Generator 编译期项目边。删边并手塞同名 DLL 也判失败。另验还原的运行图 Sqlite 无 Kx 运行依赖，analyzer 仅一份。SQ-BUILD 通过即派 SQ-PORTS、SQ-CORE、SQ-SCHEMA 与 SQ-PACKAGE，按图等待各自验收依赖。两份独立端口实现重放 P01–P06，故意泄露 SDK 类型或反向引用 Sqlite 均应失败。SQ-PORTS 的 API 与夹具摘要交给平台团队，禁止重复施工。
* 新建 `Framework/ParityTests.cs` 和 `Framework/CommitTests.cs`，先冻结下述 S1–S6 反例及预期，不生成待测结果来填期望。同时冻结 S7 的订单迁移、复合键与手写期望、S8 的外部回执及 S9 的有序和乱序输入。SQ-* 各自的源码和原始验收仍由包表独占。

M1 的交付是快照、端口输入和手写反例，可独立冻结。无须等待 SQ-BUILD 或主包运行。

### 本轮账本和精确发现

* 本轮覆盖 [历史交接](../sqlite/README.md) 与 [产品 CI](../sqlite/product-ci.md) 的产品基线、集成分支及 PR 目标核验。冻结任务记录的 Kx main 基线，从该提交派生并提交英文 [all] PR 到 main。内层账本仍只有 design（`39af68a0a210f1db219cc61973c9b991b40e5bfa`）和 accepted，条目仍为 id、commit、pr、run、evidence。外层清单绑定 main 基线、当前 Plan 和框架 Design 锁、TX4.framework.1、SERV2.framework.2、API3.framework.1 与 GEN3.framework.1 输入摘要、内层账本摘要、实际 PR head、被测合并树及报告摘要。逐项复核必需作业、制品原字节及生产提交在接收分支的祖先关系。squash 后不能拿新哈希冒充被测提交，变树或缺祖先须重新验证。历史图与 dispatch.py 只核验原结构和依赖。
* SQ-BUILD 与 SQ-CI 联合 PR 在同一个 main 合并树各出一份报告，先登记 BUILD 解锁 PORTS 开工，再登记 CI 满足 PORTS 的验收前置。换成历史 sqlite PR、错合并树、过期报告或缺失祖先，拒绝该项并撤下依赖项。单改当前向量仅撤销受影响的新证据。
* 在 SQ-CI 登记既有套件的 TestCategory。Framework 下 ParityTests.cs（S1、S2、S6）→ SQ-DIFF，CommitTests.cs（S3–S5、S9）→ SQ-TX，MigrationTests.cs（部署与接管）→ SQ-SERVICES，UpgradeConsumerTests.cs（双锁与输入清单）→ SQ-ACCEPT。只放可隔离的托管输入与断言，保持原共享程序集六条直接边。每个具名场景预先登记唯一显示名 `Framework.<文件主名>.<场景>.<分支>`、caseId、host、step 及独立 variant，按原八元键入册。无分类发现集必须与 27 个适配器登记行并集相等，按 uid 关联唯一通过的 TRX 行。删一条登记或多一项未归类测试均失败。
* SQ-WORKER 在原安装包 Worker 夹具分别对真实 D1 和 DO 运行适用的 S 行及迁移，保留独立新会话或新事件读回。托管替身只验证时序和损坏响应。框架外部消费者另做 Core、Aop、Reliability 叠加与 REL08，禁止反向注入共享测试或新增第 28 个适配器。SQ-ACCEPT 自身只消费前序输入，框架在其结束后再核对报告。

## M2 · 并行实现与差分

汇合 SQ-BUILD、SQ-CI、SQ-PORTS、SQ-CORE 的实测通过证据，后续包按独立开工边接续。S1/S2 先在 Local 验真实渲染、执行及绑定，三端差分在 M3。SQ-CORE 冻结 FreezeMutation，由 SQ-DML、SQ-TX 实测父子同连接通过，替换 EXISTS 连接、混入 raw、释放租约逐个拒绝，业务写零派发。冻结后改原绑定数组不能改变执行值。

* 以下只列开工边，均等左侧节点通过，另按原图逐项检查 acceptance_dependencies。SQ-PORTS 后启 SQ-BRIDGE。SQ-CORE 后启 SQ-LOCAL、SQ-MODEL、SQ-PARSER、SQ-TX。SQ-CORE 加 SQ-PORTS 后启 SQ-D1、SQ-DO。SQ-CORE 加 SQ-SURFACE 后启 SQ-API。SQ-API 后启 SQ-EXPR、SQ-SELECT、SQ-DML、SQ-DDL、SQ-MAPPING。SQ-API 加 SQ-SCHEMA 后启 SQ-GEN、SQ-CONSUMER。SQ-MODEL 后启 SQ-SERVICES。SQ-BRIDGE 加 SQ-ORACLE 后启 SQ-WORKER。SQ-ORACLE 加 SQ-CORE 后启 SQ-DIFF。SQ-CI 加 SQ-SURFACE 后启 SQ-ACCEPT。例：可先写 SQ-PACKAGE 的夹具，但 SQ-SERVICES、SQ-D1、SQ-DO 未通过时不可封存六包。
* S1 用含 `(1,7)` 的源表向含 `(1,2)` 的目标表执行 `INSERT INTO dst SELECT * FROM src WHERE true ON CONFLICT(id) DO UPDATE SET v=excluded.v`。删掉 WHERE 应无法正确解析，渲染器必须保留已有谓词或补真谓词。结果只有 (1,7)，对照 Java 渲染与每端绑定列表。S2 用行 (A,2,9)、(A,2,8)、(B,1,4)，按组首选 rank 降序、id 升序，每组仅得 8、4。打乱插入顺序、UNION ALL 同表再测，内外 LIMIT 和重复标签保持度数与行数。
* 每个 SQL 启动点验证顺序参数、NULL/空字节、重载推断、静态映射、取消、错误位置和有无 I/O。生成器及打包不能自动引入 Core、其他生成器或 SDK。对每份用户代码先仅引用 SQL，再叠加 Core、Aop、Reliability，比较公开符号、生成文件、最终 SQL 和绑定，框架叠加不得产生第二份 Mapper。

## M3 · 故障和真实宿主

收口必须有 SQ-LOCAL、SQ-D1 和 SQ-DO 通过记录。F09 复用 S5/S6 的输入，另对 [Reliability](reliability.md) 生产守卫模板注入过期版本并验证整批回滚，kx_op、kx_guard 和 kx_effect 均不能残留新行，不能拿下述单 CAS 的空操作替代真实回滚。

1. S3 每个 DO 单独建表，外层插入 1，内层插入 2 后抛错，外层捕获后插入 3，新请求只读出 1、3。再让外层失败，内层成功也须回滚。顺序消耗两列同名的 raw 游标，跨 await、过期及跨对象访问不得发出调用。S4 用 first-primary 创建 D1 session，读取书签、顺序 batch 后再取书签，原样传给新 session。伪造迟到响应只在受控夹具验证，交叠调用须在发送前拒绝。
2. S5 建 `t(id INTEGER PRIMARY KEY, version INTEGER NOT NULL)`、`event(id INTEGER PRIMARY KEY)`，t 初始化为 (1,1)。D1 一个 batch 先 `UPDATE t SET version=2 WHERE id=1 AND version=0` 再无条件插入事件 1。独立查询应见孤儿事件，证明负例有效。清空事件表后改用 `INSERT INTO event SELECT 1 WHERE changes()=1`，预期两表不变。保持 id=1 并将版本谓词改为 version=1，预期两步直接影响均为 1，t 为 (1,2)。恢复初值，预置重复事件主键，预期批失败、t 仍为 (1,1)。两次派发间断网不得模拟同批。截断已提交响应，禁止重试，查键核对。多行 CAS 直接拒绝。
3. S6 执行 `SELECT 5 AS "3",6 AS "1",7 AS "__proto__",8 AS "constructor",9 AS x,10 AS x,9007199254740993 AS i,CAST(9007199254740993 AS TEXT) AS t`。原生数值若失真须拒绝，文本精确读取。追加 signed 64 位两端、超界和空行。执行 `sqlite_version()` 单独记录错误并继续功能探针。按租户 A、B 交错相同局部主键，缺少租户或绑定重用时 I/O 计数为零。

**S5 / F09 位置反例。** 当前计数批次物理序列是 UPDATE、`SELECT changes() AS kx_count_1`、INSERT、`SELECT changes() AS kx_count_3`。无保护、受保护未命中、命中分别返回 [0,1]、[0,0]、[1,1]，新读验证事件存在、缺失、存在。对三份已确认成功响应分别仅交换 1 与 3 两项，均应 Decode / InvalidPayload、PhysicalIndex=1、Committed、计数交付 0、重发 0。只保留旧别名也须失败。另测确认前断网，保持 Unknown。SQ-D1 负责实际生成与解码，CommitTests 只提供可隔离的向量。

2026-12-23 在 macOS arm64、Node 24.23.0、Wrangler 4.176.0、workerd 1.20261216.1、compatibility_date 2026-12-01 做了独立的本地 JS 绑定复核。S3 的内层失败留下 1、3。S5 零行未保护版本留下事件 1，保护版无事件，另一次空表中批插入两次同键报错且最终为空。S6 两端 raw 均保留八个标签，最后两项为数值 9007199254740992 和字符串 “9007199254740993”，版本函数两端都被拒绝。以上仅为所列分支的宿主证据，其他向量、C# 产品包及云端尚待执行。

### S5/S6 部署消费者与历史迁移

SQ-SERVICES 的部署器仅为测试夹具。独立包须按 Design 的 SERV 公开表，在移除部署工具后由外部调用者逐项编译 Migration 类型、工厂与 12 成员，分别跑有效、篡改、漂移及拒绝路径。删掉 Execute 或 Baseline 但保留夹具通过，公开面闭包仍失败。保留原 SERV 2 历史和以下手写时序，不在 SQL 包交付部署流程。独立套件只用 SQL 端口和夹具状态，`kx-sqlite` 的 `--migrations` 与 `--database` 仍分别支持新私库回放和一致只读元数据采集。由 [Migrations](migrations.md) 在独立工作区用同一对 SQL 文件重跑 MG01、MG02 和 MG05，禁止将该工具装入 SQ 任务。

在 `Framework/MigrationTests.cs` 按 Local、DO、D1 各建两个全新隔离资源 A/B，记录全部物理操作。手写 LF 结尾的 `001.sql` 为 `CREATE TABLE item(id INTEGER PRIMARY KEY,v INTEGER NOT NULL);`，`002.sql` 为 `ALTER TABLE item ADD COLUMN rev INTEGER NOT NULL DEFAULT 1;`。用 Tool 对只含 001 及含 001、002 的目录各产出快照，再用相同输入执行 --check。冻结文件和快照原字节摘要，部署器只读，不在运行时调 Tool。独立夹具以 `CREATE TABLE kx_schema_history(n INTEGER PRIMARY KEY CHECK(n>0), file_hash TEXT NOT NULL, snapshot_hash TEXT NOT NULL)` 建空表。每步文件后同批执行 `INSERT INTO kx_schema_history(n,file_hash,snapshot_hash) VALUES(?,?,?)`，依次绑定正序号、文件与该前缀快照的 SHA-256 小写十六进制。建表自身不写历史行。测试专属的前缀和外部观察全部由夹具手写。

1. 两资源各初始化历史表并应用 001，写入 (1,7)。只升级 A。核对 A 两条历史、B 一条。新消费者读取 A 得 (1,7,1)，旧消费者显式读取 id,v 仍得 (1,7)。向 A 写空 v 须失败，A 仍只有一行。B 只开放旧消费者，不能将 A 的能力缓存用在 B。
2. 在 B 的第二步 DDL 与历史插入间注入重复主键错误。独立重读仍只有版本 1 且无 rev。再按原件升级，故意丢掉提交回复。新事件或主库会话确认版本 2 与列投影后再次运行部署器，新增 DDL 和历史写入都为 0。读回不可用时保持隔离，不能因超时重发。只改 001 注释、删历史行 1、切换目标绑定分别测试，均拒绝推进，业务写入 0。
3. 将旧消费者故意改成要求两列的 SELECT * 位置映射，增加 rev 后必须在放行前检出度数变化。还原原始旧制品的显式列查询并复测，不能直接删除 rev。记录旧副本恢复后的行数、值和最后提交水位。未证实恢复能力的宿主不宣称已具备此升级路径。
4. 另起仅有 001 的 D1 资源 B，持久写 Pending 后派发 002，卡在回执及提交前终止部署器。两次重启分别读旧前缀、模拟读不可用，累计派发仍为 1。放行原提交，新的 first-primary 读得 [1,2] 和 (1,7,1)，接管者记 Applied 并保留 Unknown，新增 DDL、历史写均为 0。旧代落账、换资源或换绑定接管均失败。独立分支确认回滚且无 rev 后才允许新尝试再派发一次。真实宿主不能控制的提交窗口用受控端口重放，另交安装包实际读回。

### S7 · 独立包与 data 模板使用同一份订单迁移

现有命令为 M1 的文档检查和 Kx 根的 `dotnet run --project eng/Kx.Build -- Verify --projects hello`。后者只验证 Hello。以下两套产品工具待交付，验收不调用全局工具。

1. SQ-SCHEMA 只用同名 Design 页 S7 附带的六列 STRICT 表、索引和三组选项，先逐件核对四个原件摘要，再按原文存为 UTF-8 LF 的 `migrations/001.sql`。空包缓存中只还原 Kx.Sqlite.Tool。运行 `dotnet kx-sqlite snapshot --migrations migrations --out schema/orders.kxsqlite.json`，重复导出逐字节相同，再追加 `--check` 退出 0。分别改注释、删除输出，检查退出 2、目录无新写入。混用 --database 与 --migrations 退出 1。用独立前缀目录生成快照时保持相同文件名 orders，避免改变逻辑库 ID。
2. SQ-GEN 依次单独写入 S7 的三个选项原件，按 RP01 验 DTO/DAO 关关、开关、开开。三次目录 Fingerprint 相同，BuildIdentity 两两不同。SQ-CONSUMER 在原独立安装夹具构建 `dotnet build src/Shop.Schema/Shop.Schema.csproj` 再编译纯 SQL 消费者。只传两个 AdditionalFiles 给 Schema，保留引用程序集、选项、快照、生成文件与最终 DLL 摘要。检查 OrdersKey(string TenantId,string Id)、OrdersDao.FindById、OrdersRecord.Version 为 long。手工预置 A/o1/u1/new 和 B/o1/u2/paid，版本均 1、创建时间 1000。DAO 按全键及手写 DSL 带双谓词读 A 只得第一行。单列 id 负控得两行，调用单列唯一查找应编译失败。删除配对快照、只开 DAO、迁移重命名 buyer_id 后刷新，分别验证 KXSG002、KXSG005 和旧访问点编译失败。原夹具不引入框架包。
3. 联合验收由 [Boot BT08](boot.md)、[Data DA01](data.md) 和 [Repositories RP01](repositories.md) 复用上述字节。新根运行 `dotnet kx new Shop --starter data`，进入 Shop，执行 `dotnet tool restore`、步骤 1 的只读检查、`dotnet kx build` 和 `dotnet kx test-slice data`。从编译日志核实 Schema 的引用程序集先于 Shop 生成，Shop 无快照输入。故意把表放回同轮生成，报 KXREPOSITORIES002。恢复引用后无需清缓存即可重建。验证每个 SQL 类型只有一份，仓库实现恰一份。
4. 模板临时库先执行 001，启用 DAO 的联合变体先改选项并重新构建。切片通过 App.OrderRepository(scope) 插入 A/o1 并读取，使用同会话 DSL 复读，三次各一条业务语句。另开同步事务，以子会话新建仓库，更新到 paid、版本 2，事务内读回再抛错。关闭所有句柄后让步骤 2 的独立程序重开同一文件，DAO 仍读 new、版本 1。另跑反例去掉抛错，确认能检出错误提交。禁用 DAO 时用显式 DSL 重开。切片结束删临时库。联合验收在框架外层完成，不反向阻塞 SQ-ACCEPT。

2026-12-23 在 SDK 11.0.101 将两个仅回显参数的 net11.0 工具打包到独立本地源，用同一 `.config/dotnet-tools.json` 还原。实测 `dotnet kx-sqlite snapshot … --check` 进入 kx-sqlite，`dotnet kx new Shop --starter data`、`build`、`test-slice data`、`db inspect` 均进入 dotnet-kx。另用 Python SQLite 3.55.0 执行上述 DDL 和双租户数据，table_xinfo 主键次序为 tenant_id、id，事务内 A 为 paid/2，回滚重开为 new/1，单列 id 命中 2 行。这只验证 SDK 分派与 SQL 原语，未运行 Kx 产品命令。

### S8 · 回档不能回滚外部效果

SQ-SERVICES 在 MigrationTests 复制代际 7、前缀 1、键 k 已提交的库文件或受控端口状态。升级为 2，封存目标库外的提交证据。隔离恢复副本并换代为 8，重开后查到前缀 1、原始 k、旧结构，外部已确认的 2 仍完整，旧连接不得继续查询。恢复过程中不补 DDL、不发业务命令。SQ-WORKER 另列真实宿主读回资格。缺少平台证明时不能用替身签收 PITR。

[MG01–MG03](migrations.md) 接手原 S8 的五条命令、计划篡改、外部事件 e、未知 q、入站 r、停写与恢复顺序，在 F35 跨包复用相同输入。Data DA10–DA12 验证应用准入，Boot BT12 验证可选命令转发。F09 只收 SQL 自身列。禁止将任何组合工程变成第 28 个节点。

### S9 · 延迟投影不会把当前状态倒退

1. SQ-TX 在 `Framework/CommitTests.cs` 登记 `ProjectionOrder`。SQ-WORKER 复用同一份输入。仅用 SQL 测试自己的事务、参数、计数、精度、故障后读回，不加载其他框架模块。先冻结 Design S9 的手写表、SQL 和原始字节，再用参数化 DSL 生成等价命令。正例与负例各用全新数据库。来源和目标分别运行 Local 文件库与实际 DO/D1 单端夹具。
2. 以 tenant=A/B、id=o1、代际 7、上限 2 建表。来源先成功写 A v1、v2，再将 v3 的容量更新设为零行。即使前一条业务更新已成功，立即 CHECK 也必须撤销整笔写入。读回 A 版本 2、pending=2、票 2。两次核销同一票只有一次递减。换租户、错 bytes、旧代、错版本、超限和已删键均不得修改目标。逐一让业务、票、发布和核销处的约束失败，重开验证全部行与守卫空表。
3. D1 单批输入 raw 原始 BLOB，空值、00、ff、00ff 分别比较。A 先写 v2 再 v1，B 独立写 v1。旧版物理修改匹配一行，A 逐列保持 v2。第三版墓碑后第一版不能复活。另建没有同键接收记录、预填 v2 的目标，给不同 image 的 v2 触发零行 CHECK，独立重开须 sq_receive、projection_receipt 同键均 0，原 item 保持原字节。反例仅把 sq_receive 移到批外先提交，CHECK 失败后同键为 1、0，必须发现孤行。再单独把守卫移出批次，必须检出孤立凭据。把约束改为只验版本不验 image，冲突须被负控检出。以 9007199254740993 与前值重跑整数保序和相等判断，走 SQL 精确文本桥。投影枚举用同时间两键跨页，去掉租户括号须能检测串读。
4. 性能按成功写、过载回滚、重投去重、回源缺失各记录独立物理调用。目标写入只允许一个原子 batch，前置主库核对另计。计数辅助、事务控制和 guard 不得被优化删除。F09 只归档 SQL 侧结果。由 [Projection PJ03–05](projection.md) 消费相同语料，E14 复验 [DA14](data.md) 的应用装配。若宿主不能保证直接计数、原子回滚或无损版本，阻断组合部署。

**2026-12-24 独立原语复验。** 用 SQLite 3.55.0 按 Design 的七列 UPSERT 逐字执行，按 A/v2、A/v1、A/v2 异文、B/v1、A/v3 墓碑、A/v1、A/9007199254740993、A/9007199254740992 写入，直接计数 1、1、0、1、1、1、1、1。较旧输入不改变任何投影字段。另用本地 workerd 1.20261216.1 的 D1 first-primary 会话将版本槽改为 `CAST(? AS INTEGER)`，传十进制文本，输出以 `CAST(version AS TEXT)` 读回。每批为接收登记、UPSERT、计数、守卫、清理。先 A/v2、u1、100、0102，再 A/v1、u2、99、00ff，仍为 v2、u1、100、0102。同版本异文触发 CHECK，前置接收行回滚，计数仍为 2。最后以 9007199254740993 墓碑和较小的 9007199254740992 活记录验证，读回准确大整数、deleted=1、image=ff。该历史探针缺独立凭据与核销，不能抵扣完整 S9。使用独立简化 BLOB，未验证产品 DSL、实际消息编解码或远端资格。

**2026-12-24 文件库复验。** SQLite 3.55.0 按本页配套 Design 的 S7 四个摘要和 S9 v2 帧复算一致。在独立文件库预置 v2/paid，不写接收键。将末字节改成 65，七列 UPSERT 直接影响 0 行，守卫 CHECK 失败，重开后接收、凭据、守卫均 0 且原 image 不变。若把接收独立提交，重开变为 1、0、0，能检出孤行。仅验证 SQL 原语与静态输入，未验产品快照工具和云端。

## M4 · 独立发布验收

先完成 SQ-PACKAGE 的六包清单与五包可移植子集，独立消费者、NativeAOT、双端打包 Worker、差分和所有 U01–U10 基线及故障列必须回到同一提交。以 [SQ-ACCEPT](../sqlite/tasks/SQ-ACCEPT.md) 汇总 27 个任务。在 Plan 运行 `python3 eng/ci/schedule.py --module sqlite` 只查文档调度。未来产品验收另行核对摘要与 S1–S9 的 SQL 部分、依赖快照和最后一笔真实提交后的新读结果，输出 `artifacts/framework/<sha>/sqlite/M4/`。发布声明按平台列分开，当前 Worker 只签收 [N 的 NetWasm 目标](wasm.md)，真实云端单独验证。未来宿主只保留适配接口及换版标准。宿主退回上一通过版本，数据库迁移不自动反向执行，失败资源隔离并从旧指纹恢复后再接流量。

### U01–U10 与新框架的交接

1. 在 `Framework/UpgradeConsumerTests.cs` 核对原 27 节点的 ID、开工边、验收边及原锁摘要，再核对本轮 Design 锁。改一个历史端口字节应在旧锁检查失败。仅改框架消费向量应要求更新框架验收，不能伪造新的旧合同。外层清单在 SQ-ACCEPT 完成后检查 sourceCommit、六包版本及摘要完全相同，单列独立五包报告摘要，不混入六包。删 DO 新事件读回、替身冒充 D1 时拒绝对应宿主，缺 REL08 时 F09 不通过。基线和故障列齐全可单独判基线，缺替换列不得判 host-only。
2. 本轮只验当前 N 的基线和故障列。以下两根对照是实际升级时启用的预留方案。U01/02 核对两根实际 SDK、独立还原源及导入。U03/04 重放端口和 ABI 反例。U05/06 在两根运行 S3–S6。U07/08 比对同一候选的五套冻结包、实际 DLL 路径与摘要、MVID、旧消费者二进制及新生成输出，工具与分析器按实际加载路径核对。U09 两次部署使用独立空状态，随后将旧 Worker 重新指向试验数据，用旧查询和新事件恢复验收。U10 按 Design 分级，留存两个清单摘要和判定原因。
3. 固定包不动，仅把 Sqlite 选中资产从 net10.0 改为 net11.0，其他证据等价时必须判 asset-review。保持选中资产但改变 Mapper 输出判 contract-review。删除一个必测 Worker 响应判 blocked。完整等价的仅宿主对照才是 host-only。旧分支历史报告、独立五包任务或本地私有替换包均不得顶替正式六包消费。

## 上游行为与实施映射

唯一主参照选 jOOQ OSS 3.21.10 的 [DefaultRenderContext](https://github.com/jOOQ/jOOQ/blob/3c58109e7ab69772de75e640852935ee7e284177/jOOQ/src/main/java/org/jooq/impl/DefaultRenderContext.java#L804)，主线只跟踪变化。公开树没有完整的商业版方言测试，语义用 [SQLite 的 UPSERT 测试](https://github.com/sqlite/sqlite/blob/27b37bc52ecc262e032936c5eb5971df212b84cd/test/upsert1.test#L107-L113)、[workerd 的宿主测试](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/tests/sql-test.js#L792-L897) 和 [独立 JVM 对照](../sqlite/research/jooq-probe.md) 补齐。Java 渲染结果不直接决定 SQLite 正确性。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [SQLiteDatabase.getTables0](https://github.com/jOOQ/jOOQ/blob/a92c9d279c83866a5aa84a4353c6fdce5a0383fb/jOOQ-meta/src/main/java/org/jooq/meta/sqlite/SQLiteDatabase.java#L460) | [pragma.test 的 main 与 temp 表](https://github.com/sqlite/sqlite/blob/27b37bc52ecc262e032936c5eb5971df212b84cd/test/pragma.test#L856-L875) | `Kx.Sqlite.Tool/Snapshot/` 采集可持久化目录，迁移顺序和指纹固定。仅在离线工具读取 schema。 | SQ-SCHEMA 相同迁移再次快照逐字节一致，修改已应用脚本拒绝，临时同名表不覆盖 main。 |
| 2 | [JavaGenerator.generateRecord](https://github.com/jOOQ/jOOQ/blob/a92c9d279c83866a5aa84a4353c6fdce5a0383fb/jOOQ-codegen/src/main/java/org/jooq/codegen/JavaGenerator.java#L1814) | [pragma.test 的列次序](https://github.com/sqlite/sqlite/blob/27b37bc52ecc262e032936c5eb5971df212b84cd/test/pragma.test#L745-L772) | `Kx.Sqlite.Generator/Generation/` 从快照生成固定列序和类型映射，用独立编译的 C# 消费者复核。 | SQ-GEN / SQ-MAPPING 加入 Core 和 Aop 后仍恰有一份 Mapper，列序不变。 |
| 3 | [InsertQueryImpl.accept 与强制 WHERE](https://github.com/jOOQ/jOOQ/blob/a92c9d279c83866a5aa84a4353c6fdce5a0383fb/jOOQ/src/main/java/org/jooq/impl/InsertQueryImpl.java#L495-L510) | [upsert1.test 用例 500](https://github.com/sqlite/sqlite/blob/27b37bc52ecc262e032936c5eb5971df212b84cd/test/upsert1.test#L107-L113) | `Kx.Sqlite/Mutations/` 在 INSERT SELECT 需要消歧时补真谓词，保留用户已有谓词和占位符。 | S1 结果仅 (1,7)，负例删除 WHERE 后解析失败。 |
| 4 | [SelectQueryImpl.accept 的 DISTINCT ON 分支](https://github.com/jOOQ/jOOQ/blob/a92c9d279c83866a5aa84a4353c6fdce5a0383fb/jOOQ/src/main/java/org/jooq/impl/SelectQueryImpl.java#L1523-L1568) | [window1.test 用例 10.1](https://github.com/sqlite/sqlite/blob/27b37bc52ecc262e032936c5eb5971df212b84cd/test/window1.test#L425-L439) | `Kx.Sqlite/Select/` 使用分区行号和确定性并列键，保持原投影和外层 LIMIT。 | S2 打乱输入及重复行后仍选出 8 和 4。 |
| 5 | [SqlStorage::exec 与 Cursor::raw](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/sql.c%2B%2B#L301-L310) | [sql-test.js 嵌套事务及重复列](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/tests/sql-test.js#L831-L897) | `Kx.Sqlite.Cloudflare/Durable/` 通过受限同步事务和 ordinal 迭代读取，不能退回对象字段覆盖。 | S3 内层失败只留 1、3，外层失败无新增行，跨 turn 读取零派发。 |
| 6 | [D1DatabaseSession.getBookmark](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/cloudflare/internal/d1-api.ts#L258-L336) | [testD1ApiWithSessionsOldTokensSkipped](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/cloudflare/internal/test/d1/d1-api-test-with-sessions.js#L114) | `Kx.Sqlite.Cloudflare/D1/` 保留 opaque bookmark，借用同一 session 串行提交，阻止异步交叠。 | S4 同一 session 第二次并发提交被拒绝，迟到响应不覆盖新书签。 |
| 7 | [D1DatabaseSession.batch](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/cloudflare/internal/d1-api.ts#L285-L323) | [testD1ApiQueriesHappyPath 的 batch](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/cloudflare/internal/test/d1/d1-api-test-common.js#L303) | `Framework/CommitTests.cs` 增加零行写入、紧邻守卫和唯一冲突，外部消费者另验 Reliability 的 CHECK 中止。 | S5 / F09 无保护时留下事件，受保护时无孤儿，过期版本时三张可靠性表无新增。 |
| 8 | [SqlStorage::wrapSqlValue](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/sql.c%2B%2B#L141-L159) | [SerializeParameters_SafeVsUnsafeIntegers_Preserves64BitPrecision](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/SqlParameterSerializerTests.cs#L42) | `Framework/ParityTests.cs` 将参数测试扩到双向读写，按 ordinal 提取已验证的十进制文本，拒绝丢精度的 Number。 | S6 两端保留 8 个标签，文本等于 9007199254740993，失真的数值不得作为成功结果。 |
| 9 | [JooqAutoConfiguration 的连接与事务提供者](https://github.com/spring-projects/spring-boot/blob/4f153f065644f55e201867b43911c63b482cc8ea/module/spring-boot-jooq/src/main/java/org/springframework/boot/jooq/autoconfigure/JooqAutoConfiguration.java#L68-L98) | [JooqTestIntegrationTests 的 DSL、数据源和切片排除](https://github.com/spring-projects/spring-boot/blob/4f153f065644f55e201867b43911c63b482cc8ea/module/spring-boot-jooq-test/src/test/java/org/springframework/boot/jooq/test/autoconfigure/JooqTestIntegrationTests.java#L47-L63) | 在步骤 1、2 后分别以独立 Local 与 Scoped 工厂绑定相同表。显式事务回滚后跨连接读取。 | S7 / BT08 比对 DAO、仓库、DSL 的字段与租户，按安装清单排除上层泄漏。 |
| 10 | [FlywayMigrationInitializer 的策略调用](https://github.com/spring-projects/spring-boot/blob/4f153f065644f55e201867b43911c63b482cc8ea/module/spring-boot-flyway/src/main/java/org/springframework/boot/flyway/autoconfigure/FlywayMigrationInitializer.java#L50-L57) | [customFlywayMigrationStrategy](https://github.com/spring-projects/spring-boot/blob/4f153f065644f55e201867b43911c63b482cc8ea/module/spring-boot-flyway/src/test/java/org/springframework/boot/flyway/autoconfigure/FlywayAutoConfigurationTests.java#L441-L449) | SQL 只提供隔离副本读回。策略迁往 Migrations，普通启用不触发部署。 | S8 无迁移工具仍可核对新旧前缀。外部核对交 MG03。 |
| 11 | [sqlite3UpsertDoUpdate](https://github.com/sqlite/sqlite/blob/27b37bc52ecc262e032936c5eb5971df212b84cd/src/upsert.c#L308-L367) | [upsert1.test 的 excluded 输入](https://github.com/sqlite/sqlite/blob/27b37bc52ecc262e032936c5eb5971df212b84cd/test/upsert1.test#L107-L113) | 组合 CASE、冲突更新条件与直接计数守卫，保持版本和所有投影列同向前进。 | S9 预填同版本异文应使本批接收记录和凭据同时撤销。 |

第 1 步输出供 2 使用；3、4 在 SQ-API 可用后和 2 并行。5、6 可并行验证独立端口；7 依赖 6 和 SQ-TX，8 汇合 2、5、6。该映射只展开重点路径，全部 27 个包仍按原图开工和验收。若新宿主行为偏离，关闭受影响能力并退回旧适配器，禁止降级为多次数据库请求。
