# Sharding · 分库、分表和搬迁的独立领取

F33 由 Sharding 负责。生产交付目录 `src/Kx.Data.Sharding/`，单测目录 `tests/Kx.Data.Sharding.Tests/`，消费者 `tests/consumers/Kx.Data.Sharding.cs`。运行包直接引用 Core、Data、Data.Routing。所有静态绑定与实际存储运维都由受信应用装配。无需等待仓库、迁移工具、投递或查询投影实现即可先验定位算法。

## M1 一条订单只到一个表组

SH01 `OrderOwnerTests.cs` 先固定调用签名及手排期望。M1 净空消费者只编译到 Locate，绑定与读写由 M2 行为测试负责。应用的 data 切片显式加入本包。授权 A/u1、B/u2，orders、7 代，指纹为 64 个小写 a。A 的 125 桶落 a-east 的 1 号表组，其余落 a-west 的 0 号表组。B 的全部桶落 b-west 的 0 号表组。a-east、a-west、b-west 都是受信逻辑槽。表组 0 为 `orders_00 / lines_00`，1 为 `orders_01 / lines_01`。

```csharp
var map = new ShardMap(routes, placements, new byte[] { 0, 1 }, clock);
var target = map.Locate("orders", "o1", verified);
var request = new DataSources(new[] { target.Route }, clock).Bind(endpoints, committer);
```

应用只对 target.TableSlot 使用预编译的分支，分别调用固定的 `OpenGroup00`、`OpenGroup01`。两个工厂都接收当前 IDataSession，返回同一订单业务接口。其他值在访问前报 data.unbound。A/o1 的订单和两条明细只出现于 a-east 的 1 号表组。B/o1 的订单只出现于 b-west。消费者断言每次操作只开一个端口，移除分片配置的应用仍能使用原单库。把 A/125 从 a-east 迁往新槽 a-north，旧代再提交同键必须拒绝，B 仍走 b-west。SH07 和 SH08 沿用该断言。M1 在 `Contracts.cs` 锁定 BucketPlacement、ShardTarget、ShardRead、ShardMinute、ShardPressure 与 ShardMap 全部签名和异常。

## M2 同时实现映射、读计划和容量判定

- SH02 `BucketHash.cs` 按 Design 逐个 ASCII 字节异或、无符号回绕，再取低八位。手写向量为 `o1=125, o2=196, o3=87, A=204, a=44, a.b=12, ~=97`。对空、65 字节、空格、斜杠和中文抛 data.identity。对 1、64 字节和带点键正验，不接受截断、规范化或进程相关 GetHashCode。
- SH03 `ShardMap.cs` 用每组固定长度数组和独立已填标记，禁止以零判断未填。逐项验证全部 256 桶，缺 0、重复 255、256 项重复覆盖、未登记槽、未知表号、代际错误、跨租户误绑、变更调用方数组均有独立用例。错误配置不替换旧快照。发布 8 后以同一有效上下文对旧图 Locate，仍得 7 代描述。目标复核及旧会话 Check 必须 data.stale，下一条 SQL 零派发。解析后重验真实目标。错 DO、旧请求、未 Ready、缺主体各自零次 SQL。
- SH04 `BoundGroupTests.cs` 在现有单测工程显式引用 Sqlite，M 另加 Sqlite.Local 与驱动，用临时文件库和按 IDataCommitter 签名手写的测试提交器，在同一次 Local 事务持久保存请求与响应并执行冻结变更，重开查重。A/N 用同签名记录型提交器及测试端口重放。省略提交器时报 data.unsupported，stage 0 次。分别验证同库两表组、两库同表名、跨库两组和仅单组。点查、创建、带版本更新、删除包含相同的租户与聚合键，验证明细不按自身主键选槽。修改聚合键、跨组原子写、把裸表名传入、删除父表租户谓词都必须失败或被反例检出。用 `c1.2.o1.01` 在原资源重放为 Duplicate，将请求内 Id 改 o2 且保留操作键，路由前拒绝。含点 `c1.3.a.b.01` 按长度切分。验缺少首位长度、前导零、超长或空票号。业务入口先解析票据再查表。
- SH05 `ShardReads.cs` 以 A 的 o2、o1、o2、o3 生成两个组。o3 无行，消费者还原为四项，第一和第三项相同，最后为 null。64 项、8 组通过，65 项或第 9 组在第一次派发前失败，重复输入也计入原始长度。拒绝空集、范围、未知授权、结果重复和异组。第 2 组取消或过期，无残页。物理读每组一次，只读、独立请求共用一个 DataBudget(2)，再发一次读必须 data.budget，累计派发仍为 2。
- SH06 `Pressure.cs` 验证三个完整分钟分别 80/100、80/100、80/100 为 Hot，缺一个窗口、一个分母 99、一个分子 79 都不触发。容量 79/100、80/100、超过上限及接近 long.MaxValue，分别断言 Normal、Capacity、Capacity 和精确阈值。两个条件同时成立为 Both。任何触发均不自动修改映射。

## M3 按完整恢复记录移动一个桶

SH07 `MigrationTests.cs` 用独立控制库和两个临时业务库，按 Design 的六阶段日志操作。为 A、B 拷入相同的 65536 个键 o0 到 o65535，每键一行权威记录、一份原命令与响应。A/125 换到已登记新资源，A 其他桶保留原逻辑槽并更新代际，B 原部署不变。每批确认末键和摘要后再恢复。另设 125、126 同源，只搬 125，来源带 projection_gate，在 Drain 清票后分别为两个新代资源准备隔离 gate，核对两行 pending=0、切换前 inactive，7→8 后只 125 换槽，B 不变。另一轮再加两桶共用的无 Id 技术行，停止拆分并审批整对象搬迁。资源流 bucket=256 的该批提交后断电，重开只续已证前缀，目标技术行恰一条。删掉该行必须禁止激活。加入未确认外部效果、未决写或未核票时必须停在 Drain。移除阻塞后才继续。点查 A/o1、按原键重放和新键写入各一次，B 无附带变化。

SH08 `CutoverTests.cs` 在每个阶段完成记录前后各中断一次。额外覆盖写影子行未记检查点、已提交丢回复、缺一个批号、旧 ownerEpoch、fence 4 延迟到 5、同数量替换一条墓碑、激活 CAS 两个部署者竞争。按 Design 的 move_gate、move_batch、move_head 在每个目标单独校验。分别移除第二批凭据、篡改末键、交换同字节值的 TEXT 与 BLOB、丢失 NULL 标签、截断超出双精度范围的整数，均须在 Compare 阶段停住。旧任务在新 fence 安装前已提交的一批须被接管者纳入复核。安装后的旧尝试则整批回滚。只有目标强读确认的连续前缀可续，旧写者零影响。切换前废弃未核对副本，切换后以 9 代回迁并重验先前终局效果。清除源端 active 判断必须观察到旧写成功，仅删除目标 o1 完成记录并保留业务行，Compare 必须失败、目录未换代、Verify 零调用。允许越过 Compare 即硬失败。

**本地独立实验。** JDK 25、JUnit Platform 6.0.3，ShardingSphere 5.5.2 的原始 HashModShardingAlgorithmTest 与同提交 PropertiesBuilder，使用发布版 sharding-core、sharding-api 及其运行依赖，三项全部通过。追加同提交 InventoryTaskAckCallbackTest 与 data-pipeline-core 的确认进度测试一项也通过。该用例名为 assertOnFailure，实际验证成功调用 onAck 后写入末条记录的位置。其余迁移集成测试只做源码对照。上游精确键 a 在四个槽中选 t_order_1，范围查询给出全部槽。Kx 的 RT 和 SH 测试不得照搬 Java hashCode 或无条件广播。另用 Python 与 SQLite 3.55.0 对上述两租户键集合独立计算，覆盖 256 桶，单桶 204 至 296 键，A/125 有 294 键。仅更换 125 映射时 A 的 294 项改变，B 的 65536 项保持原位。对照用同一桶号分模 2 和 3，43512 项改变。单个内存库模拟逻辑槽与操作历史，旧代写入及原键重复插入均为零。去掉活动守卫和漏搬 o1 操作分别导致一次错误写入和一次重复插入。该实验中的重复插入仅为绕过 Compare 的历史对照，不作为 SH08 预期，不证明跨资源激活或实际 DO 迁移。

2026-12-24 用 SQLite 3.55.0 文件库在一个事务内登记流 256 的批号、末键和共用技术行，重开得到批 1、技术行 1。移除技术行和 o1 的操作记录，独立比对两处都检出缺失，订单行仍在。SDK 11.0.101、C# 14/15 的独立签名夹具验证四引用可编译 ShardMap 调用，手写提交器额外引入 Sqlite 才能编译，移除报 CS0246 和 CS0012。均未运行产品搬迁或云端。

## M4 独立安装及并行回归

SH09 对净空消费者禁用传递项目引用，直接安装 Sharding 与实际使用的 Core、Data、Routing。检查项目和资产无 Projection、Repositories、Cloudflare、迁移工具和消息包。四引用只验证 SH01–SH06 的公开定位、分组和容量接口。另由 SH04 行为工程换装实包复跑写入与 Duplicate，禁传递编译引用并去掉 Sqlite 后手写提交器含 DslContext 的声明必须编译失败。M、A、N 分别取证，向量与全表选择必须一致，保存首次建表、单键分配和 64 键分组成本。独立算法无数据库调用。对错误平台不得使用动态生成或反射回退。

SH10 在 `tests/framework/F33/BucketCutoverTests.cs` 串接 RT01、RT06 的目录激活及 DA09 的真实租约。验证新代选址和旧写者互斥、同键两租户隔离。M 使用独立文件库，C 用隔离的 DO 分配真实入口、读取旧对象和新对象，分别验证旧入口已隔离、新对象可接受新命令。E14 另与 DA14 核对投影水位和核销。在 E18 将已复制的整桶、投影和真实 verify 发布资格放进同一部署记录，复制后插入旧写、重放旧投影并在切换前中断。旧入口无成功写入，B 不变，未核验副本不可访问。重开确认新目录只开放一处写端。没有云资源时 C 保持 blocked。CI 验收数据与目录回滚演练分开取证。

## 上游行为与实施映射

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
|---|---|---|---|---|
| 1 | [HashModShardingAlgorithm](https://github.com/apache/shardingsphere/blob/ebb6d23b3626e526969562212535d2927ea7538f/features/sharding/core/src/main/java/org/apache/shardingsphere/sharding/algorithm/sharding/mod/HashModShardingAlgorithm.java#L45-L58) | [assertPreciseDoSharding](https://github.com/apache/shardingsphere/blob/ebb6d23b3626e526969562212535d2927ea7538f/features/sharding/core/src/test/java/org/apache/shardingsphere/sharding/algorithm/sharding/mod/HashModShardingAlgorithmTest.java#L53-L56) | 精确选槽，Kx 固定 ASCII 与虚拟桶，禁止按资源数直接取模。 | SH02 键大小写、非法字节和回绕向量。 |
| 2 | [ShardingStandardRouteEngine](https://github.com/apache/shardingsphere/blob/ebb6d23b3626e526969562212535d2927ea7538f/features/sharding/core/src/main/java/org/apache/shardingsphere/sharding/route/engine/type/standard/ShardingStandardRouteEngine.java#L248-L281) | [assertRouteByShardingConditions](https://github.com/apache/shardingsphere/blob/ebb6d23b3626e526969562212535d2927ea7538f/features/sharding/core/src/test/java/org/apache/shardingsphere/sharding/route/engine/type/standard/ShardingStandardRouteEngineTest.java#L81-L94) | 先选注册资源再绑定表组。 | SH01 订单和明细只写一个目的。 |
| 3 | [BindingTableRule](https://github.com/apache/shardingsphere/blob/ebb6d23b3626e526969562212535d2927ea7538f/features/sharding/core/src/main/java/org/apache/shardingsphere/sharding/rule/BindingTableRule.java#L63-L74) | [assertGetBindingActualTablesSuccess](https://github.com/apache/shardingsphere/blob/ebb6d23b3626e526969562212535d2927ea7538f/features/sharding/core/src/test/java/org/apache/shardingsphere/sharding/rule/BindingTableRuleTest.java#L54-L66) | 按主聚合键定位同组表，拒绝未登记表组。 | SH04 明细按自身键路由必须被检出。 |
| 4 | [ShardingUpdateRouteContextChecker](https://github.com/apache/shardingsphere/blob/ebb6d23b3626e526969562212535d2927ea7538f/features/sharding/core/src/main/java/org/apache/shardingsphere/sharding/route/engine/checker/dml/ShardingUpdateRouteContextChecker.java#L44-L57) | [assertCheckWhenUpdateShardingColumnWithDifferentRouteContext](https://github.com/apache/shardingsphere/blob/ebb6d23b3626e526969562212535d2927ea7538f/features/sharding/core/src/test/java/org/apache/shardingsphere/sharding/route/engine/checker/dml/ShardingUpdateRouteContextCheckerTest.java#L81-L93) | 更新不得改变聚合归属，Kx 也拒绝同槽内修改键。 | SH04 更新到另一组的操作零派发。 |
| 5 | [ShardingStandardRouteEngine](https://github.com/apache/shardingsphere/blob/ebb6d23b3626e526969562212535d2927ea7538f/features/sharding/core/src/main/java/org/apache/shardingsphere/sharding/route/engine/type/standard/ShardingStandardRouteEngine.java#L259-L277) | [assertRouteByNonConditions](https://github.com/apache/shardingsphere/blob/ebb6d23b3626e526969562212535d2927ea7538f/features/sharding/core/src/test/java/org/apache/shardingsphere/sharding/route/engine/type/standard/ShardingStandardRouteEngineTest.java#L56-L78) | 上游无谓词可枚举库表，Kx 先验证显式键与扇出上界。 | SH05 第九组、范围或空键集在首读前拒绝。 |
| 6 | [HashModShardingAlgorithm](https://github.com/apache/shardingsphere/blob/ebb6d23b3626e526969562212535d2927ea7538f/features/sharding/core/src/main/java/org/apache/shardingsphere/sharding/algorithm/sharding/mod/HashModShardingAlgorithm.java#L58-L65) | [assertRangeDoSharding](https://github.com/apache/shardingsphere/blob/ebb6d23b3626e526969562212535d2927ea7538f/features/sharding/core/src/test/java/org/apache/shardingsphere/sharding/algorithm/sharding/mod/HashModShardingAlgorithmTest.java#L59-L63) | 上游范围可返回全部资源，业务范围查询使用另装的索引。 | SH05 不把范围条件展开成全库读。 |
| 7 | [InventoryTaskAckCallback](https://github.com/apache/shardingsphere/blob/ebb6d23b3626e526969562212535d2927ea7538f/kernel/data-pipeline/core/src/main/java/org/apache/shardingsphere/data/pipeline/core/task/InventoryTaskAckCallback.java#L37-L39) | [assertOnFailure](https://github.com/apache/shardingsphere/blob/ebb6d23b3626e526969562212535d2927ea7538f/kernel/data-pipeline/core/src/test/java/org/apache/shardingsphere/data/pipeline/core/task/InventoryTaskAckCallbackTest.java#L34-L39) | 上游用已确认批次的末记录推进位置，Kx 同事务保留批次和末键证据。 | SH08 断在影子行与检查点之间不能推进。 |
| 8 | [MigrationDataConsistencyChecker](https://github.com/apache/shardingsphere/blob/ebb6d23b3626e526969562212535d2927ea7538f/kernel/data-pipeline/scenario/migration/src/main/java/org/apache/shardingsphere/data/pipeline/scenario/migration/check/consistency/MigrationDataConsistencyChecker.java#L109-L123) | [assertCountAndDataCheck](https://github.com/apache/shardingsphere/blob/ebb6d23b3626e526969562212535d2927ea7538f/test/it/pipeline/src/test/java/org/apache/shardingsphere/data/pipeline/scenario/migration/check/consistency/MigrationDataConsistencyCheckerTest.java#L56-L70) | 逐数据节点核对，Kx 强制逐键比对授权范围内的历史与业务列。 | SH07 缺原命令或票据不可激活。 |
| 9 | [MigrationJobAPI](https://github.com/apache/shardingsphere/blob/ebb6d23b3626e526969562212535d2927ea7538f/kernel/data-pipeline/scenario/migration/src/main/java/org/apache/shardingsphere/data/pipeline/scenario/migration/api/MigrationJobAPI.java#L293-L318) | [assertRollback](https://github.com/apache/shardingsphere/blob/ebb6d23b3626e526969562212535d2927ea7538f/test/it/pipeline/src/test/java/org/apache/shardingsphere/data/pipeline/scenario/migration/api/MigrationJobAPITest.java#L163-L182) | 提交与撤销走不同路径。Kx 对已切换并写入的资源要求更高代回迁。 | SH08 未核对前不能回切或丢弃对账证据。 |
