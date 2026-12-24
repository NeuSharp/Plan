# Batch · 独立分页和带检查点的分区作业

F37 / BA01。锁定 Design 同名页。主包只凭 Core 在 `src/Kx.Batch/` 实现，`src/Kx.Batch.Execution/` 只借 Execution 与 Reliability 公开契约准备适配。分别使用 `tests/Kx.Batch.Tests/` 和 `tests/Kx.Batch.Execution.Tests/`。Chunk 的语义输入交给 `src/Kx.Generators/Features/Execution/` 的 JobTable。主包、适配器与编译正反例可并行，合入后复用 EX06、EX14、EX22、EX24..EX28，原作业用例不删。

## M1 合同与负例

- BA06 从长度 6、三等分与固定源 s7 手录三份 20 字节父检查点、子分区边界及预期计数。主包只用 Pages，持久组合沿用 BatchMonitor、Batch.Request、IStagedStep 与 IJobStore。无需添加第二套任务依赖接口。

- 对应语义读取、诊断和单元测试归 `Features/Execution/Batch/`，不另建生成器，不另发 JobTable。独立引用核对 Kx.Generation 元数据，缺未选桥时不得出现版本错误。

- BA01 独立消费者 `CopyTests.cs` 放入 0..100，读取器记录版本和区间，处理器 x+1，内存 sink 记录页和内容。用 50 项页复制，范围为 [0,50)、[50,100)、[100,101)，输出顺序 1..101，原 cursor 不被修改。末次继续读，reader 与 sink 均无增量。检查编译和发布闭包只有 Core，无 SQL、消息、调度、作业和事务程序集。短页、多页项、错误版本、取消、处理中断和 sink 抛错不返回新位置。
- BA02 在 `PartitionTests.cs` 以独立任意精度整数计算 floor 对照。n 取 0、1、101、201、Int64.MaxValue，p 从 1 至 256，每个相邻区间首尾一致、总覆盖不重叠、空区不读。201/2 的区间必须是 [0,100)、[100,201)。非法 i、p、负长度、Size 0/101、非法源字节、跳过索引超区间、倒序或计数不合均在读取前失败。

## M2 主实现

- BA06 在 `PartitionTests.cs` 复核 [0,2)、[2,4)、[4,6) 的边界。第 0 区跳过索引 1，其余分别完成两项，乱序返回三份独立结果也不共享计数。主包不合并跨 Job 状态，持久汇合交桥执行。

1. `Pages.cs`、`PageState.cs` 实现只读快照、单页纯处理和显式输出。BA03 第一页跳 10 条，第二页第 11 条时不调用第二次 writer，进度保留第一页。5 项全跳返回 Next=5，输出零次。关 SkipInvalid、普通异常、从 reader 或 writer 抛 InvalidItemException 时都不能按坏项计入。分别在读前、处理中、输出前取消，验证后续调用为零。
2. `PartitionCodec.cs`、`ChunkStep.cs`、`ProgressStore.cs` 按公开类别 08 与 IStagedStep 编码，桥的独立消费检查归 PK.Batch.Execution，主包 M2 仅验纯页，不依赖桥。桥按冻结的公开端口验证编码和编译，M3 用真实 Execution 取得已确认租约，禁止伪造内部构造器。BA04 固定 08 双向字节、空分区零进度、无末页引用、按 JobId 与分区隔离、尾字节、越界和错误版本。验证 JobTable 只生成一次，writer 不能覆盖技术区、其他 OutputArea 或先提交。缺首步、类型不闭合和错误 Processor 分别定位对应 001/003。
3. 桥的 `BatchMonitor.cs` 和分区父步骤分别用公开 IJobStore 及 JobWire 实现。BA05 启动两分区，第二分区首批 100 项已确认后重启只读索引 200。失去启动响应以同键核对，Accepted/null 不能当子作业完成。汇合中断不重复累计，暂停时不越过未完成区。父游标最终等于分区数，计数之和等于源长。监控第一次与末次 Job Revision 不同丢弃结果，未提交分区为 null，跨租户不泄露作业或偏移。

## M3 集成故障

- BA06 `tests/Kx.Batch.Execution.Tests/JoinRecoveryTests.cs` 按 2、0、1 次序确认子结果，对照 Design 三个固定向量。区 2 已完成时区 0 未完成，父不得计入 2。区 0 完成后在父提交前杀进程，恢复仍从 0，第一次提交后丢响应，恢复从 1，最终成功 5、跳过 1，三个子启动各 1 次。另取 17 个分区确认一轮最多读 16 个。错号 09、已完成缺页、源漂移、混读修订、父取消但子有未决效果分别断言拒绝、隔离或留待核。负控按最大完成号推进，区 2 先结束时必须检出跳过 0 和 1。

- BA04 用两个步骤域分别注入同分区不同会话的 store 和 clock，唯一定义表创建时零解析，运行仅访问本域。后继在旧持有人首次读页前提交第二页，旧持有人只报 stale；同一 Job 版本单改页字节才报 corrupt。另用 55 项、首批写 pages/load.7.0、末 5 项全跳，两个 08 解出 OutputRef=load.7.0，清空或加 Area 均失败。两页 08 的 ?s outputRef 字节均应为 `01000000086c6f61642e372e30`。M4 独立包复读同一固定字节。重放 EX24、EX25、EX26 的页二三处中断、过期 fence 及版本冲突。输出页、08、步骤、Job 版本、事件和释放槽同存同撤。提交回执丢失核对原操作，禁止执行第二次业务写。负控一先写业务再停机产生孤页，负控二先推进游标再停机导致第二页漏项，必须分别被业务与偏移联合断言捕获。
- BA05 重放 EX06、EX14、EX22 的分块声明分支、EX28 和远端 Wait 回执，先投错误来源和重复空接单，再投一次可信回复。只有最后一项可推进。独立启动端用 JobWire.EncodeView 传 09。以 load.p.0、Ready、copy、修订 1、fence=0、Due=0、无错误为例，预期 `0109000000086c6f61642e702e300000000004636f70790000000000000001000000000000000001000000000000000000`。另库换成其他子 ID 的合法 09，父步报 invalid_result 且原启动计数不增加。停用 Scheduler 时仍能显式启动、恢复、观察分区。不装 Batch.Execution 时普通 Job 不读 08。旧版本和已完成分区保留。无旧定义暂停，补回后沿原位继续。

E19 另用模板 load 验证两个实际槽的首步、重启与读取；重用第一槽 08 到第二槽必须拒绝。完整 EX22、EX27 只在 [E19 场景](execution.md) 同时装配两座桥，独立发布不等待对方产物。

## M4 发布验收

- BA06 桥消费者在真实存储和断电恢复后重验每个 08、03、父检查点与输出，主包独立发布只验分区。F37 逐项复验失租、已提交父进度与重复启动。E19 再叠加周期槽和工作者切换。先暂停新父任务，核对仍有资格运行的子作业与旧源权限后才切回旧版本，未确认项保留。
- 本机 Temporal Server 在下表固定提交以 Go 1.27.4 执行 `go test -count=1 ./service/worker/batcher -run 'TestActivitiesSuite/(TestRecordCompletedPages_ResumeTracksOldestIncompletePage|TestDeterministicRequestID_ScopedToJob|TestHeartbeatInterval)$'`，三项均通过。Python 3.15.3、SQLite 3.55.0 WAL 初置已提交 50 项，子进程 BEGIN IMMEDIATE 写第二页 50 项、将偏移从 50 改到 100，分别在提交前、提交后用 os._exit(44) 退出。每组重开观察 (偏移,页项和) 为 (50,50)、(100,100)。改为先单独提交第二页再退出，得 (50,100)，负控暴露孤页。只证明本机事务边界，真实宿主的结果确认和恢复须另验。

- 在 M、A、当前 NetWasm N 独立安装两种消费者，C 以真实 DO 做重启、CAS 与旧读，运行 `dotnet kx test-slice jobs` 的 EX27 批次分支，只追加 Batch 和 Batch.Execution。显式启动 Load，三页及 finish 四轮，关闭后重开同库，重复 Start 不新增行。无 Schedule、InstallAsync 或周期唤醒。记录每次调用的范围、累计计数、行版本、输出页数、峰值与事件预算，禁止把测试正文作为指标标签。未核实的外部结果留在核对态。回退时禁新建，保留旧定义、所有 08、对应步骤和待核结果，确认双读后再恢复。
- 本地用 Python 与 SQLite 3.55.0 验证 1280 组分区网格、页二写入后回滚、过期 fence、提交后断开重开，实际偏移依次为 50、50、100，最终页大小 50/50/1。拆成先写业务的两个事务能检出孤页。此为算法与事务原语实验，不能代替 Kx 实机发布验证。

- 本地用 .NET SDK 11.0.101 的 Roslyn 按 C# 14 将文档签名分别编为独立引用夹具，方法体仅占位。Core+Batch 的预览、加入 Batch.Execution 后的 Load、Bins、Pages 和进度读取均编译通过。移除该桥保留持久声明触发 CS0234。此项只证明签名隔离。

## 上游行为与实施映射

Temporal Server 固定在 `3d5633b060526deb3c357ed5158a7518b1004c45`，[MIT 许可](https://github.com/temporalio/temporal/blob/3d5633b060526deb3c357ed5158a7518b1004c45/LICENSE#L1-L23) 列明 Temporal 和 Uber 的版权及副本声明要求。仅对照行为与测试，不引入服务端、SDK 或 Go 依赖。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [ChunkOrientedStep.java · doRead](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-core/src/main/java/org/springframework/batch/core/step/item/ChunkOrientedStep.java#L913) | [ChunkOrientedStepTests.java · testReadNoMoreThanAvailableItemsInSequentialMode](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-core/src/test/java/org/springframework/batch/core/step/item/ChunkOrientedStepTests.java#L199) | Spring 样本读五项后第六次取空。已知长度只取有效范围，禁止探读。 | BA01 第三页只请求 1 条。 |
| 2 | [doSkipInProcess](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-core/src/main/java/org/springframework/batch/core/step/item/ChunkOrientedStep.java#L1034-L1042) | [testProcessSkipCountAccuracyInSequentialMode](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-core/src/test/java/org/springframework/batch/core/step/item/ChunkOrientedStepTests.java#L577-L612) | 仅显式坏项可跳，按已提交累计数裁决。 | BA03 第 11 项停止。 |
| 3 | [ChunkOrientedStep.java · doWrite](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-core/src/main/java/org/springframework/batch/core/step/item/ChunkOrientedStep.java#L1133) | [ChunkOrientedStepTests.java · testItemStreamUpdateStillOccursWhenChunkRollsBack_bugReproduction](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-core/src/test/java/org/springframework/batch/core/step/item/ChunkOrientedStepTests.java#L424) | 以回滚测试的零次 update 断言为准。写描述与新页同批提交。 | BA04 中断无孤页和漏项。 |
| 4 | [PartitionStep.java · withCompletedPartitions](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-core/src/main/java/org/springframework/batch/core/partition/PartitionStep.java#L150) | [PartitionStepTests.java · testRestartWhenSomePartitionsAlreadyCompleted](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-core/src/test/java/org/springframework/batch/core/partition/PartitionStepTests.java#L278) | 按分区重启，汇合时保留已完成区，取消重发。 | BA05 只处理剩余索引 200。 |
| 5 | [recordCompletedPages](https://github.com/temporalio/temporal/blob/3d5633b060526deb3c357ed5158a7518b1004c45/service/worker/batcher/activities.go#L150-L166) | [TestRecordCompletedPages_ResumeTracksOldestIncompletePage](https://github.com/temporalio/temporal/blob/3d5633b060526deb3c357ed5158a7518b1004c45/service/worker/batcher/activities_test.go#L1774-L1815) | 按最早未完成区保存父游标，已完成后续区无需重启。 | BA06 先确认 2，汇合仍从 0 开始。 |
| 6 | [deterministicRequestID](https://github.com/temporalio/temporal/blob/3d5633b060526deb3c357ed5158a7518b1004c45/service/worker/batcher/activities.go#L713-L720) | [TestDeterministicRequestID_ScopedToJob](https://github.com/temporalio/temporal/blob/3d5633b060526deb3c357ed5158a7518b1004c45/service/worker/batcher/activities_test.go#L2188-L2197) | 子操作键固定在父任务和分区范围，Kx 使用可校验的显式段。 | BA06 相同启动重取 09，原子任务不重建。 |
