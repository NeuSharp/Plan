# Projection · 权威写入、核销和查询重建的独立领取

F34 由 Projection 负责。交付 `src/Kx.Data.Projection/`、`tests/Kx.Data.Projection.Tests/`、`tests/consumers/Kx.Data.Projection.cs` 和 `tests/framework/F34/`。运行包只直接引用 Core、Data、Sqlite。角色先由装配层授权，来源、索引、核销和回源各自新建会话，无分片的单库来源也能完整交付。

## M1 从“已付款，列表还没更新”开始

PJ01 在 `ProjectionContractTests.cs` 和独立消费者冻结 Design 的全部公开签名、可空性、`Kx.Generation=1`。写服务把付款 CAS 和 `store.Stage(w,image)` 放在同一 `session.Work.CommitAsync` 中。响应提前编码代际和新版本各 8 字节大端，成功提交后才给用户受保护的水位。重复命令比较的是原请求，查重前禁止按已变更状态重算响应。新授权查询的消费形状如下。

```csharp
var plan = new ProjectionPlan("orders", "order_view", "orders.snapshot", 7,
    originFingerprint, indexFingerprint);
var store = new ProjectionStore(plan, indexSession, origin);
var minimum = new ProjectionStamp(7, "o1", 2);
var detail = await store.GetAsync("o1", minimum);
var list = await store.ListAsync("u1", 2, null, minimum);
```

索引未更新时，详情只回源一次给出 paid，列表返回 Pending、空数组和空游标，不向来源枚举订单，不触发付款。补入 v2 后详情和列表都读索引，回源新增调用为零。继续交付 v1、重复 v2、删除 v3 和迟到 v2，v3 墓碑保持。复制中断时仍以旧代为准，重开核实连续前缀、授权和回执才切换。分别由 PJ08 和 PJ10 复用本向量。固定时钟 1000、租户 A/B、买家 u1、订单 o1、创建时间 100。M1 手写两个独立快照指纹（分别 a、b 重复 64 次）及调用预期，列表仅在宿主批量复核后交付。最小夹具以手排收发和内存记录型提交器交付，无需等待部署工具或队列。另建未安装包的应用，对照普通 CRUD 没有开销和额外表。

PJ02 `ImageCodecTests.cs` 先手写期望。v2 paid 为 `010000000000000007026f310000000000000002027531000000000000006400000470616964`，消息键 `p1.7.2.o1`。覆盖 Id 含点、1 与 64 字符、空值、2048 字节、2049、非法字符、负时间、非正代际与版本、有值墓碑、非 0/1 标记、截短、尾缀、未知协议、前导零、溢出与旧代，错误均在业务写之前产生。编码输入和已交付结果分别改动原数组，另一个请求看不到变化。`ImageCodec.cs` 与 `ProjectionRebuild.Reencode` 共享同一严格解码，重编码只改变代际字段。

## M2 四条线并行

**表与来源。** `ProjectionTables.cs` 按 S9 的列序、类型、主键和索引固定静态表描述器。来源 projection_gate、projection_ticket、projection_source，索引 projection_epoch、projection_receipt、projection_item。只用受控 DSL，禁止 raw、运行时猜表与绕过授权。迁移由应用在部署时完成，库启动不做 DDL。经营表和授权由应用提供。M2 在单测工程显式引用 Sqlite.Local 与驱动，运行真实 ProjectionStore、Data 主包和本地文件库，用独立实现 IDataCommitter 的测试夹具执行单库原子变更。M3 复验各入口桥与重建，M4 仅验独立包。

- PJ03 `ProjectionStage.cs` 在同一会话比对来源身份、Schema、代际、主库与写集。故意让路由、端口同时指向缺 projection_receipt 的旧快照，预期指纹来自独立 S9 证明，未获兼容授权，构造须 data.schema 且业务 SQL 为零。再交换两个指纹，来源同样失败。业务 CAS 后依次预占 pending、插票、写快照和 Publish，首次 v1 只能插入，之后从未删的 v−1 递增。每个直接修改紧邻计数守卫，任何一步失败必须连同业务修改、意图和去重登记一起回滚。注入外会话、错代、旧版本、删除后新建、首次 v2、容量满和误用普通 CRUD，确认不存在未配套的意图。F08 的 N10 按 `Kx.Data.Projection.ProjectionStore.Stage` 核验第一形参恰为 Kx.Data.IWriteSet，返回 ProjectionStamp，第二形参 ProjectionImage 与 Store 属同一程序集。缺包时 Data 仍能分析。仅命名相同、旧命名空间、伪造元数据或额外形参不能命中受信符号。直接在调用处传 w 正常，保存到域外字段命中 KXDATA002。禁止把无诊断等同于命中受信符号。
- PJ04 `ProjectionApply.cs` 只处理经受信端口核对的同一 Delivery 的原键、原帧和载荷。以原帧为请求，Scope 取 `projection.apply`，一次提交登记接收、插入带本代 active 检查的凭据、更新或插入投影。各可变列仅当新版本更高才替换，WHERE 允许版本不同或 image 完全相同。旧版仍匹配一行且不改变值。相同版本异文零行触发回滚。预填同版本异文行但不填接收键，单测须实际经过 UPSERT 的冲突分支。另以同键异帧命中去重冲突。保留 Committed、Duplicate、Conflict、Unknown、PendingParent 区别。
- PJ05 `ProjectionReceipts.cs` 以 PendingAsync、HasReceiptAsync 和 ConfirmAsync 组成核销循环。先读来源前 8 张票，再在隔离的目标主库查询每张凭据，命中后才新开来源会话以 `projection.confirm`、键和原载荷核销。精确删一票、pending 减一和去重在同一提交。测 0、1、8、9、17 张同一毫秒票，检查点持久化最后已检查的 (created_ms,event_key)，尾部回绕。第一张缺凭据不得阻塞第九张，下一轮补到后再确认。核销后丢回复、重试两次仍只扣一次。禁止承认仅入队的票、错代、同键异文或缺主库回执。过保留期未取证时保留票并隔离核查。
- PJ06 `ProjectionRead.cs` 同时覆盖 Index、Origin、Pending、缺失、版本不足、墓碑、撤权、取消和过期。返回值必须匹配已授权租户、Id、版本和编码元数据。索引只读一次，调用回源至多一次，回源结果仍旧时给 Pending。明确最新或写权限判断完全走权威来源。无 minimum 允许已授权的最终一致读。
- PJ07 `ProjectionPageTests.cs` 用同一时间戳的 33 条记录和第二租户，验证 1、2、32 项及越界。取 size+1 并在同租户、同组、未删的前提下应用带括号的降序时间和 Id 续页。Next 来自交付的最后一项。带水位最多两次主库读，删除已达到水位时列表不包含墓碑。非法组、主体更换、已撤权游标、旧代、当前行与编码不符、换页时删除、改组后授权变化逐个断言。跨对象枚举与缓存调用为零。保留 u1 组权限，在索引滞后时把 o1 改属 u2，分别让 o1 成为无水位续页的返回行、传入锚点。CanReadAllAsync 一次复核全部键，任一失败零解码、零交付、无 Next。权限源超时亦然。

## M3 交付、故障和恢复

PJ08 `ProjectionDeliveryTests.cs` 以受控单库提交夹具逐步执行 S9 原子批次并手排投递，F34 再换成真实 Data.Reliable、同库 journal 和消息入口，先做单来源与单索引，再分配两个隔离来源。A/o1 写 v1 new 和 v2 paid，B/o1 写 v1 new。立即查 A 的 v2，D1 无行则回源一次得 paid，带水位列表为 Pending 而且 DO 调用零次。先入 A v2，后 A v1，再 A v2 重复和 B v1，A 保持 v2，B 独立。篡改重复帧拒绝，已见 v2 再送同版本不同内容须触发冲突。带水位前预填索引旧值缓存，按 F06 断言缓存访问和陈旧写回均为 0。在容量 2 的单对象，原两票未核销时第 3 次新写整笔撤销，包括操作记录和聚合。核销 v2 后重开新命令写 v3 墓碑，分别重投 v2 与 v1 均不复活。给不同键旧代事件测试 epoch 拦截，目标凭据与接收记录均不增加。改掉版本分支后必须读到错误的 v1。A、B 各用独占的物理队列 orders-a、orders-b，逻辑目的 orders.snapshot。受信部署先验生产权限，接收按物理源和已验证租户核对整批。错绑、混租户、未知 Source 在任何 Ack、Retry、解码、查询前拒绝。确认未知时按原键、原帧强读，隔离未落地不能 Ack。按 v2、v1、v2、墓碑 v3、旧 v2 顺序重放，保持墓碑。

PJ09 `ProjectionPressureTests.cs` 分别跑容量 1、2、256，超限一项整笔回滚，已提交的原命令仍可查重。离上限 80% 向上取整的前后各一票、最老票 59999/60000 毫秒分别断言告警。上限 256 时 204 不触发，205 触发。去掉核销任务、延迟一组凭据并切断一个租户的投递，其他租户继续处理。告警只含指标和位置，禁止输出实体、租户、正文或自动删票。时间不是核销依据。

PJ10 `ProjectionRebuild.cs` 负责新代重编码，部署消费者 `tests/framework/F34/RebuildDriver.cs` 控制隔离的单资源离线批次。在外部部署日志登记冻结身份、源桶、目标代、末键和审批摘要。先让一张未核票阻断 Drain，消账后隔离旧写者。每轮最多迁 64 条，按字节和平台约束缩小批次。部署消费者直接用离线迁移通道的单库原子批次，将影子投影与 `projection_checkpoint(tenant,bucket,generation,source_snapshot,batch,last_id,cumulative,digest)` 一起写入。主键前三列，批号从 1 连续、末键严格递增，用旧批号和末键作 CAS。摘要为按键顺序、各 image 前加 u32 大端长度的当批字节 SHA-256。首批只插入，后续只更新一行。按同样的 8 列增加只追加的 `projection_batch`，再附 ownerEpoch、fence，以 tenant、bucket、generation、batch 为主键。进度与批表均为 STRICT、非空。tenant、source_snapshot、last_id 取 BINARY 文本，digest 为 32 字节 BLOB，其他取整数。`projection_fence(tenant,bucket,generation,ownerEpoch,fence)` 主键前三列。首次写检查点用 INSERT SELECT 加同代、同所有者与 fence 的 EXISTS 条件，后续更新用同样的条件。按 Design 的 CommitBatchAsync 在同批紧随检查点插入 projection_guard，再清空。fence 4 在 5 之后更新零行必须触发 CHECK，重开影子行、凭据均不增加。仅将守卫挪至批外，重开多一行及一份批凭据，必须检出。直接计数须恰一行。任何失败连同影子数据和批凭据全部回滚。每批重启从目标强读验证并回填已确认前缀。故意在写行未写检查点、已提交未确认、部分 Compare、目录切换前后中断。按 F19 对照旧任务持有者延迟回写目标检查点的情况，同步校验部署 ownerEpoch 与当前执行 fence，旧回写零影响。强制反例为错一条墓碑但总数不变、旧代写者迟到、过期游标、旧代查询记录仍留在缓存。不得出现两个活动写目标，不以行数相同判成功。以权威来源的新编码重建，不触发任何消息。单来源取桶 0，使用分片时由受信清单提供桶，移桶协议由 SH07 验收。验证未变更的旧来源记录在后续另一轮重建使用其已验证的原代际。重建批次不产生发布意图，切换后迟到旧消息进入隔离。每轮重建核对新授权、查询计划、逐键版本与墓碑。再按 Id 各建一个来源对象，登记后创建前断电，Reserved 未核清不得推进。将仅有墓碑的对象同时从 Copy 和 Compare 输入删去，独立冻结的权威目录仍须阻止切换。

**2026-12-24 本地复验。** 使用本地 Wrangler 4.176.0、Node 24.23.0 及 DA08 的 workerd，用两个不同名称的 DO、独立正负两个 D1，手排事件，不连接远程队列。简化原语夹具只保留 tenant/id、版本、状态、代际、票和凭据。A 最初 pending=2，过载请求回滚，仍为 v2、两条意图。接收顺序为 Committed、Committed、Duplicate、Committed。重复核销后仅剩一票。投影 v3 后旧帧 Duplicate，旧代投递 CHECK 失败。再请求读回 A v3 墓碑、B v1、4 条接收记录和 4 张凭据。去掉版本比较，反例 A 回退 v1。独立 Python/SQLite 3.55.0 文件库 130 行含 26 张墓碑。写第二批行后、更新检查点前由子进程退出 87，重开仍在 064，再至 128、130。相同行数改动一张墓碑能检出。上述实验覆盖顺序与故障原语，未运行 Kx 代码、真实投递、云端迁移或跨区域副本。 本轮独立重跑文件库前缀恢复，得到 064、128、130，26 条墓碑，相同行数异文可检出。另一组双内存库实验在第一批后将 ownerEpoch、fence 从 1、4 改为 2、5。旧任务先写影子行、追加凭据再更新检查点，条件更新为零，回滚后只剩原 64 行。新任务续至 130，删掉第二批凭据后末键与总数仍正确，逐批复核检出缺口。因此不得只保留可覆盖的最新检查点。

**批内中止复验。** 2026-12-24 用 SQLite 3.55.0 文件库将 fence 固定为 5，执行影子插入、唯一批凭据、按 4 更新检查点、计数 CHECK。重开影子与凭据均 0。仅把守卫移到批外，虽仍 CHECK 失败，重开两者各 1。此例独立于上述宿主重建实验，仅证明原子边界。

**成熟实现。** 以 JDK 25、Spring 7.0.12、Modulith 2.1.3、JUnit Platform 6.0.3 和 Mockito 5.23.0 重新编译并运行下表同提交的 DefaultEventPublicationRegistryUnitTests，7 项均通过。发布登记时间使用注入时钟，待发数量受当前在途数限制。Kx 的已交付核销点更晚，接收完成必须有目标持久凭据。

## M4 安装与联合回归

PJ11 关闭传递项目引用，检查消费者和程序集引用。单独安装 Projection 与 Core、Data、Sqlite，不得带入 Routing、Sharding、Repositories、云端 SDK、消息、可靠桥、调度器、分析器和部署工具。M、A、N 复验编码、只读路径、记录型提交与断言。未装 committer 的写入在 stage 前失败。M 用实际 SQLite 文件库跑故障与恢复，单包验收无需安装可靠桥。以去掉版本谓词、单独提交接收登记、先 Ack 后写入、恢复时省略墓碑作为四个必须失败的反例。保存每笔派发、占用字节、回源次数和最大在途票数。

PJ12 `tests/framework/F34/ProjectionReplayTests.cs` 与 DA06、DA14、S9、REL21、MSG19、CA11 合验。使用已经安装的真实包，先在 M 重跑 PJ08–PJ10 的真实桥与同库操作记录，C 列在隔离的 DO、D1 和两条真实队列分别演练入队后、索引提交后和核销提交后中断。每次原帧恢复两次。E14 另将查询仓库、分片目录接入。未开云资源或未验证真实授权时保留 blocked。升级时先审计旧票与已确认凭据，冻结新命令，验证旧 v1 帧仍能核销后才启用新进程。失败保留票、原帧和已发布代际，不自动回退目录。

## 上游行为与实施映射

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
|---|---|---|---|---|
| 1 | [store](https://github.com/spring-projects/spring-modulith/blob/cddf6c95407175be34ffd401b19ca72c85dd60f5/spring-modulith-events/spring-modulith-events-core/src/main/java/org/springframework/modulith/events/core/DefaultEventPublicationRegistry.java#L81-L94) | [usesCustomClockIfConfigured](https://github.com/spring-projects/spring-modulith/blob/cddf6c95407175be34ffd401b19ca72c85dd60f5/spring-modulith-events/spring-modulith-events-core/src/test/java/org/springframework/modulith/events/core/DefaultEventPublicationRegistryUnitTests.java#L50-L65) | 来源票据取同一业务时钟，在同步写集中和业务操作原子登记。 | PJ03 写入回滚不留票、快照或意图。 |
| 2 | [processPublications](https://github.com/spring-projects/spring-modulith/blob/cddf6c95407175be34ffd401b19ca72c85dd60f5/spring-modulith-events/spring-modulith-events-core/src/main/java/org/springframework/modulith/events/core/DefaultEventPublicationRegistry.java#L311-L338) | [removesFailingResubmissionFromInProgressPublications](https://github.com/spring-projects/spring-modulith/blob/cddf6c95407175be34ffd401b19ca72c85dd60f5/spring-modulith-events/spring-modulith-events-core/src/test/java/org/springframework/modulith/events/core/DefaultEventPublicationRegistryUnitTests.java#L68-L88) | 失败路径结束临时尝试，保留尚未核销的原始持久票。 | PJ05 回执缺失时不可核销。 |
| 3 | [processFailedPublications](https://github.com/spring-projects/spring-modulith/blob/cddf6c95407175be34ffd401b19ca72c85dd60f5/spring-modulith-events/spring-modulith-events-core/src/main/java/org/springframework/modulith/events/core/DefaultEventPublicationRegistry.java#L228-L248) | [processFailedPublicationsCapsReadLimitByMaxInFlightHeadroomNotBatchSize](https://github.com/spring-projects/spring-modulith/blob/cddf6c95407175be34ffd401b19ca72c85dd60f5/spring-modulith-events/spring-modulith-events-core/src/test/java/org/springframework/modulith/events/core/DefaultEventPublicationRegistryUnitTests.java#L108-L120) | 限制在途预算，Kx 还在来源预占额度。 | PJ09 达容量后禁止产生额外业务记录。 |
| 4 | [markStalePublicationsFailed](https://github.com/spring-projects/spring-modulith/blob/cddf6c95407175be34ffd401b19ca72c85dd60f5/spring-modulith-events/spring-modulith-events-core/src/main/java/org/springframework/modulith/events/core/DefaultEventPublicationRegistry.java#L254-L264) | [doesNotConsiderRecentlyResubmittedPublicationStaleBasedOnOriginalPublicationDate](https://github.com/spring-projects/spring-modulith/blob/cddf6c95407175be34ffd401b19ca72c85dd60f5/spring-modulith-events/spring-modulith-events-core/src/test/java/org/springframework/modulith/events/core/DefaultEventPublicationRegistryUnitTests.java#L136-L155) | 把告警时间与核销证据分别处理。 | PJ09 超时不能替代已投递凭证。 |
| 5 | [markFailed](https://github.com/spring-projects/spring-modulith/blob/cddf6c95407175be34ffd401b19ca72c85dd60f5/spring-modulith-events/spring-modulith-events-core/src/main/java/org/springframework/modulith/events/core/DefaultEventPublicationRegistry.java#L359-L385) | [doesNotMarkPublicationsFailedForStatusWithZeroStaleness](https://github.com/spring-projects/spring-modulith/blob/cddf6c95407175be34ffd401b19ca72c85dd60f5/spring-modulith-events/spring-modulith-events-core/src/test/java/org/springframework/modulith/events/core/DefaultEventPublicationRegistryUnitTests.java#L158-L174) | 保持重发状态语义，已发未知必须先核对。 | PJ08 仅凭时间不得发新命令或直接确认。 |
