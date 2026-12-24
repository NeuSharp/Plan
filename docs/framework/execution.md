# Execution · 持久任务实施单

输入为锁定 Design 的 `docs/framework/execution.md`。模块拥有 `src/Kx.Execution/`、`src/Kx.Execution.Cloudflare/`、`src/Kx.Execution.Streaming/` 与对应 `tests/Kx.<包后缀>.Tests/`。三个输出独立消费。[调度](scheduler.md) 与 [分区](batch.md) 分别独立交付。作业扩展协议、步骤登记、存储转换可并行，均先使用可控时钟与已锁定的原子接口。

## M1 合同与负例

- EX30、EX31、EX32 在 `Contracts.cs` 冻结 JobLease.HeartbeatAsync、JobHeartbeat、JobHeartbeatReader、HistoryPage、JobHistory、JobRequestCodec 和 JobStartHandler。先手录原 01、03、04、06、09、0b、0c 与新增 0d 向量、状态机和错号清单。原 IJobScheduler、IJobStore、IJobWorker 与 StepInput 形状不动，去掉所有云桥、Scheduler、Batch 与 Streaming 后仍能声明这七项。

- EX29 先建只含 Verify 的独立应用。在 `AtomicExtensions.cs` 固定 JobWire、IJobSource、IJobLauncher、WritePermit、StepWrites 与 IStagedStep。裸 JobRuntime 的依赖与生成源码均不得出现 Scheduler、Batch、Integration、Streaming 或云库，普通启动与延时 Wait 零读 07/08。只装一个桥时不能出现另一个桥的类型。EX04、EX17、EX21、EX23 的实现归 Scheduler，EX06、EX24..EX26 及 EX28 进度部分归 Batch。下列对应编号是相同组合输入的回归，不在 Execution 重写算法。EX22、EX27 及桥间原子接口由 Execution 维护跨包夹具，功能包本身不依赖夹具。

- `Contracts.cs` 和 `StateCodec.cs` 先写独立消费者和固定编码向量。EX01 载荷与检查点 32768 字节通过，32769 失败且零写入。ordinal 缺号和重复、补偿递归、非法签名分别在 `src/Kx.Generators/Features/Execution/` 和配套测试中固定 001..003。改步骤版本不得改变其他注册文件。
- EX02 预置 job J、version=1、步骤 A/B，A 已完成、B 检查点 schema=2/data=0x19。恢复后仅 B 被调用，Prior 保持，上一轮作用域已释放。重用 J 不同输入冲突，另一授权租户可用 J。

- EX22 在 `JobDeclarationTests.cs` 先手列 Verify 与手写 StepBinding 的公开形状和预期。M2 编译验证只发一份表、缺序号与递归补偿分别报 001、002。完整组合输入留给 E19。F36 只取定时方法分支，F37 只取分块分支。

## M2 主实现

- EX30 在 `JobLease.cs`、`JobHeartbeatReader.cs` 写独立观测页。`HeartbeatTests.cs` 用已确认抢占的真实 JobLease，修订 3、Fence=1、截止 30000，5000 首报得 `010d00000000000000030000000000000001010000000000001388`，Job、槽、04、03、截止不变。换读者取得独立报告。测试序号 0、2 起步、重复、重入、5、异租户、超期、仅替换槽、暂停或取消胜出、伪造未来心跳和读中变更。未知提交查回无证据则步骤即使吞错也零回写，租约到期从旧 Prior 恢复，不读取旧报告当进度。用禁用版本和窗口校验的测试分支实际覆盖新持有人的报告，断言必须抓到该覆盖。
- EX31 在 `JobHistory.cs` 与 `HistoryTests.cs` 固定 A、B、C 提交，按 2 条翻页，第一页后追加事件，上界不动，新轮才交后缀。删 2、重复 3、调换中间两号、换 Job、破坏 Data、撤权均无部分交付。A、B 已 Advance，C 返回 Compensate，undoB 等待支付回执时杀进程。Accepted/null、正确 Signal 重投、反向提交后杀进程、undoA 失败各设断点，依次断言不推进、一次恢复、跳过已补偿 B、NeedsReview。重读所有页后步骤调用、发送和写入均增量 0。负控以最后事件重建执行触发重复发送，测试必须检测到。
- EX32 在 `JobStartHandler.cs`、`JobRequestCodec.cs` 按公开 MessageTable 做最小消费者。`JobStartTests.cs` 输入同帧、不同 receipt、异 Due、错号、错前缀、截断和缺定义，分别核对初始 09、同一 09、conflict、malformed、malformed、malformed、Retry(5)。在同租户工作分区按 JobWire 原帧核验 execution.start 和 09 初始视图，异 Due 冲突，未知或查空不作停机证据。handler 只提交启动，Tick 和 Relay 次数均为 0。用四个已占用的槽验证第 5 个不抢占，撤掉普通作业的全部可选叶包仍通过。

1. `JobRepository.cs`、`Lease.cs` 实现 CAS 与事件原子写。EX03 在抢占后、步骤完成前、写入检查点时、提交成功但确认前四处崩溃。强读断言只有最后一处能看到新进度，未知结果先查操作记录。F19 固定 fence=4 的执行者超时，5 号持有人提交偏移 100，4 号随后写 90 必须冲突，重启跳过前 100，事件号连续且不重复。
2. `Tick.cs` 只接 IJobSource。M2 用受控端口验证到期与槽控制，不依赖 Scheduler。后述调度行为由 F36 以真实 UtcSchedule 复验。EX04 输入 `0 0 29 2 *` 从 2025-03-01 起首槽 2028-02-29 00:00 UTC；`0 0 31 2 *`、秒字段和带时区声明均拒绝。每 10 秒槽 10/20/30，时钟=35，Skip 下个 40、Coalesce 创建 30、CatchUp 首先创建 10，活跃任务阻止 20。两个扫描者同时推进只能创建 1 次。
3. `StepRunner.cs`、`Recovery.cs` 实现操作表核对、取消、等待和反向游标。EX05 以 Pause、Cancel 竞争同 Revision，只能一个成功；旧持有者写回失败。A/B 完成后触发补偿，按 B、A 顺序，崩溃在 B 提交之后只恢复 A。无授权恢复零副作用；外部回执不明禁止直接 Retry。
4. 用受控 IStagedStep 准备 EX06 的预期，F37 才用 Batch.Execution 的 `ChunkStep.cs` 复验，201 条分两区分别为 [0,100)、[100,201)，第二区第一批确认后崩溃，仅继续第 200 项。分别计 10 个和 11 个坏项核对跳过与停止。EX07 移除定义版本或换检查点 Schema 后只能暂停，恢复原处理器再继续。已完成分区和隔离数据不得重发。

- EX23 在 F36 的 `ScheduleInstallTests.cs` 固定 effectiveUnixMs=60001、EveryMs=60000，首槽 120000。两安装者并发仅一次创建，两个 Tick 只生一个 `s.watch.120000`。禁用后冷启动不复活，换模板报 conflict，授权并携当前 revision 才能替换。断开唤醒能力时拒绝就绪。手动时钟推进至 300000 时验证在途排他和 Coalesce。
- EX24 在 F37 的 `ChunkAdapterTests.cs` 以 101 条、50 条一页执行示例。读取范围依次 [0,50)、[50,100)、[100,101)，writer 共 3 次。检查每页范围、原偏移、业务 Cell、类别 08、事件与新版本。空分区 reader 和 writer 均 0 次。返回短页或版本变化不推进。最后一页到 finish 后 IBatchProgress 仍为 101。

## M3 集成故障

- `tests/Kx.Execution.Cloudflare.Tests/ColdStartTests.cs` 在 M3 只装该叶包，以已冻结 IJobWorker 和 ICfAlarm 脚本化重启、设置失败与过早通知。`tests/Kx.Execution.Streaming.Tests/HistoryResumeTests.cs` 单独验证断线不取消、游标绑定，旧页重放不执行步骤。EX30、EX31 的存储故障先在原子端口控制时序，真实存储联验留 F19。

- EX29 先在 `SourceTests.cs` 使用受控 source 与不解释内容的 07 样本。无 source 的周期 Retry 拒绝，过期 launcher、跨租户、保留前缀普通启动、换键、旧前任和不匹配 Due 均零新作业。再于 `StagingTests.cs` 测漏授权、非法区、缺失 Progress、与 State 不同、重复取、域释放失败和在 CAS 前更换 Slot，零新增业务页和偏移。真实桥各自在所属 F36、F37 复验，逐一拔除的组合验证归 E19。

- EX08 组合 Messaging 与 Relay，分别丢启动响应、重复回执、重复携不同载荷、入队确认后尚无业务结果。期望同一 Job、同一回复、冲突、继续等待。时钟设为 1000，首次等待 Due=31000。30999 不查，31000 的已入队无回复（Response=null）仅续到 61000，零步骤租约，零新增发送。暂停后 61000 让核对与有效 Signal 竞争，双顺序均为 Paused、pausedFrom=Ready、waitKey 与 Due 清空、已保存原回复。重启再 Resume 只推进一次。另一路给 NeedsReview，确认不重发且暂停标记保留。断开 Streaming 后任务继续，重新订阅 Sequence 归 1、Number 接续，错误租户和过期 Cursor 拒绝。
- EX11 以 Harness 的单步 Wait→Complete 为例，手动停在提交前、提交后、唤醒后与终态。ReadCheckpointAsync 必须依次返回 null、Wait 的快照、同一已提交快照、终态快照。篡改调用者持有的 Data 后回读无变化；撤销主体权限后必须拒绝读取。JobEvent 不得包含工具载荷。
- EX09 在 M3 单装云桥，用公开 JobAlarm 和原生端口替身，禁止测试自写扫描。F19 用 workerd，E19 再用受控云 DO。一次设置 30/10/20 秒任务，验证单闹钟依次服务；模拟提交后设闹钟前崩溃，用新域 CronAsync 恢复。逐笔调用 RefreshAsync，首次漏设、刷新中插入更早到期、末项完成三组分别断言补设、重读改早、Delete。无 source 零读 07。AlarmAsync 与 CronAsync 重叠仍只推进一轮到期工作。注入迟到唤醒与重复队列，任务不重复推进。分别记录输出门故障、资源耗尽、用户异常的重试证据，无法真实触发的项目单列模拟来源。Workflow 创建响应丢失时先查询同 ID，禁止启动新 ID。
- EX10 100 个任务同一租户并发，4 个槽同时占用后无第 5 个未过期租约，切到第二租户不受阻。低优先级等待 9 分钟后与新到最高优先级同优先，先运行较早到期者。

### 二进制与升级矩阵

- EX12 在 `tests/Kx.Execution.Tests/Persistence/` 手录 Design 的 Request、Checkpoint、Step、Event、Slot 字节。每个样本双向逐字节比对，再对每个切点截断、追加 00、交换类别、长度前缀改成 ffffffff、非法 UTF-8 和可空标签 02。预期零新 job、零大缓冲分配、零外部调用。把错误码 null 改为长度 0 的显式字符串，必须拒绝空码。未知头与损坏载荷分别断言 incompatible、corrupt。
- EX13 构造 128 步，先完成第 1、8、9 步，前两字节应为 81 01；第 128 步对应最后一字节 80。测试补偿集合超出完成集合、悬空快照引用、跨 Job 引用、Cell.Version 落后于指针、已取消任务还有租约，全部停止推进。读取 A 的检查点同时写 B 的进度，使用已读取的引用获得完整 A 快照，不能混合 A 的 Schema 与 B 的 Data。
- EX14 覆盖 v1 写→双读旧写→双读新写→回退双读。测试专用 v2 外壳在 v1 尾部追加固定 00 并改版本为 02，存储中同时保留旧步骤与新作业。旧程序处理 v2 必须零写且保留原值，双读程序复用原先的 Signal 去重结果。此 v2 只作试验夹具。故意让分区偏移比区间大 1 或失败数与跳过表不符，验证零新批次。

### 停机与控制面交错

- EX15 `ControlTests.cs` 定时 Wait(7000)，5000 暂停，断电后 6000 Resume。暂停时只有 pausedDue=7000，恢复后 6999 不执行、7000 正好一次。换成 8000 恢复则立即有资格。无效 Wait 同时带时间与意图，断言 Failed、invalid_result、旧快照不变、Outbox 增量 0。让第 5 次抢占后强停，租约到期后确认无第 6 次调用。
- EX16 `SignalTests.cs` 按键 k 先写取消待核对，Relay 先 NeedsReview 后 Accepted/null，冷启后 ReadStatusAsync 必须从同一修订投影 CancelPending=true 且步骤零调用，结算后为 false。核准 Signal(k,ff) 后 Cancelled，重复返回同一历史视图，无新事件；Signal(k,00) 冲突。未取消目标改用已登记允许空字节的最终回复，Ready 的 Payload 长度为 0。检查 Dead 与 missing_effect 均无自动补投。
- EX17 `ScheduleTests.cs` 预置 9 个定义，首 8 个 nextSlot=10000 且前任仍 Running，末个 11000，当前时刻 12000。第一轮只把 8 个检查时间推至 13000，所有 nextSlot 不动。重启立即扫描仍能创建第 9 个。前 8 个结束后再按 EX04 核验原逻辑槽，禁用重启不得重复高水位。类别 06、07 各测新增可空时间戳的 00、01+八字节、截断和状态不匹配，拒绝遗漏标签。

### F19 · 租约、授权与并发恢复

- EX18 `LeaseTests.cs` 设 Job=8、Slot 2 版本 6、fence=4、until=30000。19000 步骤返回，延迟到存储实际判钟 29999、30000、30001，均无继任者。仅首例可见新偏移和一条意图，超时两例 Conflict，Job、Slot、偏移、事件和意图均不变，之后抢占得到 5。首例在截止后用同 Operation 仍返回 Duplicate。对照撤租、只换槽、无存储时钟，旧 Lease.Require 的独立写同样失败。M3 用可控端口，F19 重放真实桥。
- EX19 `DefinitionTests.cs` 两库分别登记 x/v1 的 a→b 和 a→c，a 在 Revision=3 提交 Advance 后卸下定义并重启。两库均写 Revision=4、Paused/execution.incompatible，事件及视图分别指 b、c，最后快照仍为 a，零调用。恢复各自原版并 Resume 只调用对应第二步一次，Prior=null，Payload=a.Data。再以反向游标和内层处理器缺失复测，后者抵回 Attempt，输入不变。对 0b、0c 做 EX12 截断、错误版本与跨 Job 引用负例。
- EX20 `SignalTests.cs` 独立库让同一 k 分别绑定 alpha 和 beta，仅 alpha 允许空。1000 Wait 后重启，31000 Accepted/null 均续到 61000，改为空数组则仅 alpha Ready，beta 为 NeedsReview。错误来源首次和历史重投均无新事件，正确重投取原视图。以 reliability.needs_review 转入核对，确认接单后 ReconcileAsync 回 Waiting，原键及快照不变，零步骤。重复、暂停和取消分别断言无新事件、只恢复 pausedFrom、保留 cancelPending。
- EX21 `ScheduleTests.cs` 同时读到 s.x.10000 Failed 和 nextSlot=20000。时钟 20000，Retry 先提交时扫描重读后旧 Job Ready，nextSlot 不动，检查时间 21000。扫描先提交时 activeJobId=s.x.20000，旧 Job 仍 Failed，迟到 Retry 报 execution.invalid_state，无新增事件。两种重启后可运行实例至多一个。

- EX25 在页 2 的读取后、业务 Put 后但提交前、提交后回执前分别杀进程。重开时确认业务输出行数依次 1、1、2，恢复起点分别 50、50、100。把旧 fence 结果延至新页完成后再返回，进度和页内容不回退。故意先提交输出再存进度的负控须发现孤页。
- EX26 在 `BatchProgressTests.cs` 首批跳过 10 条，次批出现第 11 条，该页无输出和新偏移。全跳过的 5 条页 writer 为 0，Next 增 5、Failed 增 5。跨租户读取拒绝。另跑远程 Wait，先投 Accepted/null 再投可信业务回执，只后者允许偏移改变。

### EX28 · 运行中作业的只读查询

M1 在 `JobMonitorTests.cs` 预置同一批次 load.1=Running、load.2=Paused、load.3=Completed。M2 主包 JobMonitor.cs 按签名实现。M3 查询顺序为 3、1、2，过滤 Running 只见 1，空过滤按原顺序见三条。释放运行中的闸门使 1 完成，再查 Running 为空，先前命令 Pause 仍带旧 Revision，不得改变 Completed，事件新增数 0。另用同分区 32 个有效键重放，恰 32 次 read，Tick、ReadCheckpoint、ReadEvents、提交均为 0。

EX28 在 M2 用分页模型、M3 用真实 JobCatalog 配受控 ICellKeys，F19 用 SqliteJournal 的实际端口。按键 a=Completed、b=其他版、c=Paused、d=NeedsReview 同分区，另一租户也有 c。按定义版本每页限 2，首屏空且 NextId=b，续查只见 c、d 且 NextId=null。无列表权零访问，单项拒绝整页失败。禁用调度后冷启仍能发现 c、d，Tick 和写计数均为 0。E19 只核验目录与停写结果。另在 E17 应用组合中撤下该版本，内部 InspectReadyAsync 只见对应静态检查为 Down，恢复同版后才能通过。只扫到期索引的负控会漏掉无 Due 的 c。

EX28 的进度用例只由 Batch.Execution 的 BatchMonitor 在 F37 复验，取 Load 第一页已提交 Next=50 的样本。强读同版视图两次，中间读取一次分区得到 50。在进度读取后推进第二页再读末视图，只报 execution.stale，不展示旧偏移。显式刷新再得到新修订和 100。无第一页进度的合法运行返回 Progress=null。移除末次强读，观察混合修订的负控必须失败。

M4 先运行 `dotnet kx test-slice jobs`。第 2 项拒绝时第 3 项读取次数为 0、无部分列表。空集合、重复键、末项非法、33 项均零读取。另将实现错误替换为只查 DueAsync，未到期的 Running 和暂停项会丢失，正例必须失败。关闭再打开宿主，重查原三个键，仍无重启副作用。

## M4 发布验收

- EX30、EX31、EX32 每个项目分别按发布闭包复跑。回退先停新启动、管理命令、心跳和唤醒，核清未决操作，保留所有旧作业版本、操作键、检查点、反向位、事件和 0d。旧构建必须能忽略独立观测区且不可将它当恢复输入。原运行时未识别的活跃定义仍走版本门。移除用户代码的调用权限后复扫，零步骤、零新外调。
- F19 先满足各项目 M4，再显式合装 Messaging 与其云桥、Reliability 及真实存储、Execution 与其云桥、Resilience 和已验证宿主。EX32 在同一租户同一分区向两个冷 Worker 投相同完整帧，注入提交后、刷新前崩溃，Alarm 重复且延后。Cron 独立域补扫后只有一个 Job、一个首事件、一次有效抢占。领取后断开 Worker A，B 提前 1ms 不得抢、等于截止才取得新 Fence，A 迟到写零行。不同分区各自四槽，不以实例数推断总并发。撤掉 Cron 且吞全部 Alarm 的负控必须留下已提交未推进作业。另将私有对象线路换到未授权分区、截断回执、变更源、丢失输出门、撤销 do.route 权限，均不得结算 Ack。检查同一对象只绑定一个持久账本。F40 跑上层扇出时以已验证路由发送 64 位小写十六进制 JobId，控制者另读终态，不以 09 或 Ack 推进汇合。F19 本身不装上层控制器。
- 本机参考实验在下表 Temporal Server 固定提交、Go 1.27.4 运行 `go test -count=1 ./service/frontend -run 'TestWorkflowHandlerSuite/TestVerifyHistoryIsComplete$'` 和 `go test -count=1 ./service/history/api -run 'TestResolveWorkflowIDReusePolicyMinimalInterval$'` 均通过。心跳集成样例仅做源码核验。Python 3.15.3、SQLite 3.55.0 以 (rev,fence,until_ms)=(3,1,30000) 做 `INSERT OR REPLACE INTO pulse SELECT name,? FROM jobs WHERE name='J' AND rev=3 AND fence=1 AND until_ms>?`，时刻 5000、30000、换成 (4,2,60000) 后旧持有人 29999 和去掉三项守卫依次写 1、0、0、1 行。事件 1/3/4 的 count 与 max 不同，检出缺页。只验证局部守卫和上游行为，真实 Slot、Job、事务提交门与 C 的断点仍须联验。

- SDK 11.0.101 的 Roslyn 以 C# 14 和 net11.0 参考程序集分别编译新增的 Messaging、Reliability、Execution 签名夹具，串联发送、Drain 和 JobStartHandler 三个示例。以最小既有接口声明和占位方法体通过编译，移除对 Messaging 的直接引用后执行入口报 CS0234、CS0246。仅验证签名与示例，产品行为仍待实测。

独立安装主包及两种适配包，在 NativeAOT、当前 NetWasm（N） 分轨运行 1/64/10000 个作业的直写对照。记录 Tick 的读取、CAS 冲突、事件字节、每千作业存储与调用量、p99、恢复时间、CPU、峰值内存、压缩体积。每次 Tick 至多推进 32 个步骤，扫描任务≤64、调度定义≤8，完成后无租约泄漏和遗留作用域。复验已部署旧定义在新包上的恢复与降版暂停。

- EX27 在 `dotnet kx test-slice jobs` 的原始模板只运行 Verify，手动启动、Tick、查询、重启后重复启动，三种作业端口复用同一个 JobRuntime。无 Scheduler、Batch 或任一可选桥。F19 内部的调度、页提交与进度编号使用受控 IJobSource、IStagedStep 和读口夹具验证版本、事务和租约，零读可选实现。F36、F37 各自只实例化本域桥，不互为发布前置。

## E19 · 双桥联调

仅在场景驱动中装配以下完整样例，输入为 F36、F37 已验证的各自实现与 F19 的作业端口，独立模块测试不引用此场景工程。模板依赖追加至 `tests/jobs/Slice.csproj` 的独立场景副本，禁止写回最小 jobs 模板。

- EX22 在 `JobDeclarationTests.cs` 编译 [Probe](scheduler.md)（此夹具名 Health，注入 IJobStore 并在 Observe 中 await GetAsync("load.7",context)）、[Load、Bins、Pages](batch.md)，附加 `[assembly: Kx.Scheduler.Execution.DurableSchedules]`，对照手写两份定义和一份 Schedule。每份 JobTable 同时包含旧式 StepBinding，打乱文件次序不改输出。缺首步、递归补偿、双时间源、Size=101、Processor 输出类型错误依次报 001、002、003、003、003。声明路径不生成第二个 IJobWorker。额外编译只导出 Jobs、Schedules、Progress、Worker 和 Relay 的 App，验证 JobTable.Create 的解析委托按类型稳定去重，具体类之后追加 store、clock，步骤未导出仍可执行。安装时 Health、Bins 与 Pages 构造次数为零，移除受信开域工厂应在构图阶段报 KXDI001。

- EX27 执行 `dotnet kx test-slice jobs`。在 `tests/jobs/Slice.csproj` 仅换最外层资源，在基础一步作业之外，显式引用 Scheduler、Scheduler.Execution、Batch、Batch.Execution，加载 EX22 的 Health 和 Load 扩展，按 App.StartAsync、授权后 OpenScope、JobTable.InstallAsync、App.Jobs(scope).StartAsync、App.Worker(tick).TickAsync、App.Relay(send).PumpAsync、App.Progress(scope) 走全程。安装、扫描、发送各自注入事件资源。断言同域 Jobs、Schedules、Progress、Worker 返回同一个 JobServices，Relay 独立，作业端口只委托同一 JobRuntime，重新授权的步骤域另建实例，扫描前零步骤构造，101 项按三页及 finish 四轮推进。关闭宿主后重开同库，重复 start 不新增行。记录定义和步版本、调度游标、读写次数、作用域释放次数，逐项核对没有重复应用或多余常驻定时器。

先重复投 watch 槽只建一个 Health 实例，去掉手启仅有查询，无 load.7、无输出。重复手动启动 load.7 只建一个 Load，与 watch 相互独立。

另开 E19 库，保留 Load 定义，直接经 `App.Schedules(install).PutScheduleAsync(new Schedule("load", Batch.Request("load","load",1,"s7",101,dueUnixMs:10000),null,10000,Misfire.CatchUp),0,install.Context)` 安装；不走空载荷的 Scheduled 方法，也不手启。重复送达 10000 只建 s.load.10000。第二页提交前强停，换租约后延迟交回第一持有人的结果，应仍只有 50 条有效，过期持有人零推进、未闭组零输出。重开继续至 101 条唯一结果、完成组只发布一次。再取下一未消费槽 20000（恢复时可已积压），在 s.load.20000 已创建时按当前 revision 禁用将来槽，完成 s.load.20000，重投首槽。两个 08 的 JobId、页范围和业务键各带自己的槽号，分别 50/50/1 和一次 finish，互不覆盖。分组输出另用 F20 的两片同组输入核对，纯页 writer 不自带发布。分别撤掉调度桥保留显式 Load，再撤掉分块桥保留 Health，两个应用都必须独立编译并按各自语义运行。

## 文档校验

在 Plan 仓运行 `python3 eng/ci/schedule.py --module execution` 查阅模块依赖与派发状态。产品测试按阶段保留用例 ID、宿主、上游快照、输入、期望、实际、计数与失败原始证据。文档检查不能替代宿主验收。

## 上游行为与实施映射

Temporal Server 固定在 `3d5633b060526deb3c357ed5158a7518b1004c45`，[MIT 许可](https://github.com/temporalio/temporal/blob/3d5633b060526deb3c357ed5158a7518b1004c45/LICENSE#L1-L23) 列明 Temporal 和 Uber 的版权及副本声明要求。仅对照行为与测试，不引入服务端、SDK 或 Go 依赖。

唯一主参照为 Spring Batch 6.1.1，锁定 main 提交 `c6d67d9c8cf287f4f86932c6593f58d29c0b41f6` 的 [SimpleStepHandler.java · handleStep](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-core/src/main/java/org/springframework/batch/core/job/SimpleStepHandler.java#L79) 和 [SimpleStepHandlerTests.java · testRestartCopiesPreviousExecutionContext](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-core/src/test/java/org/springframework/batch/core/job/SimpleStepHandlerTests.java#L114)。采用恢复上次已提交步骤上下文的规则，去掉运行时扫描和跨网络持有的事务。Quartz 和 workerd 分别补充调度时钟与单闹钟的宿主边界，二者不定义作业模型。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [MapJobRegistry.java · register](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-core/src/main/java/org/springframework/batch/core/configuration/support/MapJobRegistry.java#L67) | [MapJobRegistryTests.java · testRealDuplicateConfiguration](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-core/src/test/java/org/springframework/batch/core/configuration/support/MapJobRegistryTests.java#L42) | `JobTable` 将按名称注册改为定义、版本、步骤序号静态查重，拒绝递归补偿。 | EX01 重复、非法补偿和错误签名分别触发对应诊断，非法输入零写入。 |
| 2 | [DefaultExecutionContextSerializer.java · deserialize](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-core/src/main/java/org/springframework/batch/core/repository/dao/DefaultExecutionContextSerializer.java#L103) | [DefaultExecutionContextSerializerTests.java · deserializeRejectsClassOutsideDefaultAllowList](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-core/src/test/java/org/springframework/batch/core/repository/dao/DefaultExecutionContextSerializerTests.java#L41) | `StateCodec.cs` 只读固定类别和显式 schema，拒绝对象图反序列化，升级先双读。 | EX12 五个向量精确往返，EX14 旧程序遇未知外壳零写入。 |
| 3 | [SimpleJobRepository.java · createJobExecution](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-core/src/main/java/org/springframework/batch/core/repository/support/SimpleJobRepository.java#L96) | [JobRepositoryIntegrationTests.java · testFindRunningJobExecutions](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-core/src/test/java/org/springframework/batch/core/repository/JobRepositoryIntegrationTests.java#L41) | `JobRepository.cs` 以租户和稳定 JobId 查重，`Lease.cs` 另用持久槽与 fence 限制执行权，终态释放全部槽。 | EX02 异输入同 ID 冲突，EX10 同租户不出现第 5 个未过期槽，全部完成后运行中计数为 0。 |
| 4 | [TaskletStep.java · doInTransaction](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-core/src/main/java/org/springframework/batch/core/step/tasklet/TaskletStep.java#L393) | [TaskletStepExceptionTests.java · testCommitError](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-core/src/test/java/org/springframework/batch/core/step/item/TaskletStepExceptionTests.java#L206) | `StepRunner.cs` 在单次提交中写进度、事件、检查点与意图，租约冲突直接放弃本次结果。 | EX03、EX18 前三个故障点无新进度，F19 栅栏 4 不能覆盖栅栏 5 的偏移 100。 |
| 5 | [SimpleStepHandler.java · handleStep](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-core/src/main/java/org/springframework/batch/core/job/SimpleStepHandler.java#L79) | [SimpleStepHandlerTests.java · testRestartCopiesPreviousExecutionContext](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-core/src/test/java/org/springframework/batch/core/job/SimpleStepHandlerTests.java#L114) | `Recovery.cs` 和 IJobStore.ReadCheckpointAsync 按不可变引用读快照，区分最后结果与当前 Prior。 | EX02 只调用 B，EX11 未提交时读 null，EX13 悬空引用停止推进。 |
| 6 | [SimpleJobOperator.java · restart](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-core/src/main/java/org/springframework/batch/core/launch/support/SimpleJobOperator.java#L225) | [JobOperatorFunctionalTests.java · testStartStopResumeJob](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-samples/src/test/java/org/springframework/batch/samples/restart/stop/JobOperatorFunctionalTests.java#L46) | `IJobScheduler.ChangeAsync` 以版本竞争替代无条件恢复，强制复核权限和反向补偿游标。 | EX05 只有一个命令成功，重启后只补偿 A，EX07、EX19 缺版本暂停且保留原游标。 |
| 7 | [PartitionStep.java · withCompletedPartitions](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-core/src/main/java/org/springframework/batch/core/partition/PartitionStep.java#L150) | [PartitionStepTests.java · testRestartWhenSomePartitionsAlreadyCompleted](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-core/src/test/java/org/springframework/batch/core/partition/PartitionStepTests.java#L278) | `ChunkStep.cs` 保留已完成区间，父任务按分区次序汇合，持久跟踪失败项与偏移。 | EX06 第二区恢复仅处理第 200 项，第 11 个坏项停止。 |
| 8 | [CronTriggerImpl.java · updateAfterMisfire](https://github.com/quartz-scheduler/quartz/blob/25e4884408db5b862a86e202f0a526abb0f696aa/quartz/src/main/java/org/quartz/impl/triggers/CronTriggerImpl.java#L394) | [TimeBrokerMisfireTest.java · cronTriggerCalculatesNextFireTimeFromSuppliedSchedulingTime](https://github.com/quartz-scheduler/quartz/blob/25e4884408db5b862a86e202f0a526abb0f696aa/quartz/src/test/java/org/quartz/impl/triggers/TimeBrokerMisfireTest.java#L46) | `UtcSchedule.cs` 采用显式时钟，限定 UTC 五段语法，分别处理跳过、合并与追赶。 | EX21 重试与新槽互斥。EX04 35 秒观察点依次得到 40、30、10，重复扫描只建一项。 |
| 9 | [actor-state.c++ · setAlarm](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/actor-state.c%2B%2B#L470) | [actor-alarms-test.js · alarm](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/tests/actor-alarms-test.js#L52) | `Tick.cs` 的云适配只维护最早到期，Cron 补偿闹钟丢失，Workflow 未确认先核对原实例。 | EX09 先服务 10 再到 20、30，重复唤醒零重复推进。 |
| 10 | [SimpleJobRepository.java · updateExecutionContext](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-core/src/main/java/org/springframework/batch/core/repository/support/SimpleJobRepository.java#L192) | [TaskletStepExceptionTests.java · testRepositoryErrorOnExecutionContextInTransaction](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-core/src/test/java/org/springframework/batch/core/step/item/TaskletStepExceptionTests.java#L301) | `SignalAsync` 使用独立操作键，`ReadEventsAsync` 按已提交高水位投影；订阅断连不触发步骤取消。 | EX08、EX20 重复信号返回首次结果，重连 Sequence 从 1 开始且 Number 接续。 |
| 11 | [ScheduledAnnotationBeanPostProcessor.java · processScheduledTask](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-context/src/main/java/org/springframework/scheduling/annotation/ScheduledAnnotationBeanPostProcessor.java#L392) | [ScheduledAnnotationBeanPostProcessorTests.java · fixedRateTask](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-context/src/test/java/org/springframework/scheduling/annotation/ScheduledAnnotationBeanPostProcessorTests.java#L117) | JobTable 将周期编译为单份持久 Schedule，安装用版本保护。 | EX23 冷启动不重置高水位。 |
| 12 | [ChunkOrientedStep.java · doRead](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-core/src/main/java/org/springframework/batch/core/step/item/ChunkOrientedStep.java#L913) | [ChunkOrientedStepTests.java · testReadNoMoreThanAvailableItemsInSequentialMode](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-core/src/test/java/org/springframework/batch/core/step/item/ChunkOrientedStepTests.java#L199) | ChunkAdapter 按已知长度限制最后一次读取，不额外向前试读。 | EX24 第三页只请求 1 项。 |
| 13 | [ChunkOrientedStep.java · doWrite](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-core/src/main/java/org/springframework/batch/core/step/item/ChunkOrientedStep.java#L1133) | [ChunkOrientedStepTests.java · testItemStreamUpdateStillOccursWhenChunkRollsBack_bugReproduction](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-core/src/test/java/org/springframework/batch/core/step/item/ChunkOrientedStepTests.java#L424) | 页输出与检查点同一次 CAS，按断言要求回滚不发布新位置。 | EX25 提交前中断仍从 50 开始。 |
| 14 | [SimpleJobExplorer.findRunningJobExecutions](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-core/src/main/java/org/springframework/batch/core/repository/explore/support/SimpleJobExplorer.java#L205-L216) | [testFindRunningJobExecutions](https://github.com/spring-projects/spring-batch/blob/c6d67d9c8cf287f4f86932c6593f58d29c0b41f6/spring-batch-core/src/test/java/org/springframework/batch/core/repository/JobRepositoryIntegrationTests.java#L41-L52) | 保留 Spring Batch 查询与控制分离，限制为本分区给定的一批作业。 | EX28 已完成作业不计为运行中，旧版本操作不生效。 |
| 15 | [RecordActivityTaskHeartbeat](https://github.com/temporalio/temporal/blob/3d5633b060526deb3c357ed5158a7518b1004c45/service/history/api/recordactivitytaskheartbeat/api.go#L73-L87) | [TestActivityHeartbeatDetailsDuringRetry](https://github.com/temporalio/temporal/blob/3d5633b060526deb3c357ed5158a7518b1004c45/tests/activity_test.go#L1214-L1238) | 核对本次身份与存活。Kx 只保存观测序号，心跳不能续期或替代检查点。 | EX30 旧持有人零写入。 |
| 16 | [VerifyHistoryIsComplete](https://github.com/temporalio/temporal/blob/3d5633b060526deb3c357ed5158a7518b1004c45/service/history/api/get_history_util.go#L457-L514) | [TestVerifyHistoryIsComplete](https://github.com/temporalio/temporal/blob/3d5633b060526deb3c357ed5158a7518b1004c45/service/frontend/workflow_handler_test.go#L2812-L2868) | 按上界读取持久历史，另逐条验证页内编号，禁止由事件重建执行。 | EX31 缺号整页失败。 |
| 17 | [ResolveWorkflowIDReusePolicy](https://github.com/temporalio/temporal/blob/3d5633b060526deb3c357ed5158a7518b1004c45/service/history/api/workflow_id_dedup.go#L233-L273) | [TestResolveWorkflowIDReusePolicyMinimalInterval](https://github.com/temporalio/temporal/blob/3d5633b060526deb3c357ed5158a7518b1004c45/service/history/api/workflow_id_dedup_test.go#L122-L148) | 上游可按策略允许复用，Kx 保留稳定键与首次提交证据。 | EX32 多 Worker 同请求只启动一次。 |

第 1/2/8 步并行，3 接 1 与 2，4 接 3，5/6/7/10 可在步骤事务固定后各自推进，9 接 3 与 8。完成前统一重放终态快照、云唤醒和陈旧写入。回退先暂停新调度和抢占，核对未确认操作、租约与外部结果，切回可读取全部活跃定义和检查点的双读构建。任何缺版本实例保持暂停，禁止重新创建 Job 规避恢复检查。
