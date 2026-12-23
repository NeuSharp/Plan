# Testing · 独立测试包和跨模块验证

`python3 eng/ci/schedule.py --module testing` 列出前置与联合用例。此处均为未来产品 TestSpec。每个模块可自己手写测试替身，不等待本包发布。测试包不引入领域依赖。

## M1 契约和可检出的错误

**T09 / T10 测试切片** 在 SliceCase.cs 冻结 Create、Check、Complete 和只读属性。模板消费者位于 tests/<slice>/Slice.csproj。先写空集、未完成、重复断言、忘记等待清理、未知切片和伪造路径的失败样本，逐项要求非零退出。

在 `src/Kx.Testing/` 按类型建立 ManualClock.cs、ScriptedIds.cs、Scenario.cs 和 ScenarioEvents.cs，公开面对应 Design。`tests/Kx.Testing.Tests/` 放以下 T01–T08，`tests/consumers/Kx.Testing.cs` 仅安装该包验证公开入口。额外的宿主驱动和 F 用例归各自模块测试消费者，不进测试包。

* T01 ClockTests 起点 100，读两次不变，Advance(5) 后 UTC=105、elapsed=5，此时用 Core 截止值 105 验证等号触发 core.deadline_exceeded。SetWallTime(90) 后 90/5，Advance(-1) 失败。把墙钟设为 long.MaxValue，再 Advance(1) 抛 OverflowException，仍为 (long.MaxValue,5)。另建 ManualClock(long.MinValue)，Advance(long.MaxValue) 得 (-1,long.MaxValue)，Advance(1) 抛 OverflowException，连续两次读数均保持原值。植入先写 UTC 再检查 elapsed 的变体，读到 (0,long.MaxValue) 必须失败。另给 Resilience 的计时替身检查 UTC 倒退不增加单调剩余预算。
* T02 IdTests 构造自 [a,a,b] 后改原数组，读取仍为 a、a、b，Remaining 3→0，第四次失败。空白项与 null 失败。Scenario 重复键、0 序号、非法点、在 before_send 丢回执、负容量在运行前失败，控制组有合法构造。
* 同批准备变异。Advance 同时回退 elapsed、改成共享 ID 索引、允许两次 Resume 和跳过等待者清理，各须单独令对应测试失败。修复后重放同一输入，避免用产品输出反推期望。

## M2 时序和故障

T09 从空目录分别生成 minimal、web、data、worker、jobs、ai，执行 dotnet kx build 和 dotnet kx test-slice app，再逐个执行模板附带切片。空模板共六次 app 和五次领域切片。另按 Design T09 的领域副本分别验证 MSG18、REL17–REL21、IN23、EX27、AI-15、AI-16 和 HA-15，逐份保留显式包引用、运行键和实际调用数。HA-16 保留独立持久宿主记录。M2 只用冻结声明和夹具验证驱动，候选模板的全套实际执行与变异归 M4 及各领域消费者，缺项不得用空模板成绩代签。核对 Design 的生产链、替换边界和预期调用数。离线切片不能读真实凭据。故意让路由绕过校验、仓储不回滚、消息全批确认、任务重复投递或助手漏 commit，每个变异必须单独失败。领域项目自行持有夹具。

T01/T02 与 Scenario 可并行。T03 ScenarioTests 先放行空计划，再分别验证三种容量。驱动保留每次 ReachAsync 与 WaitForPauseAsync 的任务。对暂停点先注册观察，再启动访问。观察成功后 Resume 一次，重复 Resume 抛 InvalidOperationException。先放开注册屏障，逐个 await 并核对任务，再检查零等待、零注册及 AssertComplete，最后 DisposeAsync。

1. maxVisits=4。设 `db.before_send#2` Pause、`db.after_commit#1` LoseReply、`consumer.read#1` Fail。第一次发送直接放行，第二次暂停时快照的 Order 与 Occurrence 均为 1、2。恢复并等待第二次访问成功。模拟提交成功，第三次访问抛 testing.reply_lost，新读仍见该行。第四次访问抛 testing.failure，两个错误 Retryable=false。旧快照仍长 2，新快照长 4，AssertComplete 成功。
2. 原计划改 maxVisits=3，最低访问数 2+1+1=4，构造即抛 ArgumentException。
3. maxVisits=3，去掉 LoseReply 计划，保留 Pause 和 Fail。前两次同上，提交后仍访问未设脚本的 db.after_commit，正常放行。第四次访问 consumer.read 抛 InvalidOperationException，快照只含 Order 1..3。AssertComplete 抛 InvalidOperationException，仅列 `consumer.read#1`。

以取消先于恢复、恢复先于取消、释放先于恢复各重复 1000 次。每次检查终态、无重复 continuation、等待数与注册数恢复基线。无真实睡眠，不假设线程可用。普通托管宿主再加入两线程竞争，两种获胜顺序均不得留下第二个结果。

### T07 暂停、取消与释放可观测性

* 在 `ScenarioBarrierTests.cs` 分别创建 maxVisits=3 和 4 的场景，计划为 a 第 2 次和 b 第 2 次 Pause。前者构造失败，后者按 a、b、b、a 运行，暂停次序 b2、a2。先为 b2 登记两个观察者，只取消一个，另一个须在 Order=3 后成功。晚到且尚未恢复的第三观察者立即成功。恢复 b2 后再次观察抛 InvalidOperationException。恢复 a2 后超额访问失败，快照仍只到 Order=4。
* 在 `RegistrationTests.cs` 的内部测试接缝暂停在“等待项已入表”和“注册已返回”之间。在此窗口分别执行取消、Resume、Dispose，再允许注册返回。对照顺序互换与并发 1000 轮。仅一个终态，预先取消不留 Visit，已登记后取消保留 Visit。Dispose 并发调用两次后都等到清理完成。对已完成订阅取消令牌，用户回调次数不再变化。测试接缝不进入公共面，不依赖 sleep。

  T03/T07 共用单个 a#1 Pause 和可取消业务令牌。只拦业务注册发布，观察成功后调用两次 Resume，依次返回和抛 InvalidOperationException。屏障未开时 AssertComplete 仍须报 a#1 未清理。放开后 await 原 ReachAsync 成功，注册与等待归零，AssertComplete 成功。先发布再恢复也应通过。释放先胜时先取得两次 DisposeAsync 结果任务，开屏障后核对业务任务抛 ObjectDisposedException，再等两次释放完成，只核对快照和内部计数，不用已释放对象验收 AssertComplete。
* 单独只订阅未到达的 a2，随后释放，观察任务抛 ObjectDisposedException，旧快照为空。预取消的 ReachAsync 不能使观察任务成功。按测试超时退出并报告等待点，不把超时记成故障脚本命中。

## M3 隔离、恢复与联测

T10 以模板 ProjectReference 交替构建生产、ai、app、ai、生产，禁止共用 obj 或 bin。对切片和生产分别核对类型表、友元、程序集引用、发布清单与实际执行输出。故意去掉生产条件、切片误选 app、对切片调用 publish，必须分别检出。app 与 ai 的端口实例和时钟不可复用。

**2026-12-23 本地独立实验** 使用 SDK 11.0.101，无 NuGet 源，创建 net11.0 的 Shop 类库和两个自检控制台，项目引用指向 Shop，程序集名 Shop.Tests.ai 与 Shop.Tests.app。Directory.Build.props 按 KxSlice 设置 BaseIntermediateOutputPath 和 BaseOutputPath 到 obj/变体/ 与 bin/变体/，空值用 production，DefaultItemExcludes 加 obj/** 和 bin/**。仅非空值生成 KX_SLICE_ 加大写名称的常量和对应 InternalsVisibleTo。内部 App.Port() 用条件编译分别返回 scripted-model、offline、production，两个控制台都只打印 App.Port()。默认 apphost 路径一次退出 137，未确认原因。设 UseAppHost=false 后按以下次序完成。

```sh
dotnet build src/Shop
for s in ai app ai; do
  dotnet restore tests/$s -p:KxSlice=$s
  dotnet run --project tests/$s --no-restore -p:KxSlice=$s
done
dotnet build src/Shop --no-restore
dotnet build tests/ai
```

输出依次 scripted-model、offline、scripted-model。三份 Debug Shop.dll 均为 4096 字节。逐份检查 UTF-16LE 返回值和 UTF-8 友元名，各只含本变体字面量，友元命中数依次 ai=1、app=1、生产=0。末行故意不传属性，编译器报告 CS0122。此实验仅验证 SDK 属性传递和编译隔离，不能替代模板、运行时身份、WASM 或 F25 的实际验证。

* T04 FixtureTests / F25 在同宿主复用一份只读编译产物，A 写 k=1，B 初读 k 为空，B 写 k=2，A 仍读 1，清 A 后 B 仍读 2。交换 A/B 及其预期后再跑，另用屏障交错两条轨迹。记录释放顺序。故意让两租户共用只按 k 索引的字典，B 初读得到 1 必须失败。另跑新进程、同文件单 Worker 和跨文件多 Worker。
* T05 RecoveryTests / F25 先对显式替身执行 `step.before_commit` 故障与 `step.after_commit` 丢失回复。再在外部驱动强制终止写入进程，以同一持久命名空间新建实例。提交前恢复到旧 checkpoint，提交后读到新 checkpoint，独立新命名空间读不到两者。分别记录脚本故障和实进程恢复。实际宿主组合按 [W1–W6](wasm.md) 验收。
* T06 ContractTests 以 [联合测试清单](acceptance.tsv) 为唯一分工，给每个 [F 用例](gates.tsv) 单独建立维护者、输入摘要、手写参考、目标、故障、断言和清理记录。每个组合运行成功、单故障、清洁重跑。删除一条结果、复用上次提交、替换宿主标识、合并两个租户轨迹、用 workerd 代替云端，各须令该组合证据失效。F25 每个目标的 T03、T04、T05、T07、T08 缺一不可。核对 T04 两份分离的运行记录与同一编译产物指纹，保留全部恢复结果但删除 T04 行或漏检污染变体也须阻断。联合消费者在单独目录，不给 Core 引入上层依赖。

### T08 实进程切断与证据归属

在 `tests/framework/F25/CrashDriver` 由父进程创建新的数据库文件和两个单向管道。子进程先提交 fixture=1，下一事务写 fixture=2。分别在 COMMIT 前和确认提交后发出仅含试验编号与切点的信号并阻塞读取放行令牌。父进程收到信号后终止子进程、等退出，再以新进程打开同一文件，期望读到 1、2；两组各自另开独立文件应无该记录。未收到精确切点、子进程自行成功退出或第二进程复用了连接均判实验无效。重复 10 轮，每轮清理数据库、日志、管道和进程。此处用测试消费者直连 SQLite，不依赖 Kx.Execution 或 Kx.Sqlite。对应工作进程及真实云端按目标单列，只有能确认切断和隔离的目标可通过。T06 对 F27 只检验文档事件记录格式，不能使其等待产品包。

## M4 独立消费和性能

保留 T09 的每例退出码、计数和资源清理记录，T10 的正负构建日志分开保存。普通发布禁止带测试引用。切片成功只证明该用例范围。

对照空应用与安装测试包的测试应用，核实只有测试端出现 Kx.Testing，用正式应用与带故意错误依赖的应用做正负对照。验证 net10.0 与 net11.0 的消费者、NativeAOT 和可用的 WASM 发布后行为。目标不能加载测试设施时，保留宿主外部驱动结果，不能宣称包可在该目标执行。

按 Design 的固定采样方案对比空计划、1 个暂停和 4096 次访问，报告每次分配、峰值等待、取消到释放时间、冷热分位数、最大驻留记录。重复 100 组新场景，关闭后等待与注册均为零。归档 `artifacts/framework/<sha>/testing/M4/` 内签名、依赖、用例清单、轨迹、失败复现、清理证明、原始样本与工具链。只有本包的运行结果计入本模块验收。

## 上游行为与实施映射

主参照为 Microsoft.Extensions.TimeProvider.Testing，使用 dotnet/extensions 的 [FakeTimeProvider.cs](https://github.com/dotnet/extensions/blob/c6f509d560aca7c03cf60cd5105046e029a56594/src/Libraries/Microsoft.Extensions.TimeProvider.Testing/FakeTimeProvider.cs) 和[测试](https://github.com/dotnet/extensions/blob/c6f509d560aca7c03cf60cd5105046e029a56594/test/Libraries/Microsoft.Extensions.TimeProvider.Testing.Tests/FakeTimeProviderTests.cs) 固定时间与异步等待行为。[Spring 缓存清理](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-test/src/test/java/org/springframework/test/context/cache/LruContextCacheTests.java)和 [Workers 隔离测试](https://github.com/cloudflare/workers-sdk/blob/ba7384c8d0f4706e5e7ef8543994bd258884ee2f/packages/vitest-plugin/test/isolation.test.ts) 只作为外部夹具对照。脚本调度和证据格式由 Kx 明确定义。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [FakeTimeProvider.GetTimestamp](https://github.com/dotnet/extensions/blob/c6f509d560aca7c03cf60cd5105046e029a56594/src/Libraries/Microsoft.Extensions.TimeProvider.Testing/FakeTimeProvider.cs#L161) / [GetUtcNow](https://github.com/dotnet/extensions/blob/c6f509d560aca7c03cf60cd5105046e029a56594/src/Libraries/Microsoft.Extensions.TimeProvider.Testing/FakeTimeProvider.cs#L73) | [GetTimestamp_WithoutAutoAdvance_DoesNotAdvance](https://github.com/dotnet/extensions/blob/c6f509d560aca7c03cf60cd5105046e029a56594/test/Libraries/Microsoft.Extensions.TimeProvider.Testing.Tests/FakeTimeProviderTests.cs#L44) | ManualClock.cs 禁止读时推进，ScriptedIds.cs 仅在显式取值时移动独立索引 | T01、T02，重复读取无时间差，重复 ID 保留，耗尽后报错 |
| 2 | [FakeTimeProvider.Advance](https://github.com/dotnet/extensions/blob/c6f509d560aca7c03cf60cd5105046e029a56594/src/Libraries/Microsoft.Extensions.TimeProvider.Testing/FakeTimeProvider.cs#L124) / [AdjustTime](https://github.com/dotnet/extensions/blob/c6f509d560aca7c03cf60cd5105046e029a56594/src/Libraries/Microsoft.Extensions.TimeProvider.Testing/FakeTimeProvider.cs#L145) | [Advance_Backwards_ThrowsArgumentOutOfRangeException](https://github.com/dotnet/extensions/blob/c6f509d560aca7c03cf60cd5105046e029a56594/test/Libraries/Microsoft.Extensions.TimeProvider.Testing.Tests/FakeTimeProviderTests.cs#L208)、[TimerCallback_AdjustTimeBackwards_Works](https://github.com/dotnet/extensions/blob/c6f509d560aca7c03cf60cd5105046e029a56594/test/Libraries/Microsoft.Extensions.TimeProvider.Testing.Tests/FakeTimeProviderTests.cs#L251) | Advance 校验两个新值再一次提交，SetWallTime 不改已过时间 | T01，回拨得到 90/5，负推进和溢出不部分更新 |
| 3 | [FakeTimeProvider.AddWaiter](https://github.com/dotnet/extensions/blob/c6f509d560aca7c03cf60cd5105046e029a56594/src/Libraries/Microsoft.Extensions.TimeProvider.Testing/FakeTimeProvider.cs#L217) / [RemoveWaiter](https://github.com/dotnet/extensions/blob/c6f509d560aca7c03cf60cd5105046e029a56594/src/Libraries/Microsoft.Extensions.TimeProvider.Testing/FakeTimeProvider.cs#L209) / [WakeWaiters](https://github.com/dotnet/extensions/blob/c6f509d560aca7c03cf60cd5105046e029a56594/src/Libraries/Microsoft.Extensions.TimeProvider.Testing/FakeTimeProvider.cs#L229) | [Delay_TokenCancelled_ThrowsTaskCanceledException](https://github.com/dotnet/extensions/blob/c6f509d560aca7c03cf60cd5105046e029a56594/test/Libraries/Microsoft.Extensions.TimeProvider.Testing.Tests/FakeTimeProviderTests.cs#L313)、[Advance_TimeInCallback_PreventsInfiniteLoop](https://github.com/dotnet/extensions/blob/c6f509d560aca7c03cf60cd5105046e029a56594/test/Libraries/Microsoft.Extensions.TimeProvider.Testing.Tests/FakeTimeProviderTests.cs#L483) | Scenario.ReachAsync 用显式点位和次数挂起，唯一获胜方取走等待者，锁外交付 continuation | T03，取消、释放、恢复交错各 1000 次，注册与等待者归零 |
| 4 | [DefaultContextCache.clear](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-test/src/main/java/org/springframework/test/context/cache/DefaultContextCache.java#L416) | [LruContextCacheTests.clearClosesContextHierarchyBottomUp](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-test/src/test/java/org/springframework/test/context/cache/LruContextCacheTests.java#L123) | FixtureTests.cs 复用编译输出，资源由每例独占，先释放子资源再关根 | T04、F25，交换执行顺序不串租户，仅按 k 缓存的变体能检出污染 |
| 5 | Workers vitest-plugin 运行池的 [getProjectMiniflare](https://github.com/cloudflare/workers-sdk/blob/ba7384c8d0f4706e5e7ef8543994bd258884ee2f/packages/vitest-plugin/src/pool/index.ts#L595) | isolation.test.ts 的 [isolated storage with single worker](https://github.com/cloudflare/workers-sdk/blob/ba7384c8d0f4706e5e7ef8543994bd258884ee2f/packages/vitest-plugin/test/isolation.test.ts#L69) 与 [shared storage with single worker](https://github.com/cloudflare/workers-sdk/blob/ba7384c8d0f4706e5e7ef8543994bd258884ee2f/packages/vitest-plugin/test/isolation.test.ts#L128) | RecoveryTests.cs 保持持久名重启，另做空命名空间对照，ContractTests.cs 核对宿主及输入指纹 | T05、T06、F25，旧状态仅在原名可见，冒用云端结果必须失败 |
| 6 | [CancellationTokenRegistration.DisposeAsync](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Private.CoreLib/src/System/Threading/CancellationTokenRegistration.cs#L69) | [DisposeAsyncWhileCallbackRunning](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Runtime/tests/System.Threading.Tasks.Tests/CancellationTokenTests.cs#L1668) | Scenario 的注册发布与完成分开，取消观察不取消工作 | T07，回调与释放竞争后等待者及注册数均为 0 |
| 7 | [WebMvcTypeExcludeFilter](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/module/spring-boot-webmvc-test/src/main/java/org/springframework/boot/webmvc/test/autoconfigure/WebMvcTypeExcludeFilter.java#L82) | [WebMvcTypeExcludeFilterTests](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/module/spring-boot-webmvc-test/src/test/java/org/springframework/boot/webmvc/test/autoconfigure/WebMvcTypeExcludeFilterTests.java#L59) | 模板显式选择处理器和必要依赖。 | T09 未选入口调用为 0。 |
| 8 | [WebMvcTypeExcludeFilter](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/module/spring-boot-webmvc-test/src/main/java/org/springframework/boot/webmvc/test/autoconfigure/WebMvcTypeExcludeFilter.java#L89) | [WebMvcTypeExcludeFilterTests](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/module/spring-boot-webmvc-test/src/test/java/org/springframework/boot/webmvc/test/autoconfigure/WebMvcTypeExcludeFilterTests.java#L77) | 切片项目在编译期限制额外绑定。 | T10 生产程序集无测试友元。 |

1、2 与 3 只共享时钟契约。4 在资源日志可用后与 5 的进程夹具并行。若控制变体未能使断言失败，撤回该测试驱动生成的所有同版本证据。修复后从空命名空间重放控制与实际场景，不能只重试失败的一例。
