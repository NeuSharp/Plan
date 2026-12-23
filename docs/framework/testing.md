# Testing · 独立测试包和跨模块验证

`python3 eng/ci/schedule.py --module testing` 列出前置与联合用例。此处均为未来产品 TestSpec。每个模块可自己手写测试替身，不等待本包发布。测试包不引入领域依赖。

## M1 契约和可检出的错误

**T09 / T10 / T11 测试切片** 在 SliceCase.cs 冻结 Create、Check、Complete、只读属性和 DisposeAsync 的终态规则。M1 只核对签名、手写输入及预期，M2 执行本地实例，M3 执行进程夹具。模板消费者位于 tests/<slice>/Slice.csproj。先写空集、未完成、重复断言、忘记等待清理、未知切片和伪造路径的失败样本，逐项要求非零退出。创建 `tests/Kx.Testing.Tests/SliceOverridesTests.cs` 和 `SliceHostTests.cs`，用手写报告和 SDK 控制台独立验证。Boot 负责模板与命令实现，真实 CLI 的联合验收归 F29。

在 `src/Kx.Testing/` 按类型建立 ManualClock.cs、ScriptedIds.cs、Scenario.cs 和 ScenarioEvents.cs，公开面对应 Design。`tests/Kx.Testing.Tests/` 放以下 T01–T08，`tests/consumers/Kx.Testing.cs` 仅安装该包验证公开入口。额外的宿主驱动和 F 用例归各自模块测试消费者，不进测试包。

* T01 ClockTests 起点 100，读两次不变，Advance(5) 后 UTC=105、elapsed=5，此时用 Core 截止值 105 验证等号触发 core.deadline_exceeded。SetWallTime(90) 后 90/5，Advance(-1) 失败。把墙钟设为 long.MaxValue，再 Advance(1) 抛 OverflowException，仍为 (long.MaxValue,5)。另建 ManualClock(long.MinValue)，Advance(long.MaxValue) 得 (-1,long.MaxValue)，Advance(1) 抛 OverflowException，连续两次读数均保持原值。植入先写 UTC 再检查 elapsed 的变体，读到 (0,long.MaxValue) 必须失败。另给 Resilience 的计时替身检查 UTC 倒退不增加单调剩余预算。
* T02 IdTests 构造自 [a,a,b] 后改原数组，读取仍为 a、a、b，Remaining 3→0，第四次失败。空白项与 null 失败。Scenario 重复键、0 序号、非法点、在 before_send 丢回执、负容量在运行前失败，控制组有合法构造。
* 同批准备变异。Advance 同时回退 elapsed、改成共享 ID 索引、允许两次 Resume 和跳过等待者清理，各须单独令对应测试失败。修复后重放同一输入，避免用产品输出反推期望。

**T12**　在 `tests/Kx.Testing.Tests/ConsumerBoundaryTests.cs` 固定 PriceBook.Tests 和 PriceBook 两个独立 SDK 项目。前者用 Design 的时钟、ID 断言，后者只用 Core。生产项目关闭所有测试友元且不引用测试项目。此步没有 Boot 或其他领域前置。

## M2 时序和故障

T09 从空目录分别生成 minimal、web、data、worker、jobs、ai，执行 dotnet kx build 和 dotnet kx test-slice app，再逐个执行模板附带切片。空模板共六次 app 和五次领域切片。另按 Design T09 的领域副本分别验证 MSG18、REL17–REL21、IN23、EX27、AI-15、AI-16 和 HA-15，逐份保留显式包引用、运行键和实际调用数。HA-16 保留独立持久宿主记录。M2 只用冻结声明和夹具验证驱动，候选模板的全套实际执行与变异归 F29 及各领域消费者，缺项不得用空模板成绩代签。核对 Design 的生产链、替换边界和预期调用数。离线切片不能读真实凭据。故意让路由绕过校验、仓储不回滚、消息全批确认、任务重复投递或助手漏 commit，每个变异必须单独失败。领域项目自行持有夹具。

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

**T09 / T11**　逐例启动、等待并释放传入的 SliceCase。空返回、吞掉 Check(false) 再尝试完成、只完成另建的替代实例、漏 Complete、重复键和完成后检查全部锁存失败，重复释放均再次观察到失败。检查后完成的正例可重复释放。将流、scope、外层 lease、根、绑定、存储依次记入清理轨迹，逐项注入异常仍完整到最后。双独立源建链接并以链接上下文开域，挂起 scope 释放后只取消父源，释放器须观察取消，再放行、释放链接。提前释放变体必须检出。SDK 11.0.101 双来源探针实测正常顺序可见父取消，提前释放链接时不可见。

**T12**　两目标从仅有 Core、Testing 及 SDK 资产的离线源还原。运行普通消费者得到 p1、剩余 1、墙钟 1005、经过 5。让第二个独立实例从同样输入重新开始。把首项改成 p2 或跳过 Advance，均应非零退出。测试逻辑不依赖测试框架自动发现。

## M3 隔离、恢复与联测

T10 以模板 ProjectReference 交替构建生产、ai、app、ai、生产，禁止共用 obj 或 bin。对切片和生产分别核对类型表、友元、程序集引用、发布清单与实际执行输出。故意去掉生产条件、切片误选 app、对切片调用 publish，必须分别检出。app 与 ai 的端口实例和时钟不可复用。

### T10 · 真实替换与误配检出

1. 六种模板初始 `tests/<slice>/overrides.json` 均为 `{"schema":1,"replacements":[]}`。手写两份 Boot v1 报告，根 Kx.Generated.App，profile 为 default。生产选中标准的 `clock`，ai 选中 `testClock` 且原时钟为 overridden。两者都是无键 `Kx.Core/Kx.Core.IClock`，Singleton。使用 Design 的非空清单匹配，另做无替换的空清单对照。前者由绑定实例读取 1000，前进 7 后读 1007，真实时钟零次构造。另开用例重新从 1000 开始。普通 app 不持有此绑定。
2. 删文件、变更 schema、重复对象键、重复 (service,key)、before 与 after 相同各返回 2。删除一侧、错键、更换 lifetime、加入第二项、换错 id、漏声明一次实际替换各返回 3，启动计数均为零。即使多项有 Primary 也拒绝。单侧无声明专用服务允许，输入声明换序但规范化序列不变允许。过期报告、错根、错 profile 与多份报告均返回 5。逐条核对实际 stderr，不能暴露凭据和私人路径。
3. 保持非空 clock→testClock 清单和两侧各自选中项，仅将 ai 的 testClock 工厂体改成返回系统时钟，重新编译取两份新鲜报告。静态对照仍通过，运行一次，ReferenceEquals(host.Clock,test.Clock) 失败，进程 failed/1，工具返回 4。若改为复制生产选择且保留清单，静态对照即返回 3，零启动。复跑 BT11 的 G15 变异，分别仅靠导出和仅靠有序依赖识别未声明首选变更。用例故意在释放前抛异常，再跑新用例，确认前一时钟和命名空间不可达。恢复后从新目录重跑。所有拒绝分支再验证原生产产物没有新增友元。

4. 按 BT08 手写双入口报告和本地启动计数，web 排除后台 hook、保留请求配置预热与验证，app、生产及 prod 选择分别复核，不能靠未发请求掩盖已启动的后台服务。独立 M3 用 SDK、报告及进程桩，实际 Boot 选择与清理由 F29、领域组合复跑。F03 的 prod 预检、生产请求和同配置切片均取同键源的值 6，旧工厂 0 次，非法输入在业务前失败。

### T11 · 默认原生宿主与完成记录

* `SliceHostTests.cs` 在空目录创建无外部源的 net11.0 Shop 与测试控制台，ProjectReference 指向 Shop。测试程序集固定 `Shop.Tests.<slice>.Runner`，应用按 KxSlice 条件授予 `Shop.Tests.$(KxSlice).Runner`。生产输出 production，切片输出 ai 为 scripted-model、app 为 offline，其余为各自名称加 `-ok`。使用 Boot 的变体目录、编译常量和独立锁。每个切片再输出 `KX-SLICE-V1 <slice> passed` 并退出 0。构建守卫在实际项目 CoreCompile 前检查默认宿主已启用、静态名称和 KxSlice 与指定值分别完全一致。旧名、禁用 apphost、只变更大小写各要在构建阶段失败，不能启动目录内旧文件。
* 同一目录按以下顺序执行，换三个独立目录重复。默认 SDK 一组，另一组设置 `MSBUILDDISABLENODEREUSE=1` 和 `DOTNET_CLI_USE_MSBUILD_SERVER=0`。第三个目录另按 app、ai、web、data、worker、jobs 循环 4 次，仅运行现有产物。此处六个名字只用于 SDK 级控制台夹具，正式模板仍按 T09 的名单运行。生产前后摘要在同一目录内必须一致，每个切片只向对应 Runner 授权。末两行分开判定。第一处故意遗漏属性，模板必须先报 `slice.invalid_slice`。另一处新建 `tests/unauthorized/Slice.csproj`，普通 SDK 项目使用相同的程序集名 Shop.Tests.app.Runner，引用生产 Shop，调用其内部 App，不带模板守卫和 KxSlice。即使名称相同，生产没有授权，必须报 CS0122。

```sh
dotnet build src/Shop
dotnet run --project src/Shop --no-build --no-restore
for s in ai app ai web data worker jobs; do
  dotnet restore tests/$s/Slice.csproj -p:KxSlice=$s
  dotnet build tests/$s/Slice.csproj --no-restore -p:KxSlice=$s
  dotnet run --project tests/$s/Slice.csproj --no-build --no-restore -p:KxSlice=$s
done
dotnet build src/Shop
dotnet run --project src/Shop --no-build --no-restore
dotnet build tests/ai
dotnet build tests/unauthorized
```

* 用真实子进程和手写期望比较完成记录。合法 LF、带普通日志的 CRLF、断言失败、清理失败依次返回 0、0、4、4。把末行换为错误切片、删末换行、重复、在后面输出空行、加入非法字节或裸 CR、把 passed 与 1 或 failed 与 0 组合，逐项返回 3。另模拟无记录且原码 137、无记录且被信号终止、先输出成功再异常退出，全部返回 3。以显式取消覆盖成功和失败两例均返回 130。在成功项中混入正常空返回、吞掉断言错误、吞掉失败释放再返回三种各一项，或让 Complete 后的业务资源 DisposeAsync 抛错，全部要求 failed/1、映射 4。让最后清理停在屏障，不得提前写完成行，放行后退出前末行只能是 failed。T11 保留完整 stderr 的受控夹具、实际原码和工具映射。
* 升级旧模板时一并更新程序集名、友元、完成记录和 overrides.json。只在新生成目录或专用副本重建 obj、bin 和各变体锁，核对生产引用与用户源码保留。回退使用同一版本的完整工具和模板，证据按版本分开。

**本地复验 · 2026-12-24**　macOS 27.2.1 arm64，SDK 11.0.101，运行库 11.0.1。核对前一日两次旧切片启动记录，AppleSystemPolicy 在相同时间明确拒绝普通可执行文件 `Shop.Tests.app`。用原始两项目夹具重新编译，同一 SDK 与默认 UseAppHost=true，`Shop.Tests.ai` 正常，旧 app 退出 137，stdout 为空，系统日志同时拒绝该路径。仅把测试程序集名和相应友元改为 Runner 结尾后，两者均退出 0，输出 scripted-model 与 offline。四份产物均通过 `codesign --verify --strict`。本次故障由普通宿主命名与 macOS 特殊后缀冲突触发，另见 [SDK 同类报告](https://github.com/dotnet/sdk/issues/45541)。保留默认宿主，无须修改系统策略。其他平台不能要求旧名也必须返回 137，统一以构建守卫拒绝错误名称。

两组独立 SDK 夹具共 6 个全新目录，42 次交替构建启动、48 次复用启动均通过，6 次生产前后摘要保持一致。第一轮不带模板守卫时，6 次漏传属性均报 CS0122。单独提取 Boot 的 app 项目守卫，移除尚未发布的测试包引用，依次传 app、空、ai、App、app，两端正常运行，中间三次均在编译前报 slice.invalid_slice。同名未授权项目独立命中 CS0122。另做构建守卫的正例、旧名、禁用 apphost、大小写变异、恢复正例，实际构建退出码依次为 0、1、1、1、0。实验中一次独立的 `dotnet msbuild -getProperty` 辅助查询退出 1，无错误输出，原目录两组共 80 次复测均成功，无法据此推断原因。正式判定在构建内校验属性，不依赖该额外进程。独立手写对照还覆盖 13 组替换组合和 18 组完成记录输入。该实验未运行 Kx 产品、完整模板或实际发布宿主。

* T04 FixtureTests / F25 在同宿主复用一份只读编译产物，A 写 k=1，B 初读 k 为空，B 写 k=2，A 仍读 1，清 A 后 B 仍读 2。交换 A/B 及其预期后再跑，另用屏障交错两条轨迹。记录释放顺序。故意让两租户共用只按 k 索引的字典，B 初读得到 1 必须失败。另跑新进程、同文件单 Worker 和跨文件多 Worker。
* T05 RecoveryTests / F25 先对显式替身执行 `step.before_commit` 故障与 `step.after_commit` 丢失回复。再在外部驱动强制终止写入进程，以同一持久命名空间新建实例。提交前恢复到旧 checkpoint，提交后读到新 checkpoint，独立新命名空间读不到两者。分别记录脚本故障和实进程恢复。实际宿主组合按 [W1–W6](wasm.md) 验收。
* T06 ContractTests 以 [联合测试清单](acceptance.tsv) 为唯一分工，给每个 [F 用例](gates.tsv) 单独建立维护者、输入摘要、手写参考、目标、故障、断言和清理记录。每个组合运行成功、单故障、清洁重跑。删除一条结果、复用上次提交、替换宿主标识、合并两个租户轨迹、用 workerd 代替云端，各须令该组合证据失效。F25 每个目标的 T03、T04、T05、T07、T08 缺一不可。核对 T04 两份分离的运行记录与同一编译产物指纹，保留全部恢复结果但删除 T04 行或漏检污染变体也须阻断。联合消费者在单独目录，不给 Core 引入上层依赖。

### T08 实进程切断与证据归属

在 `tests/framework/F25/CrashDriver` 由父进程创建新的数据库文件和两个单向管道。子进程先提交 fixture=1，下一事务写 fixture=2。分别在 COMMIT 前和确认提交后发出仅含试验编号与切点的信号并阻塞读取放行令牌。父进程收到信号后终止子进程、等退出，再以新进程打开同一文件，期望读到 1、2；两组各自另开独立文件应无该记录。未收到精确切点、子进程自行成功退出或第二进程复用了连接均判实验无效。重复 10 轮，每轮清理数据库、日志、管道和进程。此处用测试消费者直连 SQLite，不依赖 Kx.Execution 或 Kx.Sqlite。对应工作进程及真实云端按目标单列，只有能确认切断和隔离的目标可通过。T06 对 F27 只检验文档事件记录格式，不能使其等待产品包。

**T12**　测试项目加 PrivateAssets=all 后，检查运行目录仍有 Testing 供其自身使用。故意让 PriceBook 直接私有引用 Testing，必须拒绝。撤回后用 Helper 私有引用 Testing，仅 PriceBook.Tests→Helper 时生产检查通过。把引用移至 PriceBook→Helper→Testing 后即使 PrivateAssets 截断传递也必须拒绝，撤回恢复。删除测试项目后还原生产，核对其包、发布目录和运行结果。F29 只补验有 Boot 的默认 app 切片，T09 领域扩展按各自门验证。

## M4 独立消费和性能

保留 T09 的每例退出码、计数和资源清理记录，T10 的正负构建日志分开保存。T11 保存宿主、构建拒绝和完成记录证据。F25 在开发机单独核对 T09–T11，F29 使用真实模板和工具重放。普通发布禁止带测试引用。切片成功只证明该用例范围。

对照空应用与安装测试包的测试应用，核实只有测试端出现 Kx.Testing，用正式应用与带故意错误依赖的应用做正负对照。验证 net10.0 与 net11.0 的消费者、NativeAOT 和当前 NetWasm N 发布后行为。目标不能加载测试设施时，保留宿主外部驱动结果，不能宣称包可在该目标执行。

按 Design 的固定采样方案对比空计划、1 个暂停和 4096 次访问，报告每次分配、峰值等待、取消到释放时间、冷热分位数、最大驻留记录。重复 100 组新场景，关闭后等待与注册均为零。归档 `artifacts/framework/<sha>/testing/M4/` 内签名、依赖、用例清单、轨迹、失败复现、清理证明、原始样本与工具链。只有本包的运行结果计入本模块验收。

**T12**　与原托管、AOT、NetWasm 证据分开保存两目标的空缓存还原图、SDK 编译引用、真实断言及两条泄漏负控。确认测试包只依赖 Core、不携带测试适配器或宿主，测试副本之间不共享状态。禁止用宿主外的测试进程替代目标产物复跑。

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
| 9 | [BeanOverrideBeanFactoryPostProcessor](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-test/src/main/java/org/springframework/test/context/bean/override/BeanOverrideBeanFactoryPostProcessor.java#L300-L315) | [replaceBeanByTypeWithoutMatchingBeanFails](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-test/src/test/java/org/springframework/test/context/bean/override/BeanOverrideBeanFactoryPostProcessorTests.java#L126-L160) | 将严格替换落在两次静态装配报告的唯一绑定与生命周期上。明确拒绝集合歧义。 | T10 缺失、重复和错服务均不得启动 |
| 10 | [RunCommand](https://github.com/dotnet/sdk/blob/2b2b3b81a48ded73d2583c6eb1682ab6a5eb8790/src/Tasks/Microsoft.NET.Build.Tasks/targets/Microsoft.NET.Sdk.targets#L1443-L1446) | [It_builds_a_runnable_apphost_by_default](https://github.com/dotnet/sdk/blob/2b2b3b81a48ded73d2583c6eb1682ab6a5eb8790/test/Microsoft.NET.Build.Tests/AppHostTests.cs#L38-L72) | 保持 SDK 默认原生宿主，固定命名并同时核对真实运行输出与子进程返回值。 | T11 错名构建失败，错误退出不得计为成功 |
| 11 | [WebMvcTypeExcludeFilter](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/module/spring-boot-webmvc-test/src/main/java/org/springframework/boot/webmvc/test/autoconfigure/WebMvcTypeExcludeFilter.java#L82-L98) | [WebMvcTypeExcludeFilterTests](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/module/spring-boot-webmvc-test/src/test/java/org/springframework/boot/webmvc/test/autoconfigure/WebMvcTypeExcludeFilterTests.java#L57-L75) | 对照指定组件和未选组件的双向断言，普通测试项目只取时钟和 ID 工具。 | T12 自身可使用，撤掉测试后生产工程仍独立。 |

1、2 与 3 只共享时钟契约。4 在资源日志可用后与 5 的进程夹具并行。若控制变体未能使断言失败，撤回该测试驱动生成的所有同版本证据。修复后从空命名空间重放控制与实际场景，不能只重试失败的一例。
