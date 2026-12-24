# Kx.Usage · 实施与 TestSpec

输入为锁定 Design 的 `docs/framework/usage.md`。主包只等 Core。与 Diagnostics 并行，AI.Usage 桥接由 AI 任务负责。先建立独立整型计价对照，再实现产品算法。

## M1 · 契约与失败条件

**US-13 至 US-22 声明。** 在主包 Contracts.cs、`src/Kx.Usage.Cloudflare/Contracts.cs` 分别锁定 ResourceAttempt、AttemptUsage 和 CpuLink、CpuEvidence、CfUsage。后者只引用 Core、Usage、Cloudflare.Runtime。M1 仅用三者声明桩和手排输入，不等 SDK。独立消费者 `tests/consumers/Kx.Usage.Cloudflare.cs` 锁定 ReadNonce、ReadCpu、Cpu、Submitted 的调用，明确先登记再派发。

**US-09 / US-10 账户读写入口** 计价包先冻结 UsageClient、Review、IUsageSnapshots、IUsageSnapshot 及其 EnsureAuthorizedAsync。UsageClient 与 MemoryUsageStore 构造显式收 IClock，消费者只传 orders 别名。写入和管理员读取使用不同权限，快照桩分别记录打开、读取、释放与取消。

* 按 Design 的分配在 `src/Kx.Usage/Contracts.cs` 和 `src/Kx.Usage.Pricing/Contracts.cs` 固定两份公开面，后者只引 Usage、Core。`tests/Kx.Usage.Tests/Fixtures/` 放原始观测，`tests/Kx.Usage.Pricing.Tests/Fixtures/` 写带金额十进制字符串的跨宿主样本，`tests/consumers/Kx.Usage.cs` 只消费主包。每个向量同时保存输入、排序后键、预期逐段结果、结算差异、异常代码。测试中用桌面 BigInteger 有理数整除作独立对照，不把该依赖放入运行时。
* US-01 同 Meter/同 EventId 重放 100 次，预期一次 Inserted、99 次 Duplicate；并发改数量或时间所得 usage.conflict，重读原值不变。换账户、同名 SKU 分区和不同维度各自独立。内存容量 2 时插第三键失败，旧键仍可去重。同一 Read 中途写入新键，首次枚举不可见，下一次可见。读取消、乱序、重键和越界均释放一次。
* US-02 合成账期 [0,2000)，价段 [0,1000)、[1000,2000)。事件 999 和 1000 分别归第一、二段，2000 只归下一期。独立注入单点 (500,101) 归段为 (101,0)。保留 10⁹+1 行点事件的流式对照，逐行恰好归一个价段。以下不同输入分别使用新存储。在 `CollectorTests.cs` 先验宿主采集器，再将输出交给 QuoteAsync。存储事件 d1 覆盖 [500,1500)，子键固定 seg.d1.500.1000、seg.d1.1000.1500。恒速 100 各得 50，恒速 101 在独立场景得 (500,50)、(1000,51)，均 Estimated，重放两个 Duplicate。免 0、单价和 Basis 均 1 时合计 101。实测 40/61 则保持 Measured。无实测也无恒速证据时两个子窗均写 null，两段成本均 null。

### US-12 · 采集独立发布，报价按需加入

1. M1 分别建立两个同名项目、独立测试程序集和消费者。`Kx.Usage` 保留 US-01、US-02 的原始时间和窗口、US-07 的 observation 字节。`Kx.Usage.Pricing` 接管 US-02 的价段、US-03 至 US-05、US-07 的另外三类字节、US-08 至 US-11 的审阅与快照。US-06 和 US-10 中涉及模型的投影留给 AI.Usage，组合测试核对两端，计价生产代码不引用 AI。
2. M2 用 `UsageWire.cs` 和 `PricingWire.cs` 分别实现，沿用同一批旧版字节。仅引 Usage 时调用 PricingWire 和 UsageClient 均须编译失败。新旧语料通过同一 Reader 读取，按完整 Meter 和时间逐项相等。在计价层暂停首次读取，替换第二段原列表第一个 Tier 并清空原外层表。恢复后仍报旧值 30，避免仅浅拷贝。将第二段单价 3 按同一版本改成 9，拒绝重新发布。
3. M3 本地先禁用整套计价包，分别写入 e1、e2 和重投 e1，得到 Inserted、Inserted、Duplicate。恢复计价后用同一批观测核对 30、35、5。再使快照打开失败，确认收件及去重仍正常，报价不伪造为零。M4 三份清单分别为仅 Usage、加 Pricing、加 Usage.Cloudflare。仅写入不得含 Pricing 或 Diagnostics。只加 AI.Usage 的组合归 F22，由 AI 交回实包后检查同一排除条件，Usage.M4 不等 AI。

**2026-12-24 本地签名隔离。** 从 Design 的基础记录、接口代码块按所属程序集拆开，Core 使用上下文桩。以 SDK 11.0.101 的 Roslyn 和 net11.0 引用程序集依次编译，Usage、Usage.Pricing 均通过。只引 Usage 访问 Kx.Usage.Tariff 得 CS0234。此实验仅覆盖这组公开声明，报价与持久化按下文独立验收。

## M2 · 独立实现与数学对照

**US-13 AttemptUsageTests.cs。** `src/Kx.Usage/AttemptUsage.cs` 对接真实 Core。按同一操作 op 生成 w1、w2（父键 w1），时间 999、1000，调用 `AttemptUsage.Point(attempt,meter,1,Source.Measured)` 再用 US-01 原存储重放，各一条 Inserted 和 Duplicate。原键改时间报 usage.conflict。主包验证空键、保留前缀、129 字符、自指、负量和非法单位。宿主目录桩另验父不存在、跨租户复用、错账户、重父与反向环，零次写入。以 US-16 至 US-18 的每个新维度各跑一条 US-07 原格式往返、错误单位与缺测，确认原四行黄金字节不变。

在 UsageClient.cs 实现 US-09。以同一假钟构造 `new MemoryUsageStore(32, clock)` 和 `new UsageClient(aliases, store, new Pricing(clock), snapshots, clock, verified)`。按 US-04 价表用 RecordAsync 发送 13 次和 5 次，每次 1，全部重放一次得 18 个 Duplicate。ReviewAsync 阈值 30 取得 Reached、30、35、5。同一普通写入身份不得读管理员报价，未知别名零存储访问。开票读取抛错与取消均只释放一次租约，不返回部分 Review。发票 EOF 后撤权，末次单项授权必须报 usage.denied，授权两次、释放一次。令读端在首项前、估算后、末次授权期间分别把时钟从 1000 推到截止 1001，令牌不取消，均报 core.deadline_exceeded 且无报告。内存写等待进入临界区期间到期，新增键为零。

1. 存储组写 `MemoryUsageStore.cs`、`SnapshotGuard.cs`，覆盖 US-01/02。按键去重必须早于容量检查。定价组在 Kx.Usage.Pricing 独立写 `TariffTable.cs`、`Pricing.cs`、`FixedCost.cs`，以受控 Reader 接入 US-03/04。核对组写 `InvoiceComparison.cs`，覆盖 US-05。
2. US-03 在同阶下 p=1、b=2，n=1/3/5 依次得 0/2/2；三个数量为 1 的事件合并后为 2。p=long.MaxValue、b=1,000,000、n=1,000,000 应精确返回 long.MaxValue，n 增加 1 则 usage.overflow。用固定种子 23 生成 10,000 组 n、p、b，与 BigInteger 对照全部相等或同为越界。实际消费 9007199254740993 经两端序列化仍精确。
3. US-04 两段的 FreeUnits 均填 10，整期共用一次免费量 10，第一段付费阶梯 [0,5) 单价 2，后续 4；第二段单价对应 3、6，Basis 均 1。第一段 13 单位成本 6，第二段 5 单位占用余下 2 个低价和 3 个高价，成本 24，合计 30。第二段先录入也相同。阈值 30 得 Reached，31 得 Below。重复任意观测、进程重启、换到下一价格版本再重读原快照均不改变旧报价。缺口、重叠、末档有限边界、Basis=0 由 Pricing 拒绝。跨快照同版本改价由 US-08 导入夹具拒绝。
4. US-05 上述报价收到开票 37 和更正 -2，核对结果 (30,35,5)，原报价不变。空发票未知，零值行保留零，同币种 0.0000000001 拒绝精度损失。不同币种、重复行、乱序、跨窗口及更正缺原始引用分别测试，禁覆写原票。发票生成前导入器不得发布为已开票记录。

US-02 用原始恒速 100 覆盖 [500,1500)，免 0、Basis=1。A 全期单价 1 得 100，B 在 1000 改为 3。复用旧点的变体仍报 100，必须拒绝发布。按原区间重分后 B 为 50×1+50×3=200，A 重读仍 100。去掉原始证据后拒绝换指针，删掉恒速证明且无分段实测时两段均缺测。

## M3 · 组合、故障、隔离

M3 先用手写投影与快照桩，不装 AI 或诊断。以下 US-10、US-06 的真实投影和跨模块断言均在 M3 后单独验收。US-10 在 F22 用 TokenObserver 对一次模型调用投影 output=3、input=6、cached=4。丢首写确认，续写时只重复首键，三条齐备前不可发布。打开快照 A 后暂停首读，发布 B 新增另一条 output 与 input_total 组，再恢复。旧报告及指定 A 重算均不变，当前 B 的 input、cached 成本及对应预警均未知。把 input_total 当未命中或再次解析当前指针都须失败。

* F22 按 US-04 记录 e1=(999,13)、e2=(1000,5)。e1 写后丢确认，冷启动时钟已到 1000，原键原时刻重放得 Duplicate。按 US-05 核对开票净额 35，逐段数量 (13,5)、成本 30、Delta=5。改写 e1=(1000,13) 得 usage.conflict，重新报价仍是上述结果。
* F22 另在测试 Reader 对已去重的 e1 注入错误归段时间 1000。整期仍 18，逐段变为 (0,18)，扣除免费量后成本 5×3+3×6=33，Delta=2。独立对照必须同时检出分段与差额偏离。移除变体重跑仍得 30、5。组合时另跑 AI-06 的逐维度重放，切换 DG-02 的采样、导出状态不得改变原键、原时刻或计价结果。
* US-06 AI 用量总输入 10，已知缓存 4、输出 3，验证 ai.input=6、ai.cached=4、ai.output=3。缓存未知则只出 ai.input_total 和已知输出，差价报价为 null。无 Token 数、CPU 缺测、账期中途未知数量都产生 Unknown，禁止推算为零费用。Diagnostics 全量采样和关闭、导出失败三种情况下数量与版本一致。连接只在测试夹具完成，产品 assembly 不引 AI、Diagnostics。
* 用 64 个价段 × 32 阶和 100,000 条流式事件检查峰值，Reader 每次只能有一个 MoveNext 未完成。注入第 50,000 条取消，禁止发布部分报价，释放 Reader，重跑和独立对照结果一致。

### US-14 至 US-22 · Cloudflare 证据桥和恢复

M3 只引主包、真实 Core 和 Runtime，新建 `src/Kx.Usage.Cloudflare/CfUsage.cs`、`CpuReader.cs`，采用静态 Utf8JsonReader。用 `tests/Kx.Usage.Cloudflare.Tests/` 的手工来源、回放目录和 IUsageSink 替身驱动，不依赖部署、管理 SDK、SQL、计价或诊断。持久性对照用测试进程自有的原子文件替换，按下列各阶段重开，记录每个原键的写入和外部派发次数。

**US-14 TraceEventTests.cs。** 账户 a、脚本 shop、事件 fetch，已核对环境和版本，时刻 999，键 w1。首次收取时刻 3001。用原始 UTF-8 单行和下面两条独立的 UsageWire 预期，均无尾 LF。保留原始事件时间与接收延迟 2002。A 缺 CPU 字段，B 恢复该字段，输出依次 93 和 91 字节。

```text
{"ScriptName":"shop","EventType":"fetch","EventTimestampMs":999,"CPUTimeMs":3,"WallTimeMs":40,"Logs":[{"Message":["kx.cpu.v1.ffffffffffffffffffffffffffffffff"]}]}
[1,"observation",["cloudflare","a","worker","global","cpu","ms"],"w1","999",null,"Estimated"]
[1,"observation",["cloudflare","a","worker","global","cpu","ms"],"w1","999","3","Measured"]
```

逐项变异，CPU=0 得 Measured 和字符串 0。仅改 WallTimeMs 不改变结果，写入 40 的变体必须被检出。去掉 Logs、去掉时间、改为截断消息各得 null。重复标记、换 nonce、改脚本、转义重名、负数、指数、Int64 最大值加一依次为 usage.conflict、usage.conflict、usage.denied、usage.format、usage.format、usage.format、usage.overflow。超长一字节、深度 33、129 个键或 4097 个日志均拒绝。只换成未经批准的通道或另一个账户，进入正式分区次数为零。

* **US-15 CoverageTests.cs** 在相同毫秒登记 w1、w2，两者 Ray ID 相同，w2=0、墙钟 80。两个独立标记反序到达，w1 重复送达 3 次，本次实测总计 3，墙钟 120，物理行 2。一个标记对应两个尝试、两个部署混流、作业临时停用、缺少覆盖起点、采样 0.1 均不得产生全量证明。后者即使命中 w1 也不能外推为 30。批内 A、B 两个租户共享一次 CPU=3，仅批表有 3，分户均未知。让供应商时刻 999 与本地登记 1000 跨价界则待核。
* **US-16 DatabaseTests.cs** 语句读行 8、0，写行 0、2，结果 6 行，变化 1。读写合计应为 8、2。去掉第二条 rows_read 只使读总量未知。重复整批汇总必须拒绝。两个请求在同一 DO 活跃区间内重叠，仅凭各自 1000 ms 等待不产生持续量。给独立来源 0.128 GB-s 得 128 gb_ms，0.0001 GB-s 不得截断入账。缺失真实元数据时 SQL 桥保持原行为。
* **US-17 DispatchTests.cs** 未发 NotSubmitted、无单位得空返回。已发 NotSubmitted、SubmittedUnknown、Accepted 三者各验 null、0、1，分别为缺测、实测零、实测一。未发却给 0、非法枚举、负量、把 cpu 传入 Submitted 均失败。一次 Put 的三个本地片、一次 List、两次 Get 以已核实的单位各一得 A=2、B=2。另用每 64000 字节一块的合成队列规则，含内部元数据的计费长度分别为 64000、64001，写一次、第二条多读一次、各删一次，三阶段值 3、5、3，计价视图合计 11，共免 4 后付费 7。逐阶段重置免费量的变体仅付 1，必须检出。
* **US-18 ModelAttemptTests.cs** 手写两份回执，同次调用另提供 17 Neurons 的独立实测，若价目选 model.compute 则不再按 token 收费。模型总输入 10、缓存 4、输出 3 的三行分别与唯一尝试绑定，另一个 API 明确收费两次取两个 api.call/count 各 1。相同供应商回执误经两个来源转发拒绝发布。未知重试成本不得复用首次 token，另有未闭合尝试时阻止宣称来源齐备。M3 只验数据，真实模型投影在 F22。
* **US-19 ParallelAttemptTests.cs** 同操作两个分片，第二个失败后重做，三个真实调用 CPU=2、3、5，累计 10，结果采用两片。另有协调器 CPU=1，合计 11，改为只记胜者得 8，按任务总数均摊也应失败。一个调用覆盖多个分片时仅计该调用，片级无实测。用手写投影喂给桥，不在模块测试引入 Parallel。
* **US-20 RecoveryTests.cs** 在意图落地、已派发未取结论、第一维写入未确认、最后一维已确认未切换、切换后未返回各重开。逐项核对原字节，第一维重复只得 Duplicate。已发未决保持待核，不重发源调用。按 US-15 的两键，将 w1=null、w2=0 放入 A，缺测时显式求和为 null。B 收到 3，写入影子第一行即中断仍读 A，全部就绪切换后只见 B=3，重放切换影响 0 行。w1 改发 4 隔离，旧分区逐字节不变。SQL 直接 SUM 忽略 null 得 0 的错误变体必须检出。
* **US-21 AccountEvidenceTests.cs** 基于同一来源清单用独立的计价消费工程验证 A、B，单价 2、Basis 1、免 0，已出账 7。A 估算、差额均未知，B 估算 6、差额 1。另给当天账户量 3，只对照，不产生第 3 条调用。账户量改 4、漏来源、撤权、缺时区或无采样证明均不自动入账。切回 A 后显式读 B 仍得 6。仅账单更正时也新建快照。
* **US-22 FulfilmentTests.cs** 手写终局回执为一次业务 60。w1、w2 属同一逻辑操作，失联重放后物理 2 条、终局 1 条，迟到 B 不增加扣款。缺少调用证据时，按计算段用量收费路径零派发，固定套餐只验自己的合同和履约确认。撤销合同、伪造终局或把 CPU=3 当作算法独占证据时均不可扣费。

**2026-12-24 上游实测。** 在下表各提交检出目录执行。Go 1.27.4 在 OpenCost 的 core 运行 `go test ./pkg/opencost -run TestCloudCost -count=1 -v`，LoadCloudCost、PropertiesIntersection、Properties_hashKey 三组通过。workerd 源码树下用发布版 1.20261216.1 执行 `TZ=UTC workerd test --compat-date 2026-12-01 --experimental src/workerd/api/tests/queue-test.wd-test`，替换末段为 r2-test.wd-test、self-logger-test.wd-test，再加 `-d TEST_TMPDIR=<新空目录>` 运行 `src/cloudflare/internal/test/d1/d1-api-test.wd-test`。Queue 3、R2 4、Tail 1、D1 5 项通过。R2 在 Asia/Shanghai 的日期断言 946656000000 与 946684800000 相差 8 小时，切 UTC 通过。Queue 有二进制正文按文本读取告警，D1 与 R2 的 tail 用例有退出时丢弃跨上下文动作告警，不推断投递保证。二进制与所读源码分开锁定。

用自写 workerd test 配置令本地 Worker 经自身服务发送三个 fetch，各输出 0、1、2 次相同合成标记并 `await scheduler.wait(20)`，由 tails 记录每个 fetch 的字段。仅第二次满足单标记，三次 cpuTime、wallTime 均为 0，scriptName=null，全部不具备生产资格。另用 Python 3.15.3 的 SQLite 3.55.0 在新临时库按 US-20 建 (snapshot,attempt) 主键，未提交关闭再开，按 `CASE WHEN count(cpu)=count(*) THEN sum(cpu) END` 核对，A=null、B=3，墙钟相加误得 120，原键冲突检出，终局一行 60。以上均未验证 Kx 实包或云端用量。

### US-07 · 持久化和迁移语料

每行分别按 UTF-8 编码，不带尾 LF。使用相同的 Meter 和 [0,2000) 账期，逐条要求 Decode→Encode 字节相同。

```jsonl
[1,"observation",["p","a","s","global","request","count"],"e1","999","9007199254740993","Measured"]
[1,"tariff",["p","a","s","global","request","count"],"p1",["0","2000"],"USD","1",[[null,"1","1"]]]
[1,"estimate",["p","a","s","global","request","count"],["0","2000"],"USD","9007199254740992",[["p1","9007199254740993","1","9007199254740992"]],false]
[1,"invoice",["p","a","s","global","request","count"],["0","2000"],"issuer","i1","l1","USD","9007199254740990",null]
```

四条样本依次为 99、98、150、116 字节。用前两条独立重算第三条，再与第四条核对，Delta=-2。首条数量改为 null 则 NanoCost 和 Delta 都未知。改为数字、`"01"`、`"-0"`、`"1e3"` 或加一字段分别为 usage.format，超 Int64 为 usage.overflow，异常后无写入。迁移演练用同一语料写影子快照，在复制第 2 行、切换前、切换后丢确认各停止一次。旧读者始终读到旧四行，新读者只见完整快照。将影子数量错改为 9007199254740992 必须阻止切换，保留原始数据。

### US-08 · 逐段不确定性与来源完整性

* `SnapshotGuardTests.cs` 使用事件 ID U+E000 和 U+10000，在内存与持久来源各读一次，预期 U+10000 先出。获取枚举器后、首次 MoveNext 前插入的 e3 可见，首次 MoveNext 后插入的 e4 仅下次可见。负数量拒绝，null 不转零。首条返回后取消，不发布任何局部报价。
* `PricingTests.cs` 以 US-04 的两段和免 10 为基准，第一段为 7 和 null（Estimated），第二段 5，预期两段 (Units,Free,NanoCost) 分别 (7,7,null)、(5,0,null)，合计 null、HasEstimates=true，Check=Unknown。完整空快照两个成本均为 0。首段上界=0、起点比账期早 1 均 usage.tariff，Reader 调用 0 次。
* `InvoiceComparisonTests.cs` 同票 a=-2 更正 z=37 按键先 a 后 z，核对 30 得 Delta=5。将 z 移到另一张票或再让 z 更正 a 均 usage.snapshot。发票单行为 Int64.MinValue，估算 0 的 Delta 保持该值，估算 1 则 usage.overflow。报价总额从 30 篡改为 31，拒绝后不读发票。未知估算用不同币种检查先报 usage.currency。
* `ImportTests.cs` A、B 两个租户共用同一模型账户，宿主分配不同运行键，实测分别 (10,3,4)、(10,3,null)，只能发布五行。B 仅落 output 时拒绝发布，补齐后同键重放无新增。再给 A 添加 input_total 即拒绝发布，前一快照仍是五行。另起独立场景，B 仅有 cached=4 而输入未知时 input_total=null，禁止默认估算为 4。
* `PricingViewTests.cs` 对上述同账户五行使用同价段、免 0、单价和 Basis 均 1。计价视图对 ai.input、ai.cached 各补 B 的同键同时间同来源的 null，分别报价 (Units,NanoCost)=(6,null)、(4,null)，ai.output=(6,6)。只含 B 时两个差价维度均 (0,null)，只含 A 时分别 (6,6)、(4,4)。重放后原始五行不增。故意直接读原始行时两笔局部报价错误变为已知，须被检出。
* `ImportTests.cs` 用独立持久目录，免 0、Basis=1，S1 含 p1 单价 2、数量 3，S2 含 p2 单价 5、数量 7。旧调用复制配置后在首次 MoveNext 前暂停，发布 S2 再恢复。旧报价 6，新报价 35，拒绝 14、15。核对两次关联 ID 依次为 S1、S2，两个读取租约各释放一次。重启导入器，把 p1 改为单价 5 必须 usage.tariff，当前仍为 S2，按 S1 重算仍得 6。

### US-11 · 两项合计必须来自同次发布

1. M1 在 `tests/Kx.Usage.Pricing.Tests/AccountReviewTests.cs` 固定 US-09 的 orders 估算 30、账单 35。另加 `Meter("demo","shop","d1","global","db.read","row")`，别名 reads，整期 5 行、免量 0、单一无限阶单价和 Basis 均 1，独立发票 7。反序传别名，Items 对应 orders、reads，合计 35、42、7，阈值 35 得 Reached。改为 36 得 Below。去掉第二张发票得到 35、null、null，显式零额则 35、35、0。只把行数改为 null，预期 null、42、null 与 Unknown。
2. M2 在 `src/Kx.Usage.Pricing/UsageClient.cs` 抽出只读、借用已开租约的共用计价步骤。公开派生端口与新结果在 Contracts.cs。用无集合能力的旧桩、重复别名、同 Meter 的两个别名、33 项、跨账户和过期身份拒绝组合。底层单项 OpenAsync 均为 0。另在导入器让两行竞争同一张票同一行号，将独立价目改为共用免量，分别阻止发布。将 ai.input_total 混入选择集合，报 usage.invalid 且底层不打开集合。用 9223372036854775807 与 1 检查求和溢出。
3. M3 先发布 A，读完 orders 后发布 B，将 B 的 reads 改为 15、开票 17。每份成功报告只打开一次集合、检查三次账户权限、底层计量写入零次。旧租约和指定 A 都应重现 35、42、7，首次打开 B 得 45、52、7。负控把两项的 Id 混成 A 和 B，差额仍为 7，必须在聚合前拒绝。第二项到达前撤销授权或取消，各成员逆序释放一次，整个调用无局部报告。第三次集合授权中只推进假钟至截止，令牌正常，也应 core.deadline_exceeded，按 reads、orders 各释放一次，单项授权零次。F22 在计费前后切换诊断采样率，重算 A 完全相同。

**2026-12-24 本地对照。** 在隔离的 net11.0 控制台项目使用 SDK 11.0.101，清空 NuGet 源，以 `dotnet build -p:UseAppHost=true -c Release` 构建，直接运行宿主三次，逐字节比较输出一致。用 long? 分列对 (30,5) 与 (35,7) 先查空再 checked 求和，结果为 (35,42,7)，改一个开票额为空则开票合计为空，Int64.MaxValue 加 1 触发 OverflowException。该实验只检验手写对照的区分能力，产品实现和 NetWasm 仍按本页验收。

**2026-12-24 本地对照补测。** 手算与整数脚本比对，直接沿用 500 时刻的原点结果为 100，拆分成 50、50 后为 200。SQLite 以两条同值异键输入，换序重放时插入数为零，保留两条。此处未接入供应商或拟议的 Kx 存储。

**M3 后的联合消费。** F22 的 US-12 采集场景用 US-01 存储承接 E21 的管理宿主夹具。账户 a、稳定来源 b、行号 L1 和 L2，两个相同合规点事件各 1，键 `cf.1_a1_b2_L1`、`cf.1_a1_b2_L2`。首次两个 Inserted，颠倒顺序重放两个 Duplicate，读回两项、总量 2。只有类别候选、缺任一键、绑定异载荷或同批重号均整批零次 RecordAsync，不能只检查去重后行数。独立对照把行号换成数值，必须检出误并。F21、F22、E21 分别验收，不向生产包添加管理、Boot 或诊断依赖。

## M4 · 发布与证据

US-13 至 US-22 三套独立消费者分别还原主包、加 Pricing、加 Usage.Cloudflare。逐工程禁传递编译引用，显式安装直接边，删 Runtime 后桥消费者对 Submission 的调用必须失败。M/A/N 各留包清单、裁剪后大小、分配、吞吐、最大行和中断恢复数据。禁装桥验证普通写入和定价仍成功。撤权即停收，回退到旧解码器时锁住不支持的新分区，保留原始证据和去重记录。

**独立阶段后。** F22 在 `tests/framework/F22/AttemptEvidenceTests.cs` 用实包复跑 US-13 至 US-22，包括 AI.Usage、Diagnostics 关闭与满采样、价格重算。F22 只验本地目标。F10 在 N 验 US-14、US-15 的真实桥和受控证据，在 C 验实际调用与异步关联，管理端留在独立宿主。E21 独立验管理读取。E25 由商业账模块负责，应用核对 US-22、CR15、CR16。E26 由 Usage 负责，在独立组合宿主显式安装实际所需的桥、并行、商业和计价包，用 CM02、CM03 的受控导出核对 US-21。先确认真实 Worker 资格，再按 US-19、US-22 从业务回执逐次追到资源、账户日量、价目版本、已出具账单与实际合同净收入。按同期间和币种分别列明估算、实付、退款、共享成本及未分摊余额，任一成本或收入缺证则对应净收益未知，禁止混加调用和汇总。C 另用隔离付费资格、获批最小日志作业和独立收取宿主，分别记录单请求、失败、服务调用、批与冷启动，保留脱敏的调用匹配数、时延分布、采样配置、账户日量与出账差异。无实测时不得宣称可按计算段收费。

交付 US-09、US-10 的别名、版本、事件和释放计数。手装纯 Usage 与应用接 AI.Usage 分开验证，缺可信来源禁止生成零成本报告。

以下命令在 Plan 中查阅文档依赖与门禁，实际产品测试结果另行归档。

```sh
python3 eng/ci/schedule.py --module usage
```

归档 US-01..12、F22 的输入输出差异、价表快照、签名、数值跨 JS 回读、NuGet 独立消费、NativeAOT 和当前 NetWasm的状态、内存与吞吐对照。离线门禁仅用合成价格和发票。云验收在隔离账户按真实账期留存脱敏供应商观测、价目证据和实际已出具的账单核对记录。若无法取得某一维度或最终票据，该项保持未验证。

## 上游行为与实施映射

计价主参照为 [OpenCost v1.122.0](https://github.com/opencost/opencost/tree/96c67b0ce4223049ec94b44659123aa7b0f8c1b8)。Cloudflare 证据另读 workerd 的调用与回执行为。两者仓库根许可均为 Apache-2.0，保留各自 NOTICE 和子目录例外，不复制代码、测试或发行包，不引入运行依赖。先读 [CloudCostSetRange.LoadCloudCost](https://github.com/opencost/opencost/blob/96c67b0ce4223049ec94b44659123aa7b0f8c1b8/core/pkg/opencost/cloudcost.go#L640) 和 [TestCloudCost_LoadCloudCost](https://github.com/opencost/opencost/blob/96c67b0ce4223049ec94b44659123aa7b0f8c1b8/core/pkg/opencost/cloudcost_test.go#L25)，再分开审阅价格、存储和序列化。保留分区、窗口和独立成本维度。Kx 的固定精度、免费量、差额核对与写后确认采用本模块规则，上游的浮点成本分摊没有这些保证。FOCUS 仅用来核对开票字段含义。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
|---|---|---|---|---|
| 1 | [CloudCostProperties.hashKey](https://github.com/opencost/opencost/blob/96c67b0ce4223049ec94b44659123aa7b0f8c1b8/core/pkg/opencost/cloudcostprops.go#L343) | [TestCloudCostProperties_hashKey](https://github.com/opencost/opencost/blob/96c67b0ce4223049ec94b44659123aa7b0f8c1b8/core/pkg/opencost/cloudcostprops_test.go#L260) | `Contracts.cs` 的 Meter 用六项独立字段和原始 EventId 作唯一身份，不以聚合摘要替代去重键。 | US-01 同名 SKU 跨账户、区域或维度互不覆盖，完全相同条目 100 次只写 1 次。 |
| 2 | [MemoryRepository.Put](https://github.com/opencost/opencost/blob/96c67b0ce4223049ec94b44659123aa7b0f8c1b8/pkg/cloudcost/memoryrepository.go#L62) | [TestMemoryRepository_Put](https://github.com/opencost/opencost/blob/96c67b0ce4223049ec94b44659123aa7b0f8c1b8/pkg/cloudcost/memoryrepository_test.go#L185) | `MemoryUsageStore.RecordAsync` 改写同窗口覆盖策略，先校验重复和冲突，再判容量。 | US-01 容量 2 时第三键为 usage.capacity，旧键仍能返回 Duplicate。 |
| 3 | [MemoryRepository.Get](https://github.com/opencost/opencost/blob/96c67b0ce4223049ec94b44659123aa7b0f8c1b8/pkg/cloudcost/memoryrepository.go#L38) | [TestMemoryRepository_Get](https://github.com/opencost/opencost/blob/96c67b0ce4223049ec94b44659123aa7b0f8c1b8/pkg/cloudcost/memoryrepository_test.go#L13) | `SnapshotGuard.cs` 保留读取隔离，固定一次枚举的有序快照和归属，取消时释放读取器。 | US-01、US-06 读中写入在下一快照可见，第 50000 条取消后无部分报价。 |
| 4 | [CloudCostSetRange.LoadCloudCost](https://github.com/opencost/opencost/blob/96c67b0ce4223049ec94b44659123aa7b0f8c1b8/core/pkg/opencost/cloudcost.go#L640) | [TestCloudCost_LoadCloudCost](https://github.com/opencost/opencost/blob/96c67b0ce4223049ec94b44659123aa7b0f8c1b8/core/pkg/opencost/cloudcost_test.go#L25) 的 Off Grid | 采集器按实测或已证明恒速的持续量分段，`Pricing.QuoteAsync` 仅把点事件按左闭右开定位。 | US-02 999、1000 分别属于前后段，恒速 100 拆为 50/50，无实测且无恒速证据时逐段缺测。 |
| 5 | [PricingSet.Checksum](https://github.com/opencost/opencost/blob/96c67b0ce4223049ec94b44659123aa7b0f8c1b8/core/pkg/pricing/pricingset.go#L38)、[PricingSet.Clone](https://github.com/opencost/opencost/blob/96c67b0ce4223049ec94b44659123aa7b0f8c1b8/core/pkg/pricing/pricingset.go#L84) | [TestChecksumPriceSensitivity](https://github.com/opencost/opencost/blob/96c67b0ce4223049ec94b44659123aa7b0f8c1b8/core/pkg/pricing/pricingset_test.go#L39)、[TestCloneIndependence](https://github.com/opencost/opencost/blob/96c67b0ce4223049ec94b44659123aa7b0f8c1b8/core/pkg/pricing/pricingset_test.go#L167) | `TariffTable.cs` 保留版本隔离，加上无缺口检查和原始证据；免费量与累计付费阶梯跨价段连续。 | US-04、F22 改价不污染原份，13 和 5 两段得到 6 与 24，阈值 30 已达到。 |
| 6 | [formatFloat64ForResponse](https://github.com/opencost/opencost/blob/96c67b0ce4223049ec94b44659123aa7b0f8c1b8/core/pkg/opencost/allocation_json.go#L135) | [TestFormatFloat64ForResponse](https://github.com/opencost/opencost/blob/96c67b0ce4223049ec94b44659123aa7b0f8c1b8/core/pkg/opencost/allocation_json_test.go#L225) | `FixedCost.cs` 不采用上游展示用浮点舍入，商余分解后每段每阶一次取偶。 | US-03 半单位 1/3/5 得 0/2/2；10000 个样本与独立整型对照相同或同为超界。 |
| 7 | [ParseCurrency](https://github.com/opencost/opencost/blob/96c67b0ce4223049ec94b44659123aa7b0f8c1b8/core/pkg/unit/currency.go#L50)、[NewCloudCost](https://github.com/opencost/opencost/blob/96c67b0ce4223049ec94b44659123aa7b0f8c1b8/core/pkg/opencost/cloudcost.go#L25) | [TestParseCurrency_CaseInsensitiveAllConstants](https://github.com/opencost/opencost/blob/96c67b0ce4223049ec94b44659123aa7b0f8c1b8/core/pkg/unit/currency_test.go#L84) | `InvoiceComparison.cs` 区分估算与开票，拒绝隐式大小写变换和汇率换算，差额按有符号行相加。 | US-05 报价 30、开票 37、更正 -2 得差额 5；币种不同拒绝，空发票保留未知。 |
| 8 | [Allocation.MarshalJSON](https://github.com/opencost/opencost/blob/96c67b0ce4223049ec94b44659123aa7b0f8c1b8/core/pkg/opencost/allocation_json.go#L146) | [TestAllocation_MarshalJSON](https://github.com/opencost/opencost/blob/96c67b0ce4223049ec94b44659123aa7b0f8c1b8/core/pkg/opencost/allocation_json_test.go#L12) | `UsageWire.Encode` 写版本化有序数组和整数文本。导入器写完影子快照、核对全量后才 CAS 切换。 | US-07 四段长度 99/98/150/116，跨 JS 保留 9007199254740993，差额 -2；影子错一单位阻止发布。 |
| 9 | [CloudCost](https://github.com/opencost/opencost/blob/96c67b0ce4223049ec94b44659123aa7b0f8c1b8/core/pkg/opencost/cloudcost.go#L640) | [CloudCostTests](https://github.com/opencost/opencost/blob/96c67b0ce4223049ec94b44659123aa7b0f8c1b8/core/pkg/opencost/cloudcost_test.go#L25) | UsageClient.RecordAsync 保留原计量时刻。 | US-09 重放后成本仍为 30。 |
| 10 | [MemoryRepository](https://github.com/opencost/opencost/blob/96c67b0ce4223049ec94b44659123aa7b0f8c1b8/pkg/cloudcost/memoryrepository.go#L38) | [MemoryRepositoryTests](https://github.com/opencost/opencost/blob/96c67b0ce4223049ec94b44659123aa7b0f8c1b8/pkg/cloudcost/memoryrepository_test.go#L13) | IUsageSnapshot 固定来源窗口和价表。 | US-10 指针变化不影响旧租约。 |
| 11 | [CloudCostSetRange.AccumulateAll](https://github.com/opencost/opencost/blob/96c67b0ce4223049ec94b44659123aa7b0f8c1b8/core/pkg/opencost/cloudcost.go#L444) | [TestCloudCost_LoadCloudCost](https://github.com/opencost/opencost/blob/96c67b0ce4223049ec94b44659123aa7b0f8c1b8/core/pkg/opencost/cloudcost_test.go#L267) | 参考按集合汇总及分窗数据装载测试。额外校验独立计价范围、不可变同一版本和精确整数金额。 | US-11 混入另一快照时差额相同也拒绝。 |
| 12 | [PricingSet.Clone](https://github.com/opencost/opencost/blob/96c67b0ce4223049ec94b44659123aa7b0f8c1b8/core/pkg/pricing/pricingset.go#L84-L100) | [TestCloneIndependence](https://github.com/opencost/opencost/blob/96c67b0ce4223049ec94b44659123aa7b0f8c1b8/core/pkg/pricing/pricingset_test.go#L165-L198) | Pricing 只在报价侧冻结层级表，读取期间修改输入不得改变结果。 | US-12 计量包可单装，旧报价仍为 30。 |
| 13 | [Outcome.copyTo](https://github.com/cloudflare/workerd/blob/bf3ac21df07d7a89ea79b6578fd05258e7dde7f5/src/workerd/io/trace.c++#L1973-L1990) | [Outcome往返](https://github.com/cloudflare/workerd/blob/bf3ac21df07d7a89ea79b6578fd05258e7dde7f5/src/workerd/io/trace-test.c++#L920-L937) | CPU 和墙钟按两个字段存放。桥只认获准的 Logpush CPUTimeMs。 | US-14 改墙钟不改 3。 |
| 14 | [getTraceLogs](https://github.com/cloudflare/workerd/blob/bf3ac21df07d7a89ea79b6578fd05258e7dde7f5/src/workerd/api/trace.c++#L74-L80) | [SelfLogger](https://github.com/cloudflare/workerd/blob/bf3ac21df07d7a89ea79b6578fd05258e7dde7f5/src/workerd/api/tests/self-logger-test.js#L19-L43) | 核对标记嵌套，不传播日志正文。 | US-15 双标记拒绝。 |
| 15 | [aggregateD1Meta](https://github.com/cloudflare/workerd/blob/bf3ac21df07d7a89ea79b6578fd05258e7dde7f5/src/cloudflare/internal/d1-api.ts#L984-L1007) | [D1交叉查询](https://github.com/cloudflare/workerd/blob/bf3ac21df07d7a89ea79b6578fd05258e7dde7f5/src/cloudflare/internal/test/d1/d1-api-test-common.js#L422-L442) | 上游 span 对缺字段补 0，计量必须保留未知。 | US-16 结果 6 行与读取 8 行分开。 |
| 16 | [sendBatch](https://github.com/cloudflare/workerd/blob/bf3ac21df07d7a89ea79b6578fd05258e7dde7f5/src/workerd/api/queue.c++#L379-L415) | [批发与重投](https://github.com/cloudflare/workerd/blob/bf3ac21df07d7a89ea79b6578fd05258e7dde7f5/src/workerd/api/tests/queue-test.js#L109-L140) | 大小、消息数量、提交次数各自独立。 | US-17 逐阶段得 3、5、3。 |
| 17 | [R2条件预检](https://github.com/cloudflare/workerd/blob/bf3ac21df07d7a89ea79b6578fd05258e7dde7f5/src/workerd/api/r2-bucket.c++#L1538-L1556) | [非法ETag](https://github.com/cloudflare/workerd/blob/bf3ac21df07d7a89ea79b6578fd05258e7dde7f5/src/workerd/api/tests/r2-test.js#L1097-L1113) | 区分发前拒绝和发后确认未写，另查收费证据。 | US-17 仅未派发省略资源点。 |

第 1 项冻结后并行推进 2–3 的存储、4–6 的计价与 7 的结算，8 先用固定样本单测，合并后以 F22 重放价格边界和丢失确认。回退仅切回核验通过的读取指针及对应价表。新版本产生的追加记录先按同键无损复制并复核，不能回退的分区暂停切换，保留全部原始行与更正链。
