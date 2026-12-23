# SQLite · 将已审查的 27 个工作包接入框架

保留[包图](../sqlite/implementation-graph.json)、[合同锁](../sqlite/design-inputs.json)、[命令与证据](../sqlite/README.md) 和旧分支。旧图的 branch 表示历史输入，框架实施时从该轮产品任务记录的 main 提交派生，旧 Kx 提交只用于历史差分。新验收增量归 `tests/Kx.Sqlite.Tests/Framework/`、`tests/sqlite/corpus/Framework/`。不修改旧脚本依赖的源快照，不将旧报告改标为新结果。新 M1–M4 是模块汇总检查点，包间开工边和验收边仍按每个 SQ 节点执行，不能用汇总检查点人为串行化。

## M1 · 锁定端口和失败样例

* 先在两个文档 checkout 跑 `python3 eng/ci/run.py --all`，再在 Plan 跑 `python3 eng/ci/graph.py --design ../Design --ready`，对 [SQ-PORTS](../sqlite/tasks/SQ-PORTS.md) 跑 `python3 eng/ci/matrix.py --design ../Design --packet SQ-PORTS`。校验 25,679 条运行时记录和工具、手册合计 31,732 个审查项，117 项行为、64 条资格和 U01–U10 均有归属。任一漂移停止汇总，不能直接重算摘要。
* M1 冻结后 SQ-SURFACE、SQ-ORACLE、SQ-BUILD 与 SQ-CI 可并行准备。七项目白名单只限 SQLite 子图。Kx.Sqlite 由 SQ-CORE 建立，Kx.Sqlite.Generator 与 Kx.Sqlite.Tool 分别由 SQ-GEN 和 SQ-SCHEMA 交付，Kx.Sqlite.Local 归 SQ-LOCAL，Kx.Sqlite.Cloudflare 由 SQ-D1、SQ-DO 分文件拥有，Kx.Cloudflare.Abstractions 归 SQ-PORTS，Kx.Cloudflare.SharpFlare 归 SQ-BRIDGE。SQ-BUILD 通过即派 SQ-PORTS、SQ-CORE、SQ-SCHEMA 与 SQ-PACKAGE，按图等待各自验收依赖。两份独立端口实现重放 P01–P06，故意泄露 SDK 类型或反向引用 Sqlite 均应失败。SQ-PORTS 的 API 与夹具摘要交给平台团队，禁止重复施工。
* 新建 `Framework/ParityTests.cs` 和 `Framework/CommitTests.cs`，先冻结下述 S1–S6 反例及预期，不生成待测结果来填期望。SQ-* 各自的源码和原始验收仍由包表独占。

M1 的交付是快照、端口输入和手写反例，可独立冻结。无须等待 SQ-BUILD 或主包运行。

## M2 · 并行实现与差分

汇合 SQ-BUILD、SQ-CI、SQ-PORTS、SQ-CORE 的实测通过证据，后续包按独立开工边接续。本节 S1/S2 先交固定语料，实际三端运行并入 M3。

* 以下只列开工边，均等左侧节点通过，另按原图逐项检查 acceptance_dependencies。SQ-PORTS 后启 SQ-BRIDGE。SQ-CORE 后启 SQ-LOCAL、SQ-MODEL、SQ-PARSER、SQ-TX。SQ-CORE 加 SQ-PORTS 后启 SQ-D1、SQ-DO。SQ-CORE 加 SQ-SURFACE 后启 SQ-API。SQ-API 后启 SQ-EXPR、SQ-SELECT、SQ-DML、SQ-DDL、SQ-MAPPING。SQ-API 加 SQ-SCHEMA 后启 SQ-GEN、SQ-CONSUMER。SQ-MODEL 后启 SQ-SERVICES。SQ-BRIDGE 加 SQ-ORACLE 后启 SQ-WORKER。SQ-ORACLE 加 SQ-CORE 后启 SQ-DIFF。SQ-CI 加 SQ-SURFACE 后启 SQ-ACCEPT。例：可先写 SQ-PACKAGE 的夹具，但 SQ-SERVICES、SQ-D1、SQ-DO 未通过时不可封存六包。
* S1 用含 `(1,7)` 的源表向含 `(1,2)` 的目标表执行 `INSERT INTO dst SELECT * FROM src WHERE true ON CONFLICT(id) DO UPDATE SET v=excluded.v`。删掉 WHERE 应无法正确解析，渲染器必须保留已有谓词或补真谓词。结果只有 (1,7)，对照 Java 渲染与每端绑定列表。S2 用行 (A,2,9)、(A,2,8)、(B,1,4)，按组首选 rank 降序、id 升序，每组仅得 8、4。打乱插入顺序、UNION ALL 同表再测，内外 LIMIT 和重复标签保持度数与行数。
* 每个 SQL 启动点验证顺序参数、NULL/空字节、重载推断、静态映射、取消、错误位置和有无 I/O。生成器及打包不能自动引入 Core、其他生成器或 SDK。对每份用户代码先仅引用 SQL，再叠加 Core、Aop、Reliability，比较公开符号、生成文件、最终 SQL 和绑定，框架叠加不得产生第二份 Mapper。

## M3 · 故障和真实宿主

收口必须有 SQ-LOCAL、SQ-D1 和 SQ-DO 通过记录。F09 复用 S5/S6 的输入，另对 [Reliability](reliability.md) 生产守卫模板注入过期版本并验证整批回滚，kx_op、kx_guard 和 kx_effect 均不能残留新行，不能拿下述单 CAS 的空操作替代真实回滚。

1. S3 每个 DO 单独建表，外层插入 1，内层插入 2 后抛错，外层捕获后插入 3，新请求只读出 1、3。再让外层失败，内层成功也须回滚。顺序消耗两列同名的 raw 游标，跨 await、过期及跨对象访问不得发出调用。S4 用 first-primary 创建 D1 session，读取书签、顺序 batch 后再取书签，原样传给新 session。伪造迟到响应只在受控夹具验证，交叠调用须在发送前拒绝。
2. S5 建 `t(id INTEGER PRIMARY KEY, version INTEGER NOT NULL)`、`event(id INTEGER PRIMARY KEY)`，t 初始化为 (1,1)。D1 一个 batch 先 `UPDATE t SET version=2 WHERE id=1 AND version=0` 再无条件插入事件 1。独立查询应见孤儿事件，证明负例有效。清空事件表后改用 `INSERT INTO event SELECT 1 WHERE changes()=1`，预期两表不变。保持 id=1 并将版本谓词改为 version=1，预期两步直接影响均为 1，t 为 (1,2)。恢复初值，预置重复事件主键，预期批失败、t 仍为 (1,1)。两次派发间断网不得模拟同批。截断已提交响应，禁止重试，查键核对。多行 CAS 直接拒绝。
3. S6 执行 `SELECT 5 AS "3",6 AS "1",7 AS "__proto__",8 AS "constructor",9 AS x,10 AS x,9007199254740993 AS i,CAST(9007199254740993 AS TEXT) AS t`。原生数值若失真须拒绝，文本精确读取。追加 signed 64 位两端、超界和空行。执行 `sqlite_version()` 单独记录错误并继续功能探针。按租户 A、B 交错相同局部主键，缺少租户或绑定重用时 I/O 计数为零。

2026-12-23 在 macOS arm64、Node 24.23.0、Wrangler 4.176.0、workerd 1.20261216.1、compatibility_date 2026-12-01 做了独立的本地 JS 绑定复核。S3 的内层失败留下 1、3。S5 零行未保护版本留下事件 1，保护版无事件，另一次空表中批插入两次同键报错且最终为空。S6 两端 raw 均保留八个标签，最后两项为数值 9007199254740992 和字符串 “9007199254740993”，版本函数两端都被拒绝。以上仅为所列分支的宿主证据，其他向量、C# 产品包及云端尚待执行。

### S5/S6 部署消费者与历史迁移

在 `Framework/MigrationTests.cs` 按 Local、DO、D1 各建两个全新隔离资源 A/B，记录全部物理操作。手写 LF 结尾的 `001.sql` 为 `CREATE TABLE item(id INTEGER PRIMARY KEY,v INTEGER NOT NULL);`，`002.sql` 为 `ALTER TABLE item ADD COLUMN rev INTEGER NOT NULL DEFAULT 1;`。用 Tool 对只含 001 及含 001、002 的目录各产出快照，再用相同输入执行 --check。冻结文件和快照原字节摘要，部署器只读，不在运行时调 Tool。

1. 两资源各初始化历史表并应用 001，写入 (1,7)。只升级 A。核对 A 两条历史、B 一条。新消费者读取 A 得 (1,7,1)，旧消费者显式读取 id,v 仍得 (1,7)。向 A 写空 v 须失败，A 仍只有一行。B 只开放旧消费者，不能将 A 的能力缓存用在 B。
2. 在 B 的第二步 DDL 与历史插入间注入重复主键错误。独立重读仍只有版本 1 且无 rev。再按原件升级，故意丢掉提交回复。新事件或主库会话确认版本 2 与列投影后再次运行部署器，新增 DDL 和历史写入都为 0。读回不可用时保持隔离，不能因超时重发。只改 001 注释、删历史行 1、切换目标绑定分别测试，均拒绝推进，业务写入 0。
3. 将旧消费者故意改成要求两列的 SELECT * 位置映射，增加 rev 后必须在放行前检出度数变化。还原原始旧制品的显式列查询并复测，不能直接删除 rev。记录旧副本恢复后的行数、值和最后提交水位。未证实恢复能力的宿主不宣称已具备此升级路径。

## M4 · 独立发布验收

先完成 SQ-PACKAGE 的六包清单与五包可移植子集，独立消费者、NativeAOT、双端打包 Worker、差分和所有 U01–U10 基线及故障列必须回到同一提交。以 [SQ-ACCEPT](../sqlite/tasks/SQ-ACCEPT.md) 汇总 27 个任务。在 Plan 运行 `python3 eng/ci/schedule.py --module sqlite` 只查文档调度。未来产品验收另行核对摘要与 S1–S6、依赖快照和最后一笔真实提交后的新读结果，输出 `artifacts/framework/<sha>/sqlite/M4/`。发布声明按平台列分开，[WASM](wasm.md) 的替换列或真实云端未通过时不能声明相应兼容。宿主退回上一通过版本，数据库迁移不自动反向执行，失败资源隔离并从旧指纹恢复后再接流量。

### U01–U10 与新框架的交接

1. 在 `Framework/UpgradeConsumerTests.cs` 核对原 27 节点的 ID、开工边、验收边及原锁摘要，再核对本轮 Design 锁。改一个历史端口字节应在旧锁检查失败。仅改框架消费向量应要求更新框架验收，不能伪造新的旧合同。所有新增证据指向同批次的 SQ-ACCEPT 清单。
2. U01/02 核对两根实际 SDK、独立还原源及导入。U03/04 重放端口和 ABI 反例。U05/06 在两根运行 S3–S6。U07/08 比对同一候选的五套冻结包、实际 DLL 路径与摘要、MVID、旧消费者二进制及新生成输出，工具与分析器按实际加载路径核对。U09 两次部署使用独立空状态，随后将旧 Worker 重新指向试验数据，用旧查询和新事件恢复验收。U10 按 Design 分级，留存两个清单摘要和判定原因。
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
| 7 | [D1DatabaseSession.batch](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/cloudflare/internal/d1-api.ts#L285-L323) | [testD1ApiQueriesHappyPath 的 batch](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/cloudflare/internal/test/d1/d1-api-test-common.js#L303) | `Framework/CommitTests.cs` 增加零行写入、紧邻守卫和唯一冲突，另验 Reliability 的 CHECK 中止。 | S5 / F09 无保护时留下事件，受保护时无孤儿，过期版本时三张可靠性表无新增。 |
| 8 | [SqlStorage::wrapSqlValue](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/sql.c%2B%2B#L141-L159) | [SerializeParameters_SafeVsUnsafeIntegers_Preserves64BitPrecision](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/SqlParameterSerializerTests.cs#L42) | `Framework/ParityTests.cs` 将参数测试扩到双向读写，按 ordinal 提取已验证的十进制文本，拒绝丢精度的 Number。 | S6 两端保留 8 个标签，文本等于 9007199254740993，失真的数值不得作为成功结果。 |

第 1 步输出供 2 使用；3、4 在 SQ-API 可用后和 2 并行。5、6 可并行验证独立端口；7 依赖 6 和 SQ-TX，8 汇合 2、5、6。该映射只展开重点路径，全部 27 个包仍按原图开工和验收。若新宿主行为偏离，关闭受影响能力并退回旧适配器，禁止降级为多次数据库请求。
