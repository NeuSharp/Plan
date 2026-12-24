# Integration · 独立路由与持久聚合

输入为锁定 Design 的 `docs/framework/integration.md` 与 Messaging 端口。主包写入 `src/Kx.Integration/` 和 `tests/Kx.Integration.Tests/`，持久桥写入 `src/Kx.Integration.Reliable/` 和 `tests/Kx.Integration.Reliable.Tests/`。持久组附加 `src/Kx.Integration.Groups/` 与 `tests/Kx.Integration.Groups.Tests/`。先单独验证静态纯图与内存组，再在持久桥运行相同输入和重启实验。

## M1 合同与负例

- IN25 先写三份只安装目标包的消费者，M2 实现主包 DirectRoute 无组重载。Integration.Reliable 的 IReliableGroups 接口与 Integration.Groups 的 DurableGroups 分别在本项目依赖就绪后接入，M3 两桥汇合。直发无 Join 的分组分配为 0。可靠无 Join 以同一原帧两次运行，只有一份意图，无 Schedule、Job、扫描或组读取，发布闭包排除 Execution、Scheduler、Batch、Integration.Groups。持久 Join 缺桥不得生成半张表。禁止用 InternalsVisibleTo 跨包调用 Validate。

- `Contracts.cs`、`GraphValidator.cs` 对照生成器 `src/Kx.Generators/Features/Integration/` 和对应测试目录建立 IN01。构造 A→B→A、断边、双根、同名、无 Join 的 Split、不同类型的 map/codec 和 17 个终端。前五项 KXINTEGRATION001，类型 KXINTEGRATION002，展开 KXINTEGRATION003。每种手写图也在发出首条消息前拒绝。
- 在独立消费者用两个实际版本的同名图运行同一输入，各自只命中本版处理器。比较图按文件顺序重排前后的生成代码、ID 和分发顺序。禁止注册只靠反射发现的类型。

- IN19 在 `FlowGenerationTests.cs` 编译 Supply 并构造等价 RouteGraph，逐节点比较输入、输出、拓扑序号、Next 顺序、静态目标和路径号。调整空白与文件次序后输出一致。过滤插入 Split 与 Join 之间、动态目标、无契约类型和 17 路展开分别报 001、001、002、003。令 Build 直接调用抛错，正常生成与运行不能触发该入口。

## M2 主实现

1. `ManualRoutePlan.cs`、`DirectRoute.cs` 和 `Connector.cs` 实现 IN02。Filter 拒绝、Split 返回 0、Choose=-1、未注册目标分别得到 0、0、发向最后一条边、零发送带错误。把正文伪造成 URL 和 TenantId，不得替换已注册目标或已验证上下文。
2. IN03 给 A/B/C 三个终端注入 Accepted、SubmittedUnknown、Accepted。只观察 A、B，返回 Partial 两项，重入不得自动重发 A。先让 C 纯映射失败，确认三个终端都没发。故意篡改 A 的输入缓冲，B 仍读到原值。
3. `GroupReducer.cs` 与 `MemoryGroupStore.cs` 实现 IN04，三片内容 3、5、7，先按 1、3、3 到达，第 3 片同文重复不升版。组仍 Open 时改第 3 片为 8，隔离 integration.part_conflict 且版本不动。补第 2 片按索引有序 Join 一次，乘积 105。释放后再送 8，墓碑已丢正文，只返 Partial/integration.incomplete，不得报冲突或再次发送。IN05 200ms 等待三片，A、B 两片后时钟达 200ms，Reject 输出 0；EmitPartial 得有序 A、B 和缺号 3，Kind 为 integration.partial。200ms 到达的 C 不能重新开启。另一键完整 C、D、E 只产生 CDE。

- IN20 在 `TypedFlowTests.cs` 传入 0、7、255，分别过滤、发送给 shelf 的 7、发送给 bulk 的 100。对照手工图的完整派生 ID、父 ID、时间和正文。替换 IConnector 后仍执行相同预演，缺任一非命中目标也拒绝就绪。直发 Multicast 第二项未知，首项只发一次。
- IN21 以三个分片在 Join 前执行一次纯 Map，验证顺序、超时与缺号。显式 EmitPartial 生成独立输出类型，缺其登记则启动失败。两个可靠图共享一个扫描定义，无 Join 时该定义数为 0。

## M3 集成故障

- IN25 加回 Groups，在无用户 DurableSchedules 的应用同时安装本地 watch 与两个持久 Join。核对用户项只在本地表，唯一持久定义和 07 均为 integration.groups，两个版本的分片独立。首次生效 1、重装 60001，原锚点 60000、版本、高水位、在途和禁用位均保持。仅改成同 Plan 不同库的 DurableGroups，构造报 integration.incompatible，两库零读写；换成等值不同 Plan 或 outputs 同样拒绝。移除第二个图并保留其在途旧组，切换新图为无 Join，必须继续续办旧组，全部关闭后禁用扫描并移除桥。M4 把三套安装依赖与三张表行数列为 F20 证据。SQLite 3.55.0 本地最小事务交错已核对判钟 199 正常释放一项、200 默认过期且无输出、旧 fence 不可落墓碑，实际 Kx 仍按 IN17、IN18 验收。

- Reliable 的 `ReliableRoute.cs` 与 Groups 的 `DurableGroups.cs`、`GroupCell.cs`、`ExpireGroupsStep.cs` 实现 IN06/F20。输入 2、2、1，重启后迟到 1。另让最后一片、扫描器和第二消费者同时争抢同一版本，在过期前和临界时刻分别核验。关闭后一个墓碑，最多一个意图；未到期完整组对应一个按 1、2 拼接的结果。第二租户和下一版图完全独立。
- IN06 另用手写 Choose → Send 或 Split → Join → Send。命中首支时在提交后丢确认，重投须直接恢复 Staged，意图 1，等待登记和组写入均 0。另一支分别试空 Split、两片中断，前者 Filtered、无组，后者 Waiting 重投后仅一个聚合意图。故意按整图先记 Waiting 应能检出首支漏发。
- IN07 在最后一片 CAS 前、闭组写后提交前、提交后发出前、发送后写回前逐点中断。M3 用原子端口替身演练。F20 在 Reliability.M3 完成后于真实 SQLite、workerd 绑定与受控云目标分别核对持久状态和接收方效果。前两处无半个墓碑，后两处可恢复发送，Inbox 保护的最终效果一次。未声明幂等能力的目标发出后失联转 NeedsReview，不因过期扫描重复发送。
- IN08 同时挂起 33 个组，首次扫 32 组，下一轮清最后一组。第 4 次 CAS 冲突后返回可重试错误，不越界忙等。容量 2 的内存模式关闭两个组后第 3 个被明确拒绝。

### 持久字节与恢复

- IN09 手录 Design 的 Part、单片 Open 组和 Released 墓碑，在组读取器、省略业务 DTO 的 Raw 读取器、持久端口替身三条路径逐字节比对。篡改尾字节、storedCount、掩码高位、槽号、Cell.Due、Revision、错误租户和超长 d，处理器/发送计数均 0。Count=16 全到齐的掩码应为 ffff，不能用 ushort 截断左移后再减。
- IN10 同一组的旧图 v1 设 Reject，新图 v2 设 EmitPartial，等待期间滚动升级。验证过期扫描分别产生 0 与 1 条输出，旧图先下线的负控必须保留原组。闭组在提交后退出，重启只由 Outbox 重放原帧，Reducer 不被二次调用。直接模式相同故障只报告 Partial。
- IN11 16 个 32768 字节的帧另含原始输入，即使单帧合法也会超过总预算。第一笔写入前拒绝；把输出减为 15 个并保持原输入与回复合计小于 32768 字节后，验证一批原子提交和 15 条按稳定 ID 复查的意图。

### 扇出及中断重入

- IN12 `RouteIdentityTests.cs` 令 r/v1 根 m 为 Multicast，Next=[z,a]，a 和 z 均 Send，输入 A。拓扑号 m/a/z=01/02/03，实际顺序 z/a，终端 ID 依次为 `1_r1_11_A2_032_012_00` 和 `1_r1_11_A2_022_022_00`。错误 ID 的 Accepted 视作第一项未知且停止，零调用 a。让两个目标都丢弃时返回 Filtered，空回执。
- IN13 `ReliableRouteTests.cs` 让 Split(A) 首片提交后强停，先送同 A 异正文且映射结果相同的输入，应 Quarantined、旧组不变。再送原帧，续到闭组后 Staged，重复仍 Staged、同一意图。用 revision=1 调已变为 2 的过期组，检查 Waiting 且无变更，按 2 重扫只有一次输出。直发模式在保存闭组后强停，重投必须 Partial、零次自动补发。

### F20 · 组装和扫描交错

- IN14 `GraphValidatorTests.cs` 两个返回 IRouteOperation 的 Map 以 int 输出接 string 输入。生成时报 KXINTEGRATION002，手写表构造报 integration.type。Multicast 的 a、b 只登记 a，另测缺 integration.partial，两个构造器均报 messaging.unbound，Apply 与发送均 0。补齐后 a、b 各一帧。另用仅有带参构造的 `ByteCodec(7)`，Decode 仅接受单字节 07。两个路径的 Join 分别返回 07、08，前者输出一帧原值 07，后者 integration.type、无墓碑无入列。将输出注册换成另一个同类型实例，装配失败且不调用 Decode。
- IN15 `RouteIdentityTests.cs` r/v1、A、m(Map)→q(Choose)→[a,b] 两个 Send，Select 见分支 01 取 1，否则取 0。仅调用一次，所见 ID 为 `1_r1_11_A2_012_012_00`，仅 b 收到 `1_r1_11_A2_042_022_00`，父 ID 为前者。重排文件和冷启动仍相同。
- IN16 复用 IN12，直发 z 未知时 Partial 一项，a 未调用。可靠版 Staged、空回执、两意图。相同 due 下单 Relay 先取 a，未知且无去重转 NeedsReview，z 仍 Done。重启重投原输入无新增意图。
- IN17 `ExpireGroupsStepTests.cs` 预置同租户 v1 的 32 组 Due=200、v2 一组 Due=201，through=201，卸下 v1。首次 32 组原值、版本、Due 不变，游标保存第 32 组。重启仅检查 v2，写 Expired 和一个部分意图。恢复 v1 后新轮覆盖前 32 组。另将首项改为损坏 Cell，游标仍越过，截断类别 05 则停止并告警。
- IN18 / E04 设 A、B 两组 until=200，最后一片 199 读取，分库在 199 和 200 判钟，A 分别只 Released 一条有序意图、Expired 零意图。B 保持组版本不动，扫描 4 读取后分别只换 Slot、撤租 Job、无人接管恰到租约截止，旧扫描的组、意图、操作、游标增量均 0。由扫描 5 仅过期一次。重复原操作查重和仅组版本冲突按 IN13 验证。M3 使用端口替身，F20 与 IN07 同宿主复验 IN09、IN17、IN18。

- IN22 在 worker 启动可靠版，重复投同一 ID 与原帧只存一组意图。把 255 改成 254，两者都规范到 100，仍必须检测原帧冲突并隔离。另建 Multicast 双目标图，让两项意图的共同提交回执丢失，先按原 Operation 核对，禁止退回直连或重算已关闭组。移除可靠叶包后 Source 入口拒绝启用。

### IN24 · 同版图的部署约束

M1 在 `RouteMapTests.cs` 手列 supply/1 的五行 n01 Filter、n02 Map、n03 Choose、n04 Send(bulk)、n05 Send(shelf)。边总数 4，Choose.Next 必须是 n04、n05。M2 在主包 RouteMap.cs 接收已验证节点，持久桥调用同一工厂。M3 比较手写、生成、DirectRoute 与 ReliableRoute 的逐字段快照。快照读取前后计数无变化。改动传入计划的原数组不得改变快照，测试同值不同数组不能误报差异。

M4 在 `tests/Kx.Integration.Tests/RouteDeploymentTests.cs` 对同版本互换 Choose 两条边，保持目标名集合不变。必须定位 n03.Next[0] 拒绝，连接器和原子写均 0。按集合排序比较的负控会放过此错误。用 v2 和新批准期望表重跑，旧组及旧输入仍按原选择走 v1。移除旧图时阻止相关恢复，不自动换到 v2。

## M4 发布验收

用独立安装的包对比手写分支与生成图，在 NativeAOT、当前 NetWasm（N） 分轨运行深度 1/8/32、扇出 1/8/16 和到达次序乱序的组合。记录每个输入分配、静态分发表体积、每次持久写数、p99 与积压恢复时间。最小过滤器不得引入可靠桥、SQL、脚本引擎或云 SDK。记录旧版仍有未完成组时升级与回退的事件、组版本和终端计数。

- IN23 运行 `dotnet kx test-slice worker`。用 SliceCase 隔离内存图和持久图，分别走 App.SupplyRoute(scope) 和实际订阅入口。核对生成路由与手写对照、分支回执及过滤计数、原始目标清单与重启后墓碑。另以同租户 incoming 的原帧 A 运行 supply/v1，在选图提交后、首片提交后（另用带 Join 的图）、入列后 Ack 前分别强停，切换同三元组到 v2 后以新 receiptId 重投。三路只能续原图，v1 各一个最终意图，v2 无输出，异正文同 ID 隔离。断开旧图仅 Retry(5)，补回后续办。另让两版本并发登记同一帧，验证仅一个类别 06 回执，新的 B 才走 v2。删除首次选图登记的负控必须暴露第二个输出。直发包的裁剪产物不得包含持久或调度依赖。
- IN23 在 E04 联验长输入，E13 从相同声明的 worker 再重放。32 位 eventId 经 AfterCommitTo("incoming") 得 50 位键，另从 32 位根号经 Supply/v1 得 58 位键。两者分别作下游可靠输入，以 7 为正文串两图。各做 48、49、128 边界，来源 64 位；映射事务提交前中断两项均无，提交后断线重启沿用原 06、07。切 v2、丢 Ack 后重投，旧图最终只入 shelf 一次、无隔离。原号首 48 位相同末位不同应独立，完整同号异文须冲突。复验竞争登记和长号分组续扫。负控只截前缀会误合并，按每次新号重建会双发。

## 文档校验

在 Plan 仓运行 `python3 eng/ci/schedule.py --module integration` 查阅模块依赖与派发状态。产品测试按阶段保留用例 ID、宿主、上游快照、输入、期望、实际、计数与失败原始证据。文档检查不能替代宿主验收。

## 上游行为与实施映射

唯一主参照为 Spring Integration 7.2.1，锁定 main 提交 `bcb54c568cbf2732789e774f757843d8acf4c611` 的 [AbstractCorrelatingMessageHandler.java · processMessageForGroup](https://github.com/spring-projects/spring-integration/blob/bcb54c568cbf2732789e774f757843d8acf4c611/spring-integration-core/src/main/java/org/springframework/integration/aggregator/AbstractCorrelatingMessageHandler.java#L574) 和 [AggregatorTests.java · shouldRejectDuplicatedSequenceNumbers](https://github.com/spring-projects/spring-integration/blob/bcb54c568cbf2732789e774f757843d8acf4c611/spring-integration-core/src/test/java/org/springframework/integration/aggregator/AggregatorTests.java#L520)。采用显式关联、序号释放和默认不发半组的语义。路径由生成表限定，组提交由版本 CAS 保护，跨实例恢复与云端交付另外做故障实验。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [RecipientListRouter.java · setChannels](https://github.com/spring-projects/spring-integration/blob/bcb54c568cbf2732789e774f757843d8acf4c611/spring-integration-core/src/main/java/org/springframework/integration/router/RecipientListRouter.java#L80) | [RecipientListRouterTests.java · emptyChannelListRejected](https://github.com/spring-projects/spring-integration/blob/bcb54c568cbf2732789e774f757843d8acf4c611/spring-integration-core/src/test/java/org/springframework/integration/router/RecipientListRouterTests.java#L337) | `GraphValidator.cs` 与生成的 RoutePlan 从通道有效性扩到全图无环、出度、类型与扇出上限。 | IN14 逐边验证类型与绑定。IN01 空路由、非法环、17 个终端在首个发送前拒绝。 |
| 2 | [MessageFilter.java · doHandleRequestMessage](https://github.com/spring-projects/spring-integration/blob/bcb54c568cbf2732789e774f757843d8acf4c611/spring-integration-core/src/main/java/org/springframework/integration/filter/MessageFilter.java#L158) | [MessageFilterTests.java · filterRejectsMessageSilently](https://github.com/spring-projects/spring-integration/blob/bcb54c568cbf2732789e774f757843d8acf4c611/spring-integration-core/src/test/java/org/springframework/integration/filter/MessageFilterTests.java#L38) | `ManualRoutePlan.cs` 将拒绝统一映射为 Filtered，Map 只产出一个显式类型。 | IN02 拒绝时 0 条输出，IN03 下游转换失败时所有分支都未发送。 |
| 3 | [RecipientListRouter.java · determineTargetChannels](https://github.com/spring-projects/spring-integration/blob/bcb54c568cbf2732789e774f757843d8acf4c611/spring-integration-core/src/main/java/org/springframework/integration/router/RecipientListRouter.java#L248) | [RecipientListRouterTests.java · sendFailureOnMiddleRecipientTriggersExceptionByDefault](https://github.com/spring-projects/spring-integration/blob/bcb54c568cbf2732789e774f757843d8acf4c611/spring-integration-core/src/test/java/org/springframework/integration/router/RecipientListRouterTests.java#L125) | `DirectRoute.RunAsync` 在发送前固定 Choose 默认边和分支序号，在失败处停止并保留已确认回执。 | IN15 固定前缀，IN16 独立派发。IN02 默认边为最后一条，IN03 仅有 A、B 两项回执，C 未调用。 |
| 4 | [AbstractMessageSplitter.java · prepareMessageBuilderFunction](https://github.com/spring-projects/spring-integration/blob/bcb54c568cbf2732789e774f757843d8acf4c611/spring-integration-core/src/main/java/org/springframework/integration/splitter/AbstractMessageSplitter.java#L216) | [DefaultSplitterTests.java · correlationIdCopiedFromMessageId](https://github.com/spring-projects/spring-integration/blob/bcb54c568cbf2732789e774f757843d8acf4c611/spring-integration-core/src/test/java/org/springframework/integration/splitter/DefaultSplitterTests.java#L80) | `DirectRoute.cs` 把源 ID 固定为 GroupId，以有界快照替换无界流式拆分，按序附加 Index/Count。 | IN02 空集合 0 条，IN09 固定第 2 片逐字节等于 38 字节样本。 |
| 5 | [SequenceSizeReleaseStrategy.java · canRelease](https://github.com/spring-projects/spring-integration/blob/bcb54c568cbf2732789e774f757843d8acf4c611/spring-integration-core/src/main/java/org/springframework/integration/aggregator/SequenceSizeReleaseStrategy.java#L69) | [AggregatorTests.java · shouldRejectDuplicatedSequenceNumbers](https://github.com/spring-projects/spring-integration/blob/bcb54c568cbf2732789e774f757843d8acf4c611/spring-integration-core/src/test/java/org/springframework/integration/aggregator/AggregatorTests.java#L520) | `GroupReducer.cs` 以索引槽和掩码判齐，重复异文隔离，按 Index 排序后一次 Join。 | IN04 顺序 1、3、3、2 只输出一次 105。 |
| 6 | [AbstractCorrelatingMessageHandler.java · forceComplete](https://github.com/spring-projects/spring-integration/blob/bcb54c568cbf2732789e774f757843d8acf4c611/spring-integration-core/src/main/java/org/springframework/integration/aggregator/AbstractCorrelatingMessageHandler.java#L777) | [AggregatorTests.java · testShouldNotSendPartialResultOnTimeoutByDefault](https://github.com/spring-projects/spring-integration/blob/bcb54c568cbf2732789e774f757843d8acf4c611/spring-integration-core/src/test/java/org/springframework/integration/aggregator/AggregatorTests.java#L281) | `ExpireGroupsStep.cs` 使用持久截止和可控时钟，EmitPartial 明示缺号，旧组仍按旧版策略处理。 | IN17、IN18 分页查旧组并核对扫描租约。IN05 正好 200ms 到达不再补入，IN10 两版分别 0、1 条输出。 |
| 7 | [AbstractCorrelatingMessageHandler.java · completeGroup](https://github.com/spring-projects/spring-integration/blob/bcb54c568cbf2732789e774f757843d8acf4c611/spring-integration-core/src/main/java/org/springframework/integration/aggregator/AbstractCorrelatingMessageHandler.java#L923) | [ConcurrentAggregatorTests.java · testCompleteGroupWithinTimeoutWithSameId](https://github.com/spring-projects/spring-integration/blob/bcb54c568cbf2732789e774f757843d8acf4c611/spring-integration-core/src/test/java/org/springframework/integration/aggregator/ConcurrentAggregatorTests.java#L74) | `GroupCell.cs` 与 `ReliableRoute.AcceptAsync` 同事务提交墓碑和意图，锁外发送，恢复只读原帧。 | IN06、F20 重启后迟到片不重开，IN07 受保护目标只产生一次最终效果。 |
| 8 | [AbstractCorrelatingMessageHandler.java · store](https://github.com/spring-projects/spring-integration/blob/bcb54c568cbf2732789e774f757843d8acf4c611/spring-integration-core/src/main/java/org/springframework/integration/aggregator/AbstractCorrelatingMessageHandler.java#L885) | [AggregatorTests.java · testTrackedCorrelationIdsCapacityPassesLimit](https://github.com/spring-projects/spring-integration/blob/bcb54c568cbf2732789e774f757843d8acf4c611/spring-integration-core/src/test/java/org/springframework/integration/aggregator/AggregatorTests.java#L476) | `MemoryGroupStore.cs` 将墓碑计入容量。`ReliableRoute.cs` 预验完整字节预算，超限不拆批。 | IN08 首轮 32 组，下一轮 1 组；IN11 16 个最大帧另含输入时零写入。 |
| 9 | [IntegrationFlowDefinition.java · filter](https://github.com/spring-projects/spring-integration/blob/bcb54c568cbf2732789e774f757843d8acf4c611/spring-integration-core/src/main/java/org/springframework/integration/dsl/IntegrationFlowDefinition.java#L76) | [IntegrationFlowTests.java · testLambdas](https://github.com/spring-projects/spring-integration/blob/bcb54c568cbf2732789e774f757843d8acf4c611/spring-integration-core/src/test/java/org/springframework/integration/dsl/flows/IntegrationFlowTests.java#L300) | Build 静态方法链编译为既有 RoutePlan，过滤失败短路。 | IN20 货架 0 不触达转换和终端。 |
| 10 | [IntegrationGraphServer.buildGraph](https://github.com/spring-projects/spring-integration/blob/bcb54c568cbf2732789e774f757843d8acf4c611/spring-integration-core/src/main/java/org/springframework/integration/graph/IntegrationGraphServer.java#L183-L210) | [IntegrationGraphServerTests.test](https://github.com/spring-projects/spring-integration/blob/bcb54c568cbf2732789e774f757843d8acf4c611/spring-integration-core/src/test/java/org/springframework/integration/graph/IntegrationGraphServerTests.java#L106-L127) | 采用 Spring Integration 的节点和连线视图，仅从已验证的静态计划导出。 | IN24 逐项核对图和目标，保序识别默认分支变化。 |

第 1 步冻结图后 2/3 与 4/5 两条路径并行，6 接 5，7 汇合纯图、聚合与过期处理，8 的容量测试在主路径与持久桥各跑一次。回退先阻止新图接收新组，旧 Open 继续按已有图版本处理；缺解码器时隔离，保留原始分片、墓碑和已提交意图，不切成直发。
