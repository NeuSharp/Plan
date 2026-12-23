# Data · 业务层数据库的领取与验收

主责 F30。`dotnet kx new Shop --starter data` 生成不含远端账号的本地消费者，`dotnet kx build` 先编译 Shop.Schema，`dotnet kx test-slice data` 用临时文件库运行。三个命令是待交付 CLI。低层直接写 [SQL](sqlite.md) 和高层 [仓库](repositories.md) 使用同一快照。公共入口与传播语义见锁定的 Design 同名页。

## M1 先从应用写失败用例

在 `src/Kx.Data/` 冻结 Contracts.cs、DataRoute.cs、KxDataException.cs 与 API 基线，核对 Kx.Generation=1；消费者 `tests/consumers/Kx.Data.cs` 只引用已安装包。会话与路由、事务与提交器、宿主夹具、CLI 四路可同时写用例，统一以测试时钟 1000、已验证 T=A、主体 u1、数据库 orders、Generation=7、指纹 64 个小写 a 为输入。提交器模拟能记录每次物理派发和是否已知结果，不依赖上层实现。

应用项目里使用 `Shop.RequestResources(DataRequest Data)` 作为不可释放的 sealed record，作为唯一预置槽。`Kx.Generated.App` 的主声明、RequestSlot 和错误工厂由 [Boot](boot.md) 提供。对已有 partial 根增加下面的工厂，示例只包含增量，不在每个文件重复声明根特性。业务对象仅请求 IOrderRepository，不接收 DB、env、令牌、工厂或服务定位器。

```csharp
namespace Kx.Generated;

internal static partial class App
{
    [KxProvide("orders.session", KxLife.Scoped)]
    internal static Kx.Data.IDataSession OpenOrders(Shop.RequestResources input, Kx.Core.KxContext context)
        => input.Data.Open("orders", context);
}
```

入口先由宿主把本次资源交给 `var data = sources.Bind(endpoints, committer)`，在授权完成后 `host.OpenScope(verified, App.RequestSlot, new Shop.RequestResources(data))`，取 `App.OrderRepository(scope)`。完整路径为入口 → 已验证的作用域 → 请求门面 → 命名会话 → 生成仓库 → 同库 SQL；先等操作结算，再 CompleteAsync，最终逆序关 scope 与宿主资源。使用异步预开流程时，先在域外 `await data.OpenAsync("orders", DataRead.ReadYourWrites, flow, ledger, verified)`，OpenOrders 的方法体改为 `=> input.Data.GetOpened("orders", context);`，核对 ReferenceEquals(context,session.Context) 和原 ReadMode。测试消费者直接传入授权后的上下文，真实认证由联合门补测。

- DA01 `RoutingTests.cs` 两个作用域的 A、B 共用同一部署槽，端口分别只打开一次。A 内 DAO、明细仓库和主仓库取得同一会话。B 不能得到 A 的对象。无主体、无租户、缺库、错引擎、重复映射、错误指纹、旧代和缺失输入槽，逐个验证异常和物理调用数 0。一次性切到 8，再用 7 的门面，写入 0 次。预开后工厂、DAO 和仓库取得同一引用。GetOpened 对未开、开启中、错身份、已释放分别报 data.unbound、data.busy、data.identity、data.stale，端口调用数不增加。禁止以 Open 的默认模式覆盖已开流程。禁用流水线中的生成插件后手写同一图重跑。
- DA02 `LeaseTests.cs` 首个委托挂起时第二个调用立即 data.busy，首个完成后可再用。释放过程中注入取消与两个清理错，保留首错，所有资源各关闭 1 次。跨请求借用、把同一 DTO 放进新 root、父会话在子事务中调用、游标逃逸均不能开启后续 I/O。取 now=1000、deadline=1000 和预取消分别验证 Core。预开后不解析、开域失败、仓库构造失败、CompleteAsync 书签存储失败和正常使用各跑一轮。按已发写结算、CompleteAsync、scope、预开会话兜底、宿主句柄的顺序逐项清理，确认每个 Owner 仅关闭一次，未发布的租约由 OpenAsync 失败路径收回。
- DA03 `ExceptionTests.cs` 以结构化唯一键、外键、CHECK、非空、数据库繁忙、限流、零条与多条单结果、未知写入、提交后映射失败分别核对 Code、Outcome、Retryable。将异常字符串换成伪造的唯一键文本，缺少结构化证据仍为 data.provider。检查日志和外部响应无姓名、凭证、SQL、绑定值、书签。

签名验证记录（2026-12-23）。使用 SDK 11.0.101 的 csc 和 Microsoft.NETCore.App.Ref 11.0.1，将 Design/data 两段 C#、上方 OpenOrders 与改用 GetOpened 的变体一起编译。另用最小手写依赖桩提供 Core、SQL、DataRoute、DataRequest、组合标记和 RequestResources。调用方 await OpenAsync，取回预开实例并 await CompleteAsync。C# 14、15 在 nullable 和警告即错误下均编译通过。此试验只检查调用形状，未执行租约或存储逻辑。

## M2 主包并行完成

Data 的 M2 在 Analyzers M2 提供驱动后接入 `src/Kx.Analyzers/Features/Data/` 和同名测试。按 [Analyzers](analyzers.md) 的 N10 在 DA05、DA06 复用 KXDATA001–003 向量，分别以 Data 单包和附加仓库声明的签名夹具验证，安装时复测真实包。运行库不依赖分析器。

1. 路由线在 `DataSources.cs` 复制、校验并编索引。`DataRequest.cs` 独占本次的租约表，Opening → Open → Completing → Closed，失败释放未登记对象；异步操作不持锁。`DataSession.cs` 统一终结检查，`BudgetExecutor.cs` 包装 IExecutor，绑定冻结语句的作用域与分类。DA04 依次发 32 次计数，第 33 次 data.budget 且调用数不增。将宿主限额改为 2 后第三次拒绝。执行超限返回只报告已知统计与错误，不重发。拿不到 read/write 统计时保留 null，不记 0。按静态查询 ID 输出耗时、行数、计划与物理查询数，测试 N+1 的 1+20 次与一次批量读取的差值。
2. 事务线在 `DataWork.cs`、`TransactionFrame.cs` 维护显式父子句柄和 rollback-only。DA05 外层写 1，内层写 2 后抛错，外层捕获并写 3。Required 无提交且报 data.rollback_only，已测支持的 Nested 读到 1、3。Mandatory 无父、Never 有父、RequiresNew、D1 同步回调均在回调前拒绝。两种 Transaction 直接使用同步 lambda 和本编译同步方法组，各通过一次。异步委托、预存 Func、转发参数、外来方法组及强转回委托各报 KXDATA001，动态实参按 N10 检查。以手写同步 next 委托验证策略进入后才创建子仓库，目标抛错保留原错且整组回滚。外层故障后内层不可见。异步伪装只能运行时判定的变体回滚且零外部效果。每个断点检查父会话的恢复。
3. 提交线在 `WriteSet.cs`、`CommitGuard.cs` 冻结有序 SQL 与事件，只通过 IDataCommitter 提交。DA06 同一操作键 k、同一请求两次，得到 Committed、Duplicate，响应内容相同且互不别名。换请求返回 Conflict。无 committer、非 Primary、已有交互事务、预先超限的请求或响应均零派发。M2 用记录型提交器，M3 换 SqliteJournal。先强读查重，命中时 stage 调用 0 次。查重挂起时，再用先前捕获的 session.Sql 终结查询必须零派发。提交器的 journal 只能在本次调用内使用，结算后再调用零派发。仅在 stage 内可判定的跨会话、重复意图键、重入、17 项或累计超限用独立新键，各允许一次查重、零写派发。CommitAsync 的 stage 以直接同步 lambda 编译通过，改为预存 Action、外来方法组或动态实参分别报 KXDATA001。捕获写者由 KXDATA002 诊断，另在无插件运行时夹具验证关后再用 data.stage，零新增 I/O。把提交回执改成断线，返回 Unknown；核对一次取回已存响应，绝不第二次执行。已提交而解码失败、外层未决、明确回滚、未发分别测试。
4. 会话线在 `FlowCoordinator.cs` 完成书签读写。DA07 使用持久账本。对同一 flow、revision=4 依次 BeginAsync 两次，R1、R2 各有独立 Ticket。R2 检出 R1 未退出，须用 first-primary 只读，先 EndAsync 推进至 5 但仍受保护。R1 后到的 CAS 失败不能覆盖，两个 DataCompletion.PrimaryNext 均含 orders。第三请求强读确认并取得书签，EndAsync 推进至 6、解除保护，第四请求才可使用新书签。缺记录、空书签、用户变化、资源代际变化、另一个租户均不能使用原书签。在写入后只给最终一致缓存预置旧值，ReadYourWrites 必须读取数据库。未使用会话时以 accessed=false 退出，不推进水位。分别模拟已访问但空书签、EndAsync 失败、已发写与 EndAsync 之间进程退出，首次写不回滚、同键不重发。新进程复用账本时旧 Ticket 在场即走主库，未核清不得因超时解锁。没有可靠流程状态时端口不得选择副本。
5. 工具线独占 `src/Kx.Boot.Tool/Database/` 下的清单、解析与执行子命令。只依赖 BCL，用外部已锁定的宿主适配命令和 JSONL 输入输出。主包、仓库不引用工具。待启动工具分发器就绪才验收 CLI 入口，数据主包独立编译。

## M3 适配器、迁移与隔离验证

`src/Kx.Data.Cloudflare/CloudData.cs` 处理资源借用、Default/Session 与 DO 身份；`src/Kx.Data.Reliable/ReliableData.cs` 只做提交器与 SqliteJournal 的适配。镜像测试目录 `tests/Kx.Data.Tests/`、`tests/Kx.Data.Cloudflare.Tests/`、`tests/Kx.Data.Reliable.Tests/`。先让三套消费者禁用传递项目引用并分别安装。Local 用 [SQL 直接执行与原子守卫](sqlite.md)，D1 用一次 batch，DO 用一次同步 transactionSync。拒绝在 DO 回调内等待网络。原生负对照不交付给用户入口。

### DA08 订单、库存和一次事件的差分

固定公开夹具 `tests/data/ShopVectors.sql`。使用下面的 SQL 形状，库内定义主键和约束。按执行器定义将参数化语句预编译。以下只为解释回归列出关键 SQL。

```sql
UPDATE stock SET left_count=left_count-1,version=version+1
 WHERE tenant_id=? AND version=? AND left_count>0;
SELECT changes() AS kx_count_1;
INSERT INTO guard VALUES(changes());
INSERT INTO orders VALUES(?,?,'u1','new',1,99);
INSERT INTO evt VALUES(?,?);
DELETE FROM guard;
```

- 2026-12-23 本地原语实测。Node 24.23.0、Wrangler 4.176.0、Miniflare 5.20261216.0、workerd 1.20261216.1、compatibility_date 2026-12-01。独立本地 D1、SQLite-backed DO，另用 R2 运行 [对象对照](providers.md)。新建独立持久化目录和绑定，wrangler dev --local，禁止远端绑定。D1 用 first-primary 的 session.batch，DO 用 transactionSync 逐句 exec 全量消费。表 orders 六列顺序与 Repository 一致，探针用主键 (tenant_id,id)、WITHOUT ROWID；stock(tenant_id 主键,left_count,version)、evt(tenant_id,id 联合主键)、guard(ok INTEGER NOT NULL CHECK(ok=1))。该探针没有使用产品程序集。
- stock 的 A=(2,1)，B=(7,1)。A 的 01、02、03 同为 u1、paid、v1、100，B 的 04 时间 101。A/v1/o1 直接计数 1。以相同版本写 o2，两端 CHECK 均失败，A=(1,2)、B=(7,1)、事件仅 A/o1、guard 为空。按 created_ms 与 id 同降序取 3 得 03、02、01；页长 2 且游标 (100,02)，续取只得 01、o1。相同租户与买家条件必须在两页均出现。
- 只在负控移除 guard 插入，再写 A/v1/o2，两个宿主直接计数均为 0，却读到 o1、o2 两个事件；下一次宿主事件各自仍能读到 2。D1 本地取得非空书签，交给新 session 可读 o1。不能据此推断实际异地副本延迟。移除负控后用干净库重跑正例。`Kx.Data` 的产品验收要另在实际 Schema、SqliteJournal、完整 Operation、每个 DML 守卫和应用程序集上复跑，不能以简化表替代。
- DA09 `BindingLifecycleTests.cs` 提交成功后立即以新请求读取；D1 从上次 flow 接续，DO 路由到同一对象。更换租户、对象 ID、主从、旧部署、恢复后的旧书签、内容相同的伪句柄均拒绝错误复用。真实跨区域副本及每种读约束单列 C，未分配时记 blocked。

### DA10–DA12 从部署到还原

工具公共命令为 `dotnet kx db <action> --manifest deploy/orders.json`。只允许 inspect、plan、apply、verify、restore-plan。v1 JSON 根固定 `version=1, database, generation, schema, resources, driver`；schema 为工作区相对快照路径，driver 为部署端登记的固定配置名，不能从清单接受可执行路径或拼接 shell。resources 按 Resource 的 Ordinal 顺序唯一，每项 `resource, engine, current, target, fileHashes, snapshotHashes`。current/target 是连续前缀序号，两个数组各有 target 个小写 SHA-256，编号从 1 开始。拒绝重复键、未知字段、越界路径、值数不符和序号倒退。凭证只由部署适配器持有。

- DA10 `DeploymentContractTests.cs`。inspect、verify 只读。plan 额外 `--out plan.json`，按字段声明次序和资源序生成无 BOM UTF-8 紧凑 JSON，含 manifest 原始字节摘要、代际、现存指纹及每个后续编号的两摘要和动作。apply 要求 `--plan plan.json --digest <原文件摘要>`，重读登记与资源状态。首次执行遇变化整份预检失败。重启先按原计划摘要和部署日志核对已执行前缀，原计划已确认且结构一致的步骤跳过，Pending 仅准接管核对，未执行部分仍须重新预检。无关变更整份阻断。
  - 每个 driver 调用向 stdin 送一条 JSONL，字段固定 `operation,resource,generation,n,fileHash,snapshotHash,attemptId,ownerEpoch,planDigest`。无编号时 n、两摘要、attemptId 和 ownerEpoch 为 null。历史表初始化专用 n=0，带建表语句摘要及空前缀摘要。reserve、execute、reconcile 和重启核对时 planDigest 必填，其余只读调用可为 null。
  - 操作名为 inspect、reserve、execute、reconcile、verify，reserve 在外部排他日志持久写入 Pending 后返回全新 attemptId 和正 ownerEpoch，输入两项为空。execute 原子核对计划、资源、代际、步骤、两摘要、attemptId、ownerEpoch 及尚未派发状态，先持久占用唯一发送权，才可派发一次。重启先隔离旧发送权，inspect 找回原尝试，reconcile 以原代 CAS 递增 ownerEpoch，只准强读核对。旧代后续 execute 及日志更新均须拒绝。SQL 文件按摘要从审核目录读取。
  - stdout 只收单行 `state,head,fingerprint,attemptId,ownerEpoch,observation`，状态为 Ready、Pending、Applied、RolledBack、Blocked，观察值按 SQL 提交证据。非零退出、超时 30 秒或格式损坏在 execute 后判 Unknown，转 reconcile，不再发 execute。工具退出 0 表示全部达标，2 表示参数或预检错误，3 表示仍有未决，4 表示已证实失败，混合优先 3。日志按白名单脱敏。
- DA11 `ProvisionTests.cs`。Boot 工具按已登记资源分批，每批最多 8 个、同时至多 2 个，单资源一次一个编号。A、B、C 从 1 升 2，B 写出后杀进程。A/C Ready，B Pending，后续两次启动不会重发。旧代迟到的 execute、日志回写均拒绝。放行原提交，验证历史、结构和数据后 B 才转 Ready。另在初始化 n=0 和 reserve 后首次发送前中断，旧前缀且没有同次回滚证明时保持 Pending，不重发。未备妥 DO 的普通事件返回不可服务，触发部署队列的独立授权步骤，业务请求执行 DDL 次数始终为 0。按外部对象注册目录遍历 `(generation,resource)`，每次保存最后已登记的资源位置，失败项另入待核表。晚加入的对象以目标版本供应，长期休眠的旧对象按代际重新准入。没有完整目录不可声明全量升级。
- DA12 `RestoreTests.cs`。restore-plan 另需 `--point <UTC时间> --out restore.json`，清单逐资源含当前代际、目标时间、候选恢复标识、停写确认、外部确认索引摘要、待核键、下一代。只读输出，缺外部快照时标 Blocked。隔离副本在 k 成功后、外部已确认的 e 本地落账前回到旧点；重建时拦住旧书签、旧租约和旧缓存，先按外部独立账本确认 e，不再投递。另测未确认键 q 仍需核对；缺独立回执时拒绝放行发布。验证 read-only 与停止 Relay 的阻断；恢复控制面、确认可双读、重建索引与去重、运行新代一致性探针后才依次开放读、写和派发。工具永不执行平台恢复。

## M4 独立安装与联合验收

DA13 以独立临时工程安装 Data、Data.Cloudflare、Data.Reliable，分别使用手写表与生成表；只取 Data 不得依赖 Cloudflare SDK、Reliability、Boot、测试程序集或 Roslyn。关闭隐式传递项目引用，按目标保存导出、首次打开、每次查询的分配、物理次数和内存。最小 Local 访问与原生 SQL 使用相同六列、数据、缓存温度和请求数。出错时先停新写和新意图，保留所有未决键，只回到可读现有 schema 和历史意图的版本。

F30 `tests/framework/F30/ScopedDatabaseTests.cs` 由 Data 负责，从冷安装建立两个租户、两资源、一个会话、一条真实查询和一条原子命令；每次切换主体或资源都另开作用域。F31 复用相同数据测试生成仓库的多表提交。M3 不依赖整个业务应用的验收。完整组合必须使用实际包；行为不一致时先回写 Session/Repository/SQL 的提供方并重验所有相应用例。

## 上游行为与实施映射

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
|---|---|---|---|---|
| 1 | [AbstractRoutingDataSource](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-jdbc/src/main/java/org/springframework/jdbc/datasource/lookup/AbstractRoutingDataSource.java#L239) | [AbstractRoutingDataSourceTests](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-jdbc/src/test/java/org/springframework/jdbc/datasource/lookup/AbstractRoutingDataSourceTests.java#L95) | DataSources 在验证主体后才按精确逻辑键选库，禁用隐式回落。 | DA01 缺项与错租户不访问数据库。 |
| 2 | [DataSourceUtils](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-jdbc/src/main/java/org/springframework/jdbc/datasource/DataSourceUtils.java#L92) | [DataSourceUtilsTests](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-jdbc/src/test/java/org/springframework/jdbc/datasource/DataSourceUtilsTests.java#L39) | DataRequest 把复用与清理范围绑定到宿主调用，显式共享同一实例。 | DA02 失败路径收回全部端口。 |
| 3 | [SQLStateSQLExceptionTranslator](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-jdbc/src/main/java/org/springframework/jdbc/support/SQLStateSQLExceptionTranslator.java#L98) | [SQLStateSQLExceptionTranslatorTests](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-jdbc/src/test/java/org/springframework/jdbc/support/SQLStateSQLExceptionTranslatorTests.java#L61) | 只翻译可靠的结构化错误信号，不匹配厂商文本。 | DA03 未知错误不能被误判为重复键。 |
| 4 | [TransactionTemplate](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-tx/src/main/java/org/springframework/transaction/support/TransactionTemplate.java#L116) | [TransactionSupportTests](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-tx/src/test/java/org/springframework/transaction/support/TransactionSupportTests.java#L226) | DataWork 按显式子会话控制提交、异常回滚，固定批次独立入口。 | DA05 比较外层回滚与保存点。 |
| 5 | [JdbcTransactionManager](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-jdbc/src/main/java/org/springframework/jdbc/support/JdbcTransactionManager.java#L167) | [JdbcTransactionManagerTests](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-jdbc/src/test/java/org/springframework/jdbc/support/JdbcTransactionManagerTests.java#L59) | 区分提交前失败、提交已知、应答丢失；强读核对操作键。 | DA06 未知写入不会自动重放。 |
| 6 | [JooqAutoConfiguration](https://github.com/spring-projects/spring-boot/blob/4f153f065644f55e201867b43911c63b482cc8ea/module/spring-boot-jooq/src/main/java/org/springframework/boot/jooq/autoconfigure/JooqAutoConfiguration.java#L95) | [JooqAutoConfigurationTests](https://github.com/spring-projects/spring-boot/blob/4f153f065644f55e201867b43911c63b482cc8ea/module/spring-boot-jooq/src/test/java/org/springframework/boot/jooq/autoconfigure/JooqAutoConfigurationTests.java#L82) | 以静态工厂交付同一 Sql 与 DAO，绑定前确定资源身份。 | DA08 同一订单的双宿主对照。 |
| 7 | [FlywayMigrationInitializer](https://github.com/spring-projects/spring-boot/blob/4f153f065644f55e201867b43911c63b482cc8ea/module/spring-boot-flyway/src/main/java/org/springframework/boot/flyway/autoconfigure/FlywayMigrationInitializer.java#L50) | [FlywayAutoConfigurationTests](https://github.com/spring-projects/spring-boot/blob/4f153f065644f55e201867b43911c63b482cc8ea/module/spring-boot-flyway/src/test/java/org/springframework/boot/flyway/autoconfigure/FlywayAutoConfigurationTests.java#L441) | 把迁移初始化移动到独立部署步骤，命令不跨资源共享提交。 | DA10 按清单核验每个部署动作。 |
| 8 | [JooqTest](https://github.com/spring-projects/spring-boot/blob/4f153f065644f55e201867b43911c63b482cc8ea/module/spring-boot-jooq-test/src/main/java/org/springframework/boot/jooq/test/autoconfigure/JooqTest.java#L53) | [JooqTestIntegrationTests](https://github.com/spring-projects/spring-boot/blob/4f153f065644f55e201867b43911c63b482cc8ea/module/spring-boot-jooq-test/src/test/java/org/springframework/boot/jooq/test/autoconfigure/JooqTestIntegrationTests.java#L47) | test-slice data 只加载数据用例的实际提供方。 | DA13 独立安装与手写入口复核。 |
