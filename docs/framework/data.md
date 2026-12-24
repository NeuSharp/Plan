# Data · 业务层数据库的领取与验收

主责 F30。`dotnet kx new Shop --starter data` 生成不含远端账号的本地消费者，`dotnet kx build` 先编译 Shop.Schema，`dotnet kx test-slice data` 用临时文件库运行。三个命令是待交付 CLI。低层直接写 [SQL](sqlite.md) 和高层 [仓库](repositories.md) 使用同一快照。公共入口与传播语义见锁定的 Design 同名页。

## M1 先从应用写失败用例

在 `src/Kx.Data/` 冻结 Contracts.cs、DataRoute.cs、KxDataException.cs 与 API 基线，核对 Kx.Generation=1；消费者 `tests/consumers/Kx.Data.cs` 只引用已安装包。静态绑定与会话、事务与提交器、宿主夹具、部署输出读取四路可同时写用例，统一以测试时钟 1000、已验证 T=A、主体 u1、数据库 orders、Generation=7、指纹 64 个小写 a 为输入。M1 只冻结签名、独立手写输入、预期与失败编译，不运行候选实现。DA01–03 在 M2 运行，Boot、仓库和生成式整链在 F30。测试编译显式引用 Core、Sqlite、Data，手写 IDataEndpoint、IDataCommitter 和 IWriteSet 必须覆盖 SupportsSession、RequireSession 和共享 DataBudget。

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

- DA01 `RoutingTests.cs` 为 IDataSession 和测试桩均新增只读 Generation，验证本次开租约的值为 7，子会话继承同一值。两个作用域的 A、B 共用同一部署槽，端口分别只打开一次。A 内 DAO、明细仓库和主仓库取得同一会话。B 不能得到 A 的对象。无主体、无租户、缺库、错引擎、重复映射、错误指纹、旧代和缺失输入槽，逐个验证异常和物理调用数 0。一次性切到 8，再用 7 的门面，写入 0 次。预开后工厂、DAO 和仓库取得同一引用。GetOpened 对未开、开启中、错身份、已释放分别报 data.unbound、data.busy、data.identity、data.stale，端口调用数不增加。禁止以 Open 的默认模式覆盖已开流程。禁用流水线中的生成插件后手写同一图重跑。
- DA02 `LeaseTests.cs` 首个委托挂起时第二个调用立即 data.busy，首个完成后可再用。释放过程中注入取消与两个清理错，保留首错，所有资源各关闭 1 次。跨请求借用、把同一 DTO 放进新 root、父会话在子事务中调用、游标逃逸均不能开启后续 I/O。取 now=1000、deadline=1000 和预取消分别验证 Core。预开后不解析、开域失败、仓库构造失败、CompleteAsync 书签存储失败和正常使用各跑一轮。按已发写结算、CompleteAsync、scope、预开会话兜底、宿主句柄的顺序逐项清理，确认每个 Owner 仅关闭一次，未发布的租约由 OpenAsync 失败路径收回。
- DA03 `ExceptionTests.cs` 以结构化唯一键、外键、CHECK、非空、数据库繁忙、限流、零条与多条单结果、未知写入、提交后映射失败分别核对 Code、Outcome、Retryable。将异常字符串换成伪造的唯一键文本，缺少结构化证据仍为 data.provider。检查日志和外部响应无姓名、凭证、SQL、绑定值、书签。

签名验证记录（2026-12-23）。使用 SDK 11.0.101 的 csc 和 Microsoft.NETCore.App.Ref 11.0.1，将 Design/data 两段 C#、上方 OpenOrders 与改用 GetOpened 的变体一起编译。另用最小手写依赖桩提供 Core、SQL、DataRoute、DataRequest、组合标记和 RequestResources。调用方 await OpenAsync，取回预开实例并 await CompleteAsync。C# 14、15 在 nullable 和警告即错误下均编译通过。此试验只检查调用形状，未执行租约或存储逻辑。

## M2 主包并行完成

Data 的 M2 在 Analyzers M2 提供驱动后接入 `src/Kx.Analyzers/Features/Data/` 和同名测试。按 [Analyzers](analyzers.md) 的 N10 在 DA05、DA06 复用 KXDATA001–003 向量，分别以 Data 单包和附加仓库声明的签名夹具验证，安装时复测真实包。运行库不依赖分析器。

1. 单目标绑定线在 `DataSources.cs` 复制、校验并编索引。`DataRequest.cs` 独占本次的租约表，Opening → Open → Completing → Closed，失败释放未登记对象；异步操作不持锁。`DataSession.cs` 统一终结检查，`BudgetExecutor.cs` 包装 IExecutor，绑定冻结语句的作用域与分类。DA04 依次发 32 次计数，第 33 次 data.budget 且调用数不增。以 `var budget = new DataBudget(2,20);` 给两组分别调用 `sources.Bind(endpoints, committer, budget)`，各读一次，再走 journal 查重，须 data.budget、stage 未进、总派发 2、Remaining=0。对调顺序也只派发两次。并发争最后一次只一方通过。请求页长 21 时派发为零，20 加探测行允许。执行超限返回只报告已知统计与错误，不重发。拿不到 read/write 统计时保留 null，不记 0。按静态查询 ID 输出耗时、行数、计划与物理查询数，先查一页 20 个父项，再对每项单查一次子表，核对总派发 21 次。改成一次连接查询后派发应为 1，保持父项次序、去重和空子集结果。
2. 事务线在 `DataWork.cs`、`TransactionFrame.cs` 维护显式父子句柄和 rollback-only。DA05 在 M 的现有单测工程显式引用 Sqlite.Local 与 Microsoft.Data.Sqlite，按 DA01 从独占已开连接构建 LocalData，使用真实文件库执行事务，关闭后另连强读。外层写 1，内层写 2 后抛错，外层捕获并写 3。Required 无提交且报 data.rollback_only，已测支持的 Nested 读到 1、3。Mandatory 无父、Never 有父、RequiresNew、D1 同步回调均在回调前拒绝。两种 Transaction 直接使用同步 lambda 和本编译同步方法组，各通过一次。异步委托、预存 Func、转发参数、外来方法组及强转回委托各报 KXDATA001，动态实参按 N10 检查。以手写同步 next 委托验证策略进入后才创建子仓库，目标抛错保留原错且整组回滚。外层故障后内层不可见。异步伪装只能运行时判定的变体回滚且零外部效果。每个断点检查父会话的恢复。
3. 提交线在 `WriteSet.cs`、`CommitGuard.cs` 冻结有序 SQL 与事件，只通过 IDataCommitter 提交。DA06 同一操作键 k、同一请求两次，得到 Committed、Duplicate，响应内容相同且互不别名。换请求返回 Conflict。无 committer、非 Primary、已有交互事务、预先超限的请求或响应均零派发。M2 用记录型提交器，M3 换 SqliteJournal。先强读查重，命中时 stage 调用 0 次。查重挂起时，再用先前捕获的 session.Sql 终结查询必须零派发。提交器的 journal 只能在本次调用内使用，结算后再调用零派发。先登记一项正确写入，再以不同会话调用 RequireSession 并在 stage 内吞掉异常，仍须一次查重、零写、data.foreign_session。仅在 stage 内可判定的跨会话、重复意图键、重入、17 项或累计超限用独立新键，各允许一次查重、零写派发。CommitAsync 的 stage 以直接同步 lambda 编译通过，改为预存 Action、外来方法组或动态实参分别报 KXDATA001。捕获写者由 KXDATA002 诊断，另在无插件运行时夹具验证关后再用 data.stage，零新增 I/O。把提交回执改成断线，返回 Unknown；核对一次取回已存响应，绝不第二次执行。已提交而解码失败、外层未决、明确回滚、未发分别测试。
4. 会话线在 `FlowCoordinator.cs` 完成书签读写。DA07 使用持久账本。先用 SupportsSession=false 的 D1 端点加有效 flow 和账本，ReadYourWrites 只开 Primary，previous=null，ReadMode=Primary，Begin、End、OpenSession 均为 0。对同一 flow、revision=4 依次 BeginAsync 两次，R1、R2 各有独立 Ticket。R2 检出 R1 未退出，须用 first-primary 只读，先 EndAsync 推进至 5 但仍受保护。R1 后到的 CAS 失败不能覆盖，两个 DataCompletion.PrimaryNext 均含 orders。第三请求强读确认并取得书签，EndAsync 推进至 6、解除保护，第四请求才可使用新书签。缺记录、空书签、用户变化、资源代际变化、另一个租户均不能使用原书签。在写入后只给最终一致缓存预置旧值，ReadYourWrites 必须读取数据库。未使用会话时以 accessed=false 退出，不推进水位。分别模拟已访问但空书签、EndAsync 失败、已发写与 EndAsync 之间进程退出，首次写不回滚、同键不重发。新进程复用账本时旧 Ticket 在场即走主库，未核清不得因超时解锁。没有可靠流程状态时端口不得选择副本。另预置 v1 书签和旧缓存，先 OpenAsync(Primary,flow,ledger) 持久占票，再付款到 v2，分别在 End 前杀进程及正常 End 两轮。重启续读须 first-primary，旧书签传入与缓存命中均为零，已提交时只见 v2。未决票只准强读核对，无终局不放行新写。核清旧票后新读取得书签才恢复普通续读。去掉占票必须能复现错误复用。
5. `tests/Kx.Data.Tests/DeploymentHandoffTests.cs` 构造部署输出与已授权路由的对应夹具。工具不在请求作用域内运行。核对来源、目录与资格通过后才把预选路由交给 DataSources，适配逻辑在应用入口。CLI 解析和驱动归 [Migrations](migrations.md)。

## M3 适配器、部署交接与隔离验证

`src/Kx.Data.Cloudflare/CloudData.cs` 处理资源借用、Default/Session 与 DO 身份；`src/Kx.Data.Reliable/ReliableData.cs` 只做提交器与 SqliteJournal 的适配。镜像测试目录 `tests/Kx.Data.Tests/`、`tests/Kx.Data.Cloudflare.Tests/`、`tests/Kx.Data.Reliable.Tests/`。M3 在各自工程分别验证桥，M4 再用关闭传递项目引用的安装消费者复测。DA07 用只实现 ID1Session 的原生端口，禁主库 Prepare 和 Batch，分别传 first-primary、旧书签和 first-unconstrained，检查唯一一次 OpenSession、该对象的序号读取和最终书签，失败与关闭都只释放一次。Local 用 [SQL 直接执行与原子守卫](sqlite.md)，D1 用一次 batch，DO 用一次同步 transactionSync。拒绝在 DO 回调内等待网络。原生负对照不交付给用户入口。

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
- stock 的 A=(2,1)，B=(7,1)。A 的 01、02、03 同为 u1、paid、v1、100，B 的 04 时间 101。复现这组原语对照用 o1 时间 99，与下方独立付款切片的 100 分库。A/v1/o1 直接计数 1。以相同版本写 o2，两端 CHECK 均失败，A=(1,2)、B=(7,1)、事件仅 A/o1、guard 为空。按 created_ms 与 id 同降序取 3 得 03、02、01；页长 2 且游标 (100,02)，续取只得 01、o1。相同租户与买家条件必须在两页均出现。
- 只在负控移除 guard 插入，再写 A/v1/o2，两个宿主直接计数均为 0，却读到 o1、o2 两个事件；下一次宿主事件各自仍能读到 2。D1 本地取得非空书签，交给新 session 可读 o1。不能据此推断实际异地副本延迟。移除负控后用干净库重跑正例。`Kx.Data` 的产品验收要另在实际 Schema、SqliteJournal、完整 Operation、每个 DML 守卫和应用程序集上复跑，不能以简化表替代。
- DA09 `BindingLifecycleTests.cs` 用真实 ReliableData 和 Local 文件库提交后立即关域并重启。旧 journal 调用零派发，另开同租户同库 Primary 并以原目标配置新建 SqliteJournal，只领取原意图一次，异租户领取零条。提交成功后立即以新请求读取；D1 从上次 flow 接续，DO 路由到同一对象。更换租户、对象 ID、主从、旧部署、恢复后的旧书签、内容相同的伪句柄均拒绝错误复用。真实跨区域副本及每种读约束单列 C，未分配时记 blocked。

### DA10–DA12 部署状态与请求准入

此处只实现 `tests/Kx.Data.Tests/DeploymentHandoffTests.cs`。前两阶段使用静态记录，在 E12、E18 用 [Migrations](migrations.md) 的 MG01–MG03 实际结果替换。CLI、清单检查、驱动协议、预检、重启和回档步骤由独立迁移工具交付，Data 工程禁止引用工具及其驱动。

- DA10 读部署器已验证输出，逐条校验 `version,action,database,resource,engine,generation,bindingVersion,head,fingerprint,state,observation`，与锁定清单、目录、授权租户及目标快照比对。只有最新 verify、head=target、state=Ready 且无未决尝试才映射到 DataRoute。伪造 action、混用其他绑定版本、过期 head、将 Applied 直接视作 Ready 均被拦截。Ready 且指纹匹配时首次打开一次。缺资格、状态未决、已隔离或恢复仍为 Blocked，入口拒绝 data.provisioning，物理打开次数为零。错代 data.stale，错指纹 data.schema。分别提交过期和最新的 verify 结果，旧结果不得重新放行。删除工具后同一已部署应用仍能启动和读取。
- DA11 A、B、C 三库从 1 升 2。只给 A/C 新代 Ready，B 在执行后中断，两次重启均不执行 DDL、不向待定库派发请求。确认 B 历史、结构与数据后再转 Ready。另测 n=0、reserve 后未判明是否发出，以及 DO 首次唤醒尚未通过供应。旧进程的 active 回调撤销后新操作在派发前失败。
- DA12 将外部已确认效果 e、本地未确认操作 q 和旧缓存、书签、租约交给恢复夹具。回档待核期间停写、停止新意图和 Relay。无独立回执保持隔离，不得重发 e 或 q。核对 e 的外部终局并单独确认 q、重建去重和授权、验证新代读取后才依次恢复读、写与派发。工具输出只读清单，宿主负责切换与准入。

## M4 独立安装与联合验收

DA13 以独立临时工程安装 Data、Data.Cloudflare、Data.Reliable，分别使用手写表与生成表；只取 Data 不得依赖 Routing、Sharding、Projection、Repositories、迁移工具、Cloudflare SDK、Reliability、Boot、测试程序集或 Roslyn。关闭隐式传递项目引用，按目标保存导出、首次打开、每次查询的分配、物理次数和内存。最小 Local 访问与原生 SQL 使用相同六列、数据、缓存温度和请求数。出错时先停新写和新意图，保留所有未决键，只回到可读现有 schema 和历史意图的版本。

F30 `tests/framework/F30/TenantCommitTests.cs` 由 Data 负责，从冷安装建立两个租户、两资源、一个会话、一条真实查询和一条原子命令；每次切换主体或资源都另开作用域。F31 复用相同数据测试生成仓库的多表提交。M3 不依赖整个业务应用的验收。完整组合必须使用实际包；行为不一致时先回写 Session/Repository/SQL 的提供方并重验所有相应用例。

**DA08 / DA09 可选付款切片。** 在 TenantCommitTests 先用手写同形 SQL（订单节点用 ExpectOne 等价的版本更新），F31 的 `tests/framework/F31/OrderRepositoryTests.cs` 用真实 StageUpdate 复用同一向量。仅组合消费者显式安装 Core、Sqlite、Data、Data.Reliable、Reliability 和 Reliability.Sqlite，M 增加 Local 与驱动，D1 和 SQLite DO 增加 Data.Cloudflare、SQL 云桥、Abstractions 和入口实现。每轮独立部署 S7 六列表、stock 以及 Reliability 的五张技术表，登记持久去重的 order.paid，`sources.Bind(endpoints,new ReliableData(targets,clock))`。A/o1/u1/new/1/100，A 库存 (2,1)，B 同键库存 (7,1)。授权后 Primary 开域。D1 续读场景用 DA07 的保护票，账本按同一 flow 持久登记。操作 Scope=order.pay，Key=c1.2.o1.01，请求为 UTF-8 `1|A|u1|o1|1|paid`，响应十六进制 `00000000000000070000000000000002`。先按原键 LookupAsync，未命中且无未决尝试才读付款前快照。CommitAsync 同一写集按顺序 ExpectOne 库存版本 1 扣一、StageUpdate 订单为 paid、Publish 同键 order.paid 和原响应，reusableKey=true。Local 事务、D1 单批、DO 同步事务分别在已提交但回复前断线，等父结果结算后关域。新授权入口以相同操作 LookupAsync，返回 Duplicate 和原响应，stage 不再进入，A=(1,2)、订单 paid/2、一个意图一条操作记录、B 不变。错库存版本和错订单版本两轮均整体回滚。未知时不得靠空查重重试。E14 把 Publish 换成 PJ03 的一次 Stage，禁止双发。C 未分配不得用本地绑定替代。

**付款故障实测。** 2026-12-24 以 Node 24.23.0、Wrangler 4.176.0、workerd 1.20261216.1 的离线 D1 batch 和 SQLite DO transactionSync 执行订单、库存、操作与意图的简化表探针。提交后以 HTTP 503 丢弃结果，禁用付款请求重试。停止进程，原持久目录重启，D1 新 first-primary、DO 新事件均读出 A paid/2、库存 1，B new/1、库存 7，原键响应与上述 16 字节相同，意图 1、守卫 0。再换键并故意保留旧订单版本，先扣库存再触发 CHECK，两端重开状态均不变。此例未跑 Kx、完整五表、跨区副本或流程账本。

### DA14 跨对象投影与停写重建

**用户验收。** 订单已提交时，即使队列积压也能按回执在详情页读到至少该版本，不能再执行付款。买家列表暂时未达到该版本时显式等待。D1 读取与 DO 修改绝不同事务。不选择组合模式的单库应用不生成额外表、绑定、后台任务或查询。

DA14 交付在独立集成消费者。数据主包及其单测项目不依赖下列包。TenantCommitTests 调用 `tests/framework/F30/ProjectionTests.cs`，后者仅验证 Data 端已确定的绑定、写集与独立会话。按下述固定输入记录 IDataWork.CommitAsync 的接收与返回，用已安装的 Data 适配器和 S9 的静态语句组成一笔写集。新包在 E14、E18 按真实装配加载，禁止让 Data.M4 或 F30 等待可选包。配置 `orders`、`order_view`、`orders.snapshot`、7 代，时钟 1000。A、B 同键 o1 的来源分别交给受信目录内的 DO，125 桶通过 SH01 确定，每租户一个独立索引目标。E14 按 RT01 验身份，再用 SH01 核对唯一写入端，最后按 PJ01 核对水位。单库对照工程移除三包后 DA01、DA08 不变，SQL 记录无投影表访问，默认模板资产不含新包。

1. **F30 端口及 E14 真实组合。** `tests/framework/F30/ProjectionTests.cs` 核验真实绑定与缓存旁路。完整消费用 `tests/framework/E14/OrderProjectionTests.cs`，由 Data 负责人在独立 Shop 应用显式引用仓库、可靠桥、队列、DO 与 D1 适配。按命令、索引消费、详情查询、核销分四个作用域。来源写入用 RP17 的显式 Stage。Outbox 的目标登记为普通字节队列，A 与 B 的 orders.snapshot 分别绑定实际 orders-a 与 orders-b。以每租户独立 QueueBus 发送，按实际队列名登记 Source。先证明独占写权限并逐批验证单一租户，消费端把 Delivery.Original、原键及解码 payload 一起交 ApplyAsync。故意交换绑定、两个租户共用同一源或让批次主体与已验证来源不符，前两项启动拒绝，后一项在首次业务调用与结算前拒绝整批。A、B 都有 p1.7.1.o1，核对两份凭据和收件记录均以租户隔离。队列已确认、索引已确认、核销已确认三次分别停进程，重复恢复两次。完整终态下每个版本恰一条接收记录、一个凭据、零未核票。需要新部署和真实队列的结果归云端列。无此环境保留未验，不得用本地桩替代。
2. **E14 固定向量和失效。** A/o1 写 v1 new 和 v2 paid，B/o1 写 v1 new。立即查 A 的 v2，D1 无行则回源一次得 paid，带水位列表为 Pending 而且 DO 调用零次。先入 A v2，后 A v1，再 A v2 重复和 B v1，A 保持 v2，B 独立。篡改重复帧拒绝，已见 v2 再送同版本不同内容须触发冲突。带水位前预填索引旧值缓存，按 F06 断言缓存访问和陈旧写回均为 0。在容量 2 的单对象，原两票未核销时第 3 次新写整笔撤销，包括操作记录和聚合。核销 v2 后重开新命令写 v3 墓碑，分别重投 v2 与 v1 均不复活。给不同键旧代事件测试 epoch 拦截，目标凭据与接收记录均不增加。改掉版本分支后必须读到错误的 v1。分别走 1、2、256 票和对应超限一项，激活 80% 与 60 秒告警的上下一点。告警只作观察，禁止自动删票。
3. **E18 迁移与恢复。** SH07 与 PJ10 使用同一外部部署记录，先挂起一张未核票阻断 Drain。证实消账后冻结旧写者。A/125 从槽甲搬到槽乙，B/125 保持原位。禁止根据旧 D1 列表反建 DO，禁止第二次激活。按桶复制完整快照与恢复记录，主库逐键验证历史操作、响应、墓碑和授权。projection_gate 按 SH07 验零票后单独重建。其余技术记录有无法归桶者拦截拆分，改为整对象搬迁并核验资源流。旧写者、书签、游标、缓存和迟到帧均失效。切换后用原操作重放、再提交一个新键并读回，旧效果次数不增加。部署日志与索引各自的检查点由 SH08、PJ10 验证，E18 校验组合结果。

旧版迁移先重编译引用 Projection 类型的消费者和 N10 签名夹具。检查主包无类型转发，未改协议的历史字节仍可核对。映射变更必须重新冻结并换代。回归失败时暂停新命令和新发布，保留所有未决键，按已确认代际和恢复证据重新发布。原语实测记录随投影实现步骤移入 [Projection](projection.md)。

2026-12-24 用 SDK 11.0.101、Microsoft.NETCore.App.Ref 11.0.1 的 csc 将公开声明分开编译为签名夹具。Core、Sqlite 和 DataSources、DataRequest 的依赖为手写桩。Routing、Sharding、Projection 的 M1 消费代码及仓库 RP17 的 Stage 在 C# 14、15 下均通过 nullable 和警告即错误。移除 Projection 引用后访问该命名空间，两轮均给出预期 CS0234。该实验只验证名称、静态类型和程序集可见性，未运行库实现、AOT 或云部署。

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
| 9 | [DefaultEventPublicationRegistry.processFailedPublications](https://github.com/spring-projects/spring-modulith/blob/cddf6c95407175be34ffd401b19ca72c85dd60f5/spring-modulith-events/spring-modulith-events-core/src/main/java/org/springframework/modulith/events/core/DefaultEventPublicationRegistry.java#L228-L247) | [processFailedPublicationsUsesRemainingInFlightWhenLessThanBatchSize](https://github.com/spring-projects/spring-modulith/blob/cddf6c95407175be34ffd401b19ca72c85dd60f5/spring-modulith-events/spring-modulith-events-core/src/test/java/org/springframework/modulith/events/core/DefaultEventPublicationRegistryUnitTests.java#L108-L134) | 在来源同事务占用额度，独立目的端回执才释放，另测停写恢复。 | DA14 重投、乱序和重复核销不能改变最终版本或多减一票。 |
