# Routing · 多资源目录的独立领取

F32 由 Routing 负责。交付 `src/Kx.Data.Routing/`、`tests/Kx.Data.Routing.Tests/`、`tests/consumers/Kx.Data.Routing.cs` 与 `tests/framework/F32/`。仅依赖 Core 和 Data 公共契约。应用继续使用 data 切片，显式加包，保留原 `IDataSession` 与仓库注入路径。

## M1 从共享库切到专库的失败用例

RT01 在 `TenantSwitchTests.cs` 固定已授权 A/u1、B/u2、`orders`、时钟 1000、指纹 64 个小写 a。部署含 A 的 shared 与 dedicated 两候选，B 仅 shared。首代 7 都选 shared。M1 只锁下方调用签名及手写期望，M2 起分别打开门面，每次成功只打开所选端口一次。A 换到 8 代 dedicated，B 仍取 7 代 shared。回读每人同键 o1 仅自己可见。切换前后每个请求归还所有租约，未选端口调用始终为零。

```csharp
var directory = new RouteDirectory(entries, clock);
var route = directory.Resolve("orders", verified);
var request = new DataSources(new[] { route }, clock).Bind(endpoints);
using var session = request.Open("orders", verified);
try {
    session.Check();
    if (session.Generation != route.Generation) throw new InvalidOperationException();
} finally {
    await request.CompleteAsync(cleanup);
}
```

RT01 另建新上下文只绑定主体且租户为 null，另一轮在已绑定工作单元内切代。分别报 data.identity、data.stale，增加写入各零次。E18 将同一约束应用于整桶搬迁后的目录发布。

在 `Contracts.cs` 按 Design 冻结 RouteEntry 和 RouteDirectory 全部签名、可空性与异常。`entries` 由部署器构造，`endpoints` 只含受信资源。`verified` 为调用上下文，`cleanup` 为同身份的独立清理预算。净空消费者只编译选择代码至 Resolve，返回会话的行为测试放入已有单测工程，额外显式引用 Sqlite。M 的工程还引用 Sqlite.Local 和 Microsoft.Data.Sqlite，M2 打开独占临时库连接 connection，端口 Open 中 `return new DataLease(SqliteContexts.Local(connection), () => null, owner);`，owner 为只记录一次关闭的 IDisposable，外层在 CompleteAsync 和 Dispose 后关闭连接。A/N 用同签名计数端口，为 DslContext 显式引用 Sqlite，测试绑定可显式装 Sqlite.Cloudflare 与 Abstractions 并借用 CloudflareContexts.D1 的内存假端口，不装 SDK。M3 换真实换代端口。M1 无需等分片、查询投影或新 CLI。

## M2 构建目录与两条选择路径

- RT02 在 `DirectoryBuilder.cs` 先验证并复制，再分别建候选与 Direct 索引。空表、重复键、双 Direct、同租户两代混用、共享槽引擎冲突、指纹冲突、兼容列表含非十六进制或重复项、非法名称逐个构造失败。顺序反转仍取相同槽。构造后篡改输入数组和兼容列表，结果不变。A 的 orders、audit 共用 shared@7 即使指纹相同也须 ArgumentException、零开库。改为不同槽后仅撤销 orders，audit 仍读，B/orders 仍用 shared。当前 a×64、旧 b×64 的合法配置可构造，独立部署审批缺 b 时发布失败，补齐同分区双向审批才允许。
- RT03 在 `RouteDirectory.cs` 先检查停止条件和身份，再查 Direct。每例新建 `var c = new KxContext(new string('1',32));`。c 与 c.WithIdentity("u1",null) 到 Resolve 报 data.identity。WithIdentity("","A")、WithIdentity("u1","") 在 Core 抛 ArgumentException，二次赋身份报 core.identity_bound，均不到路由。有效身份的未注册 C、空库名、大小写变化、唯一但非 Direct、默认名伪装验证 data.unbound。各项零 I/O。截止 1000 和取消同时就绪时沿用 Core 顺序。负例让空键选第一条，应被跨租户测试检出。
- RT04 在 `ResolveTargetTests.cs` 只允许已登记三元组。A 可以显式解析自身备用槽，B 显式取 A 的槽失败。把输入的物理绑定、连接串或查询提示替换为同名裸值，不得进入应用的选择参数。将验证上下文换成同一用户另一租户，在 Open 前重新匹配，错项不打开。
- RT05 在 `ScopeTests.cs` 交错挂起两个租户各 32 个请求，跨 await 交换调度顺序，记录每个上下文与返回会话引用。不存在全局当前租户。一个请求重复获取只开一次，重开其他读取模式按 Data 拒绝。把同一请求的第二个槽强插入 DataSources，构造失败。

## M3 换代和故障复现

RT06 `ActivationTests.cs` 用两个独立临时文件库。外部部署器检查目标授权和指纹、停写、清空在途、核对全量、撤销旧写能力，再以 `(orders,A,7)` 条件原子改到 8。双部署任务仅一方提交。撤销后重用 A 旧门面、预开会话与已借用 SQL 终结均拒绝，B 的旧门面仍能读写。物理端无法单独隔离租户时走整端停写，B 仅在验证完成后恢复。分别在停写、撤销、目录 CAS 后中断，重开先查登记，不能同时开两个写者。旧代已发写不确定时停在核对，零次转发到新槽。

RT07 `FlowPartitionTests.cs` 将 A 的旧槽书签、缓存和流程 ID 带到新槽，账本分区改变且不得传旧 Bookmark。新请求按 DA07 建立水位。删除分区中的 Resource 与 Generation 两项，必须观察到错误书签。多库同一请求按库各一次选择，缺一项时不开任何端口。端点同代但指纹不符先报 data.schema，未激活报 data.stale。

2026-12-24 用 SDK 11.0.101、C# 14/15 的独立签名程序集复核。三引用选择与手写调用通过，显式增加 Sqlite 后成功编译 DataLease 构造，移除即 CS0246。仅验证引用边界。

本地复验使用 JDK 25、Spring JDBC 7.0.12 和 JUnit Platform 6.0.3。按下表提交取 `AbstractRoutingDataSourceTests.java` 与同目录 `StubDataSource.java`，放入同一测试编译，运行 `org.springframework.jdbc.datasource.lookup.AbstractRoutingDataSourceTests`。8 项均通过。实测上游 strict 配置下，未命中的非空键抛错，null 键仍可选默认目标。RT03 同时禁止后两类未注册输入。该记录仅证明上游分支。

## M4 独立安装和联合验收

RT08 从空消费者关闭传递项目引用，引用 Routing、Data 与 Core，读项目资产和程序集直接引用，禁入 Sharding、Projection、Cloudflare、Repositories、Roslyn 和迁移工具。M、A、N 各跑 RT01–RT05 纯选择与接口用例。同轮单独按 RT01 行为测试引用实装 Sqlite，M 跑文件库，A/N 用内存端口，复验开关和 RT06–RT07。删去行为工程的 Sqlite 编译引用且禁用隐式资产，DataLease 构造须编译失败。记录每次解析的分配、表构造次数、端口数，热路径一次索引命中，一个租户失败不增加其他租户的请求。

`tests/framework/F32/RouteIsolationTests.cs` 从已安装包执行 RT01、RT06 和 DA01、DA07，按 C13 核对作用域释放。再移除 Routing 用单条 DataRoute 装配，仍完成同库读写。升级失败时保留最后有效部署快照，切换之后只能更高代回迁，不复用已撤销租约。

## 上游行为与实施映射

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
|---|---|---|---|---|
| 1 | [initialize](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-jdbc/src/main/java/org/springframework/jdbc/datasource/lookup/AbstractRoutingDataSource.java#L122-L136) | [initializeSynchronizesTargetDataSourcesToResolvedDataSources](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-jdbc/src/test/java/org/springframework/jdbc/datasource/lookup/AbstractRoutingDataSourceTests.java#L132-L150) | RouteDirectory 在启动前冻结所有候选，拒绝双 Direct 和缺失登记。 | RT02 篡改输入不得改变已发布目录。 |
| 2 | [resolveSpecifiedDataSource](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-jdbc/src/main/java/org/springframework/jdbc/datasource/lookup/AbstractRoutingDataSource.java#L160-L171) | [dataSourceIsUnSupportedType](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-jdbc/src/test/java/org/springframework/jdbc/datasource/lookup/AbstractRoutingDataSourceTests.java#L64-L74) | 受信槽解析只接受已验证目标，禁止运行时类型查找。 | RT04 跨租户槽名不打开端口。 |
| 3 | [determineTargetDataSource](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-jdbc/src/main/java/org/springframework/jdbc/datasource/lookup/AbstractRoutingDataSource.java#L239-L249) | [setTargetDataSources](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-jdbc/src/test/java/org/springframework/jdbc/datasource/lookup/AbstractRoutingDataSourceTests.java#L27-L49) | 显式 KxContext 替代线程状态，先确定唯一目标，再开请求。 | RT01 同键两个租户各得原定资源。 |
| 4 | [lenientFallback](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-jdbc/src/main/java/org/springframework/jdbc/datasource/lookup/AbstractRoutingDataSource.java#L239-L249) | [setDefaultTargetDataSourceFallbackIsFalse](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-jdbc/src/test/java/org/springframework/jdbc/datasource/lookup/AbstractRoutingDataSourceTests.java#L95-L111) | 对不存在的直接映射不回落。 | RT03 未登记的租户不能访问共享资源。 |
| 5 | [lookupKey == null](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-jdbc/src/main/java/org/springframework/jdbc/datasource/lookup/AbstractRoutingDataSource.java#L241-L247) | [setDefaultTargetDataSourceLookupKeyIsNullWhenFallbackIsFalse](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-jdbc/src/test/java/org/springframework/jdbc/datasource/lookup/AbstractRoutingDataSourceTests.java#L114-L129) | 上游 null 键可走默认项，Kx 在取键前拒绝缺失身份。 | RT03 空租户进入任何槽都算失败。 |
