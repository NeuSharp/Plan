# Scheduler · 周期计算和持久安装

F36 / SC01。只用锁定的 Design 同名页和 Core 公开契约先交付 `src/Kx.Scheduler/`。独立流水线在 Execution 与 Reliability 公开契约上交付 `src/Kx.Scheduler.Execution/`，各自测试放 `tests/Kx.<包后缀>.Tests/`。编译期装配归 `src/Kx.Generators/Features/Execution/` 的唯一 JobTable。原 EX 编号仍用作拼装回归，调度实现与单元测试全部归本页，Execution 不复制语法器或安装器。

## M1 合同与负例

- SC06 手列同一资源的调度表 07、版本 7、模板 Due=10000、EveryMs=10000、nextSlot=10000、highWater=null 和 8 个相同观察时刻。M1 不引入 Alarm、Cron 或 Job 的实现，复用既有签名。

- 对应语义读取、诊断和单元测试归 `Features/Execution/Scheduler/`，不另建生成器，不另发 JobTable。独立引用核对 Kx.Generation 元数据，缺未选桥时不得出现版本错误。

- SC01 在 `LocalScheduleTests.cs` 使用只引用主包的消费者。手写 watch 与 [Scheduled] 等价，EveryMs=60000、From=0、effective=60001。119999 读得 Next=120000、无调用，120000 只开一个独立域、正常释放，Fire=HighWater=120000 且 Next=180000，重复唤醒零调用。M1 只固定手写输入、签名和预期。M2 编译生成与手写两版，核对发布依赖无 Execution、Reliability、Messaging、Batch、Boot 或云库。PK.Scheduler.Execution 另验仅加 Scheduler.Execution 的传递引用不得使本地模式变持久。显式 DurableSchedules 后同一项不得留在本地表，和普通 Job 重名报 001。
- SC02 在 `UtcScheduleTests.cs` 手录 2025-03-01 后 `0 0 29 2 *` 命中 2028-02-29 00:00 UTC，再次命中 2032。覆盖 2100 非闰、2400 闰、周日 0、月末、日 31、`*/15`、范围并集、首槽恰在生效时刻和越过整分钟一毫秒进位到下一分钟。拒绝 `0 0 31 2 *`、星期 7、六段、时区、空列表项、逆区间、步长零、双相位、零版本、同名和非法签名。手写零副作用，生成定位 KXEXECUTION001/003。

## M2 主实现

- SC06 在 `UtcScheduleTests.cs` 对 35000 的首轮及 nextSlot=40000、now=61000 的后轮做纯计算。后轮 Skip、Coalesce、CatchUp 的 Fire 分别是 null、60000、40000，HighWater 分别 60000、60000、40000。把 now 回拨至 39000，未来首槽仍为 40000。只验选择，不在主包持有租约。

1. `UtcSchedule.cs` 写范围校验、位集正反向求值和差值整除。SC03 从 10000 起每 10000，35000 观察 Skip、Coalesce、CatchUp 的 (Fire,HighWater,Next) 分别为 (null,30000,40000)、(30000,30000,40000)、(10000,10000,20000)。同一时刻继续 CatchUp 到 20 秒和 30 秒。仅一槽三者均执行。对比 2000..2399 的逐日独立日历，另测从纪元到上界每秒积压不能逐槽循环，最大时刻合法末槽之后为 null，回拨、未来槽无倒退。
2. `LocalSchedule.cs` 和 `JobTable.CreateLocal` 并行。SC01 再测首次开域抛错保留槽、调用异常仍释放且不再调用同槽、重入拒绝、跨租户拒绝、预取消零解析、同名类按完整名稳定排序。关闭宿主重开本地实例可能再执行，不能以此提供幂等承诺。
主包 M2 不等待 Execution、Reliability，也不补这两个模块的接口桩。延后两者的 M1，SC01 的本地分支、SC02、SC03 仍能独立运行。

## M3 集成故障

- SC06 在 `tests/Kx.Scheduler.Execution.Tests/ConcurrentWakeTests.cs` 从同一 07 版本释放八个扫描者，验证一个 s.w.30000、一份初始事件和定义，07 版本 8，下一槽 40000。把前任设 Waiting、NeedsReview 两种状态，40000 仅续查到 41000。回拨零提交。前任终止后在 61000 检查三种策略。负控先把检查时间 41000 覆盖逻辑槽 40000，CatchUp 的稳定 ID 必须偏移或被拒绝。禁用一个来源不影响其他已授权来源的原子检查。

- PK.Scheduler.Execution 在 Execution、Reliability 的公开契约冻结后独立推进，M3 汇合。桥的 `ScheduleStore.cs` 和 `ScheduleCodec.cs` 实现公开 IScheduleControl、IJobSource。SC04 在端口替身上安装两次，核对一条 07、零业务构造，改版本不给 revision 拒绝。禁用后重复部署不复活，更新保留在途，移除须显式禁用。手录 07 的 00 和 01 两种可空字段、全切点、未知版本、尾字节、跨租户、旧模板和错误高水位。未附授权、时钟或原子窗口拒绝启用。

- SC04/EX23 用 60001 和 120001 两次部署同一 watch 声明，再回退。锚点仍为 120000，已消费槽、高水位、在途项和禁用位不变，重装零写。改相位或升版仍冲突。禁用时旧 revision 的 Put 报 stale，当前 revision 的相同模板 Put 重新启用，已消费 120000 时只恢复到 180000，前任未终止不得抢跑。
- SC05 在真实桥重放 EX04、EX17、EX21、EX22 的定时声明分支、EX23。两个扫描者同时读取同版，保留一份 Job、定义、初始事件和 07 更新。分别在计划 Put 前、实例写入后未提交、提交后回执前中断，恢复后旧槽或已确认实例二选一。不得先写模板再 Start。预置 8 个活跃和第 9 个到期项，首轮仅顺延检查时间，第二轮可取第 9 个。Retry 与扫描交换胜者，只有胜者可写，旧 Retry 失效。再令同一槽的步骤先获 fence=4，截止后由 5 接手成功，4 的迟到提交必须连同事件全部撤销，重送不得再建该槽。取消、失败和完成可放行后续槽，暂停不可。
- 正例重送唤醒时旧槽已不在到期集。另建故障夹具，在前任终止且下一槽尚未到期时，强制把旧 Fire 送入提交前校验，携当前 07 版本和当前前任，不回拨已存游标。仅绕过选槽及高水位检查，稳定 JobId 仍撞键，整组撤销。仅把槽 ID 改为附序号的新键（同步调整测试版桥和 launcher 两端校验），高水位仍挡住。两项同时失效，必须实际观察同租户同计划同 Fire 两次已提交创建和两条初始事件，校验拒绝不算命中。云适配仅用已登记的真实分区，断开 Alarm 的恢复用 Cron 触发，任一途径不得改变 UTC 选择或启动第二个常驻定时器。

E19 定时分支用显式载荷模板，在相邻两槽各导入 101 项。中断、重送及每槽页键按 EX27 实验，禁止直接以空载荷启动分块步。完整 EX22、EX27 只在 [E19 场景](execution.md) 同时装配两座桥，独立发布不等待对方产物。

## M4 发布验收

- SC06 主包和持久桥分别复跑计算及多扫描者。F36 通过 Execution 的原子入口验证启动与恢复，E19 组合宿主另加 Execution.Cloudflare 和 Cloudflare.Runtime，真实 Cron 补偿 Alarm 漏设。撤销扫描权、回退后重启再授予，不得退回高水位 0。原始证据保留 07、各实例 06 与 04 的键及修订、UTC 和平台事件类型。
- Temporal Server 下表固定提交，Go 1.27.4 执行 `go test -v -count=1 service/worker/scheduler/buffer.go service/worker/scheduler/buffer_test.go`，14 个子例通过。Python 3.15.3、SQLite 3.55.0 WAL 实验用 8 个独立进程在 BEGIN IMMEDIATE 后各执行 `UPDATE slot SET water=30000,nxt=40000,rev=rev+1 WHERE rev=7 AND water<30000`，初值 (0,10000,7) 以 0 代替实验下界。仅变更 1 行者同事务插入 s.w.30000，8 进程共 1 胜，末值 (30000,40000,8)。真实 07 用 null 表示未消费。该实验仅验证并发条件，不模拟 Cron 投递。

- M、A、当前 NetWasm N 运行独立主包和已安装的持久组合。C 通过真实 Worker 与 DO 对照同一输入。保留每次触发的三元组、操作次数、失败位置、重启前后行与作用域计数。应用层复用 `dotnet kx test-slice jobs`，只追加 Scheduler 和 Scheduler.Execution，以 Health 的单步读取验证安装、重启和重复唤醒，不解析分区声明。禁用调度桥后手工作业仍运行。缺真实目标不能用端口结果代签。回退先禁用未来槽、等在途实例处理完毕，保留 07、旧定义与高水位，回到能双读的构建再启用。
- 本地复查使用 JDK 25，取下表固定 Spring 源树的 CronExpressionTests，使用 spring-context 7.1.1 与 JUnit Console 运行 66 项全过。Spring 使用六段，前置秒 0 仅供可比子集的参考计算。另以 SQLite 3.55.0 在同一初始版本交换扫描和 Retry 两个事务的顺序，两次均只有一个 Ready。该实验验证参考行为与 CAS 条件，Kx 的单独包、生成器和宿主仍需按上述用例验收。

- 本地用 .NET SDK 11.0.101 的 Roslyn 按 C# 14 将文档签名分别编为独立引用夹具，方法体仅占位。Core+Scheduler 的 Probe 与单次调用编译通过，持久协议另在 Core、Scheduler、Execution、Reliability 上独立编译。未安装两种桥的手工作业编译通过。此项只证明签名隔离。

## 上游行为与实施映射

Temporal Server 固定在 `3d5633b060526deb3c357ed5158a7518b1004c45`，[MIT 许可](https://github.com/temporalio/temporal/blob/3d5633b060526deb3c357ed5158a7518b1004c45/LICENSE#L1-L23) 列明 Temporal 和 Uber 的版权及副本声明要求。仅对照行为与测试，不引入服务端、SDK 或 Go 依赖。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [ScheduledAnnotationBeanPostProcessor.java · processScheduledTask](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-context/src/main/java/org/springframework/scheduling/annotation/ScheduledAnnotationBeanPostProcessor.java#L392) | [ScheduledAnnotationBeanPostProcessorTests.java · fixedRateTask](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-context/src/test/java/org/springframework/scheduling/annotation/ScheduledAnnotationBeanPostProcessorTests.java#L117) | 只保留周期声明的互斥校验。按显式标记选择本地或持久入口。 | SC01 同一项仅归一张表。 |
| 2 | [CronExpression.parse](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-context/src/main/java/org/springframework/scheduling/support/CronExpression.java#L165-L183) | [isValidExpression](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-context/src/test/java/org/springframework/scheduling/support/CronExpressionTests.java#L46-L54) | 保留位集与输入校验，收窄为无秒的 UTC 五段。 | SC02 秒字段与非法范围均拒绝。 |
| 3 | [CronExpression.next](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-context/src/main/java/org/springframework/scheduling/support/CronExpression.java#L229-L250) | [leapYearSpecificDate](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-context/src/test/java/org/springframework/scheduling/support/CronExpressionTests.java#L412-L423) | 分离首次含界与后继排他，空日期不可编译。 | SC02 核对闰日的两个后继。 |
| 4 | [CronTriggerImpl.java · updateAfterMisfire](https://github.com/quartz-scheduler/quartz/blob/25e4884408db5b862a86e202f0a526abb0f696aa/quartz/src/main/java/org/quartz/impl/triggers/CronTriggerImpl.java#L394) | [TimeBrokerMisfireTest.java · cronTriggerCalculatesNextFireTimeFromSuppliedSchedulingTime](https://github.com/quartz-scheduler/quartz/blob/25e4884408db5b862a86e202f0a526abb0f696aa/quartz/src/test/java/org/quartz/impl/triggers/TimeBrokerMisfireTest.java#L46) | 取宿主给定时刻计算积压策略。Coalesce 取最后逻辑槽，保留事务内的高水位。 | SC03 手动时钟验证三种策略。SC05 重启与 Retry 竞争。 |
| 5 | [ProcessBuffer](https://github.com/temporalio/temporal/blob/3d5633b060526deb3c357ed5158a7518b1004c45/service/worker/scheduler/buffer.go#L57-L92) | [TestProcessBufferAllRunning](https://github.com/temporalio/temporal/blob/3d5633b060526deb3c357ed5158a7518b1004c45/service/worker/scheduler/buffer_test.go#L94-L102) | 存在活跃前任时保留逻辑槽，按持久游标计算积压，无无限缓冲。 | SC06 多来源补扫仍只创建一份。 |
