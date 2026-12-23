# Reliability · 从写入结果到故障恢复

锁定 Design 的 `docs/framework/reliability.md`。主包 `src/Kx.Reliability/`，叶包 `src/Kx.Reliability.Sqlite/`，镜像测试目录 `tests/Kx.Reliability.Tests/`、`tests/Kx.Reliability.Sqlite.Tests/`。前两阶段独立在 Core、Messaging 的公开契约上推进；本地与云适配等 SQ-TX 的对应执行器。以下实测仅覆盖存储原语。

## M1 合同与负例

- 编译消费者先用同租户的 SqliteJournal 组装 OutboxRelay 与 InboxHandler；M1 只编译叶包声明，M2 将 Journal 换成内存模型，M3 运行同一消费者与真实叶包。检查两程序集各一个 Kx.Generation=1。REL01 另注入 tenantId=A 的存储和 B 上下文，所有方法在首次读写前拒绝，错误为 reliability.invalid。
- `Contracts.cs`、`AtomicWriter.cs` 定义冻结写集。REL01 测试原请求、响应、Effect 提交后篡改，回读不变。两次 Put 同键、17 个意图、超限字节、空租户、版本递增越界和回调抛错均零提交。`src/Kx.Analyzers/Features/Reliability/` 及配套测试覆盖 async void、捕获 writer 到字段、嵌套 Commit 的 001..003 诊断。
- `OperationStoreTests.cs` 用独立内存模型先给 REL02，100 个并发同租户同键同请求仅 1 个 Committed，99 个 Duplicate，回调次数允许 1..100，业务行版本只增一次；换正文 Conflict，换授权租户或消费者名独立提交。并发取消后不得泄漏写者。

## M2 主实现

- `AtomicStore.cs` 用模型完成操作表、写集、守卫与强读核对。叶包 `SqliteJournal.cs`、`SchemaV1.cs`、`GuardedBatch.cs` 同时按 M1 接口准备，待 SQ-TX 后在 M3 实库复跑。REL03 调用 stage 后、提交时、提交后解码、外层 DO 输出门失败四点中断。核对业务行、操作表、意图、触发器计数和 guard 清空。未知结果不得自动发布或重做业务。
- `OutboxRelay.cs`、`InboxHandler.cs` 使用手动时钟。REL04 第 1..8 次 NotSubmitted 可重试按 1、2、4、8、16、32、64 秒延期后 Dead，永久失败直接 Dead。REL05 两个 Pump 对同一行抢占，恰好一个获得；30 秒到期后新租约落库，旧租约回调必须 0 行更新。REL06 非幂等接收端发送后断线转 NeedsReview，ResolveAsync 错误 fence 和 Unknown 证明均拒绝。以同名键在另一个租户预置 Done。ReadReviewFenceAsync 只向有权限的原租户核对者返回当前版本，未授权零查库，无关租户读 null。两名核对者持同一 fence，依次交换获胜顺序，首笔证明 Accepted 后确认丢失，第二笔 ResolveAsync 报 reliability.stale。重启 LookupAsync 回读首笔回复，ReadReviewFenceAsync 返回 null，kx_resolution 只有一行，外部派送计数不变。撤销写许可后即使持正确版本也禁止提交。
- REL07 收到 A 成功、B 故障、C 重复 A，期望 Ack、Retry、Ack 且仅一次 A 的业务提交。发送成功后本进程退出，接收方重投时验证 Inbox。未知结果先核对操作表，不依赖进程内去重。

## M3 集成故障与已做的存储差分

2026-12-23 在 Python 3.15.3 自带 SQLite 3.55.0（文件库双连接）、Node 24.23.0、Wrangler 4.176.0、Miniflare 5.20261216.0、workerd 1.20261216.1（compatibility_date=2026-12-01，本地 D1 batch 与 DO transactionSync）分别做了以下按序探针。无 Kx 运行时代码、真实网络或云账单验证。REL08 在实际适配器中保持同一组对照，每次重新读库。另以两个独立请求验证 DO 跨调用可见性。

```sql
CREATE TABLE guard(ok INTEGER NOT NULL CHECK(ok=1));
CREATE TABLE item(tenant TEXT,name TEXT,version INTEGER NOT NULL,body TEXT,PRIMARY KEY(tenant,name)) WITHOUT ROWID;
CREATE TABLE intent(tenant TEXT,id TEXT,body TEXT,PRIMARY KEY(tenant,id)) WITHOUT ROWID;
CREATE TABLE trace(name TEXT);
CREATE TRIGGER after_item AFTER UPDATE ON item BEGIN INSERT INTO trace VALUES(new.name); END;
INSERT INTO item VALUES('a','job',1,'ready'),('b','job',1,'ready');
```

每组执行 `UPDATE item SET version=version+1,body=:id WHERE tenant=:t AND name='job' AND version=:v`，紧接 `SELECT changes()`、`INSERT INTO guard VALUES(changes())`、`INSERT INTO intent VALUES(:t,:id,'send')`、`DELETE FROM guard`。失败退出整组，末行负控只移除 INSERT guard。

| t / v / id | 三端观察 | (a 版本,b 版本,意图数,trace 数,guard 数) |
| --- | --- | --- |
| a / 1 / a1 | 直接计数 1 | 2,1,1,1,0 |
| a / 1 / bad | CHECK 失败 | 2,1,1,1,0 |
| a / 2 / a1 | 主键冲突，先前的 UPDATE 和触发器一起撤销 | 2,1,1,1,0 |
| b / 1 / a1 | 同名跨租户提交 | 2,2,2,2,0 |
| a / 1 / phantom | 无守卫时直接计数 0，仍插入孤儿意图 | 2,2,3,2,0 |

REL09 在独立云命名空间运行上述对照与 F17，真实队列发送已接受、写回前强停，重启两次。必须记录同键可重投、单次消费者效果、最终 Done，未声明幂等的相同实验停在 NeedsReview。不得用本地 SQLite 错误文本推断生产未知状态。

### 数据迁移负例

REL10 往返 SQL NULL、空 BLOB、单字节 00、00ff、文本 '00ff' 以及 2^53−1 与越界整数，检查 typeof、长度与原始内容。对照 EffectReply 三个固定向量，拒绝未定义枚举、截断、尾字节与未登记错误。REL11 在数据库迁移半途、版本写入后丢确认两处中断，先强读 schema 与意图集合，再做重启。保留旧去重请求、Done 回复、NeedsReview 和 fence，新实例不得将未决行当成可重发。

### 回执证据链

- REL12 在 `OutboxRelayTests.cs` 把可复用目标设 t=100、去重 61000ms。第一次 Unknown，1100 再领，第二次明确永久 NotSubmitted，期望 NeedsReview 而非 Dead，人工提交只覆盖第二次的证明无效。改窗口为 31000ms 时下一租约正好抵达 31100，首轮即停止自动重发。取消、超长回复 32769、Accepted 附错误、Leased 到期各单独走一次，检查无证据不会直接变为成功或明确未发。
- REL13 在 `RelayLookupTests.cs` 验证三种未决码、Done 的 null 与空回复、死亡记录的最终码。把租约截止设 30100，30100 与 30101 的旧持有者回写皆零行。另让第一行取得租约后在发出前过期，PumpAsync 返回 1，物理发送 0 次。32 个旧版键预检拒绝后全部仅顺延 30000，下一轮立即领到第 33 行，前 32 行 attempt、fence 与首次有效期均不变。给长期 Inbox 目标传 long.MaxValue，持久截止为 253402300799999。模拟重启后撤销去重能力，历史 Unknown 不再派发。对照 Analyzer 协议元数据与 REL01。

## M4 发布验收

独立安装两个包，最小可靠包不引入 SQL。NativeAOT、NetWasm 和 .NET 12 WASI 分轨重放主包模型与对应已验证宿主。以 1/8/16 个变更及 1%/50% 重复率对比直接手写事务，记录每次 batch 数、持有的缓冲字节、失败回收、每秒有效提交和 p99。每次 Commit 写入最多一批，零误投与零过期写入为硬门槛。

## 文档校验

在 Plan 仓另用 `python3 eng/ci/outbox.py` 复核五组本地 SQLite 精简对照及大整数负控，原始三端差分仍按 REL08 单独验收。在 Plan 仓运行 `python3 eng/ci/schedule.py --module reliability` 查阅模块依赖与派发状态。产品测试按阶段保留用例 ID、宿主、上游快照、输入、期望、实际、计数与失败原始证据。文档检查不能替代宿主验收。

### REL14–REL16 原子条件和证据来源

- REL14 在 `GuardedBatchTests.cs` 对 Job v8、Slot v6 与组 v1 预置截止 30100，暂停在写事务前。30099 且版本一致写入一次；30100/30101 即使无人接管也拒绝；仅换 Slot 为 v7 同样拒绝。观察原 Operation、业务、事件、意图、guard 均无新增。到期扫描反向检查 [30100,∞)。首次成功后 30101 重发原操作仍是 Duplicate。分页置 33 条同 due 的两位 ID，从 01 到 33，首取 32，第二页仅 33，游标不能重复 32。
- REL15 在 `InboxHandlerTests.cs` 对相同 ID、Kind、版本与时间，发送 `{"a":1,"b":2}`，换 receipt 和 attempt 重投同一帧，再将字段次序颠倒。两个 DTO 解码相同，结果依次为提交、重复、冲突隔离，确认隔离才 Ack。仅改 CreatedUnixMs 同样隔离。业务写入共 1 次。
- REL16 在 `RelayLookupTests.cs` 注册 Queue/Frame/External，重复目标拒绝。普通队列首发和重启使用相同 created_ms，帧路由不重复封装，ID 错配变未知。固定 fence=4、attempt=2，人工给 NotSubmitted 而端口仅能证明第 2 次时拒绝；证明全覆盖但核对后 fence=5 报 stale；同版本全覆盖才单次写入 Dead 和 resolution。空回复与 null 不相等。

## 上游行为与实施映射

唯一主参照为 Spring Modulith 的事件发布登记机制。读取稳定版 2.2.0 与 main 提交 `9115f1d89ff292f97c2d5db7f771d3611af9834b` 的 [DefaultEventPublicationRegistry.java · store](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-core/src/main/java/org/springframework/modulith/events/core/DefaultEventPublicationRegistry.java#L102) 和 [DefaultEventPublicationRegistryUnitTests.java · releasesInProgressPublicationsIfPublishingTransactionDoesNotCommit](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-core/src/test/java/org/springframework/modulith/events/core/DefaultEventPublicationRegistryUnitTests.java#L266)。采用 main 新增的提交失败清理语义，Kx 将注册记录和写集放入同库原子边界，避免依赖 JVM 事务同步器。下表去重键、租约、字节格式与宿主中断均为 Kx 增补测试。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [DefaultEventPublicationRegistry.java · store](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-core/src/main/java/org/springframework/modulith/events/core/DefaultEventPublicationRegistry.java#L102) | [DefaultEventPublicationRegistryUnitTests.java · obtainsCorrectInProgressPublicationForIdenticalEvents](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-core/src/test/java/org/springframework/modulith/events/core/DefaultEventPublicationRegistryUnitTests.java#L97) | `AtomicWriter.cs` 将事件和目标的对应关系扩为租户、消费者、稳定键及原始字节，拒绝越权和重复 Put。 | REL01 非法写集零提交，REL02 同键 100 个竞争者只提交一次。 |
| 2 | [JdbcEventPublicationRepositoryV2.java · create](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-jdbc/src/main/java/org/springframework/modulith/events/jdbc/JdbcEventPublicationRepositoryV2.java#L288) | [JdbcEventPublicationRepositoryV2IntegrationTests.java · shouldPersistAndUpdateEventPublication](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-jdbc/src/test/java/org/springframework/modulith/events/jdbc/JdbcEventPublicationRepositoryV2IntegrationTests.java#L111) | `SchemaV1.cs` 与 `GuardedBatch.cs` 将 JDBC 发布写入改为同组业务变更和意图，直接行数用约束强制验证。 | REL08 过期版本失败且意图数仍为 1，负控出现 phantom。 |
| 3 | [DefaultEventPublicationRegistry.java · afterCompletion](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-core/src/main/java/org/springframework/modulith/events/core/DefaultEventPublicationRegistry.java#L115) | [DefaultEventPublicationRegistryUnitTests.java · releasesInProgressPublicationsIfPublishingTransactionDoesNotCommit](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-core/src/test/java/org/springframework/modulith/events/core/DefaultEventPublicationRegistryUnitTests.java#L266) | `AtomicStore.CommitAsync` 分离回滚、父事务未定与结果未知，先查操作行再确认。 | REL03 四个中断点均无半份记录，未知状态零重跑。 |
| 4 | [JdbcEventPublicationRepositoryV2.java · markResubmitted](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-jdbc/src/main/java/org/springframework/modulith/events/jdbc/JdbcEventPublicationRepositoryV2.java#L412) | [JdbcEventPublicationRepositoryV2IntegrationTests.java · claimsResubmissionOnce](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-jdbc/src/test/java/org/springframework/modulith/events/jdbc/JdbcEventPublicationRepositoryV2IntegrationTests.java#L532) | `OutboxRelay.cs` 的 PumpAsync 用状态与 fence 竞争租约，替代简单的重新提交标记。 | REL05 两次抢占仅一次成功，过期写回 0 行。 |
| 5 | [DefaultEventPublicationRegistry.java · markFailedOrAbandoned](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-core/src/main/java/org/springframework/modulith/events/core/DefaultEventPublicationRegistry.java#L459) | [DefaultEventPublicationRegistryUnitTests.java · marksPublicationAsAbandonedWhenAbandonPolicyApplies](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-core/src/test/java/org/springframework/modulith/events/core/DefaultEventPublicationRegistryUnitTests.java#L142) | `OutboxRelay.cs` 按明确未提交和未知效果分流，后者禁止无幂等重投，ResolveAsync 要求当前栅栏。 | REL04 第 8 次明确失败进入 Dead，REL06 未确认进入 NeedsReview。 |
| 6 | [JdbcEventPublicationRepositoryV2.java · markCompleted](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-jdbc/src/main/java/org/springframework/modulith/events/jdbc/JdbcEventPublicationRepositoryV2.java#L320) | [JdbcEventPublicationRepositoryV2IntegrationTests.java · doesNotResubmitCompletedPublication](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-jdbc/src/test/java/org/springframework/modulith/events/jdbc/JdbcEventPublicationRepositoryV2IntegrationTests.java#L665) | `InboxHandler.cs` 独立提交消费效果与去重结果，成功后才 Ack。 | REL07 顺序为 Ack、Retry、Ack，REL09 与 F17 重启两次仍只消费一次。 |
| 7 | [JdbcEventPublicationRepositoryV2.java · findIncompletePublications](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-jdbc/src/main/java/org/springframework/modulith/events/jdbc/JdbcEventPublicationRepositoryV2.java#L474) | [JdbcEventPublicationRepositoryV2IntegrationTests.java · shouldSilentlyIgnoreNotSerializableEvents](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-jdbc/src/test/java/org/springframework/modulith/events/jdbc/JdbcEventPublicationRepositoryV2IntegrationTests.java#L233) | `SchemaV1.cs` 保留原始 BLOB，明确拒绝损坏状态，不沿用跳过无法反序列化对象的行为。 | REL10 空 BLOB 与 NULL 可区分，REL11 升级中断后未决行零自动重发。 |

并行顺序为 1 先行，2 和 4 可凭同一记录模型并行，3 接 2，5 接 4，6 和 7 在两条路径汇合后独立验证。回退时停止新租约与迁移，强读操作表、意图表和 schema 版本；仅切回能完整读取现有行的构建。无法证明外部结果时保留待核对状态。
