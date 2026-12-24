# Resilience · 预算、熔断和背压

只在 `src/Kx.Resilience/`、`tests/Kx.Resilience.Tests/` 实现运行时与验证，规则归 `src/Kx.Analyzers/Features/Resilience/` 及对应测试目录。输入为锁定 Design 的 `docs/framework/resilience.md`。Core 契约冻结即可开始，外部服务和 Execution 不阻塞算法测试。

## M1 合同与负例

- RS16 在 `RetryOwnerTests.cs` 只用 Core 的可控时钟、计时器和脚本回调，测试程序集不安装 Messaging、Execution 或数据库。M2 单次策略以 Never+MaxAttempts=1 表示。分别令返回值为未发、未知、接单、回调晚于截止，调用计数均为 1，延迟计数均为 0，最后一项未退出前不放并发槽。另用同样故障的 ReadOnly 默认策略证明预算内有界重试仍生效。
- M3 仅用脚本回调测停收与重建。F18 由组合夹具在运行时重启后重放一次 Job 延期和一次 Relay 核对。未知外部结果仍无第二次传输，断开进程本地熔断记忆不能重置已持久化尝试。步骤外层一次、内加三次只读策略（1×3）无 KXRESILIENCE001。故意将未知提交错误标为可重试只读，第二次传输须被 F18 计数拦截。另造两层可见 3×3，只在内层 RunAsync 报 KXRESILIENCE001，任一层改成 1 即消失。M4 比较只引用 Core 的发布闭包和完整应用，确保无反向依赖。

`Contracts.cs` 与 `PolicyValidator.cs` 固定公共快照及具体类的 public void StopAccepting()。RS01 覆盖 MaxAttempts=0、Minimum>Window、QueueSize=0 且 QueueWaitMs>0、ProviderKey 无键、计时器或 Core.Link 不支持，回调计数均 0。可见嵌套两层多次策略与 Never 强制重发分别给 KXRESILIENCE001/002。建立可手动推进的双时钟、确定性抖动源和只在测试端存在的暂停委托。

## M2 主实现

1. `RetryLoop.cs`，RS02 取第 1..5 次失败，Base=100、Max=500、抖动依次取上界，期望 100/200/400/500/500；RetryAfter=501 时不等待也不重试。延迟等于剩余预算停止。大值取 86400000 及尝试 16 不得溢出。退避 0 不调用 DelayAsync。
2. `Budget.cs`，RS03 延迟第 49ms 取消、第一帧后断流、父 token 预先取消，分别调用 1、1、0 次。RS04 限时 20ms，回调 50ms 才确认，确认结果保存且不启动第二回调。父取消和计时器同刻到达必须优先父 token。UTC 回拨 60 秒、单调时钟已走 30ms，100ms 总时限仍最多剩 70ms。
3. `Breaker.cs`，RS05 Window=4、Minimum=4、FailPercent=50，按成败成败后立即 Open。29999ms 拒绝，第 30000ms 两请求只放一个。探针取消后下一次允许，成功清零；旧代迟到失败不得污染新窗口。另走失败再开一次。
4. `Admission.cs`，RS06 Concurrency=1、PerTenant=1、QueueSize=3、QueueWaitMs=100，A1 占用，A2、B1、A3 排队，C1 被拒。取消 A2，释放 A1，B1 先于 A3。将授权、取消、到期、异常交叉排列，验证每项恰一终态，最终 Active/Waiting/计时器注册全为 0。

### 预算与准入的反例

- RS04 设 TotalMs=AttemptMs=100、父截止 100、ReadOnly、MaxAttempts=3。按（单调，UTC）从 (0,0) 开始，(10,85) 首次返回可重试 NotSubmitted，D 缩至 25，抖动 10。到 (20,20) 第二次 Arm 仅 5，立即同样失败，抖动 6，直接返回第二个错误及 NotSubmitted，调用 2 次，等待仅 [10]。改抖动 4，在 (24,24) 可第三次调用，Arm=1。
- RS05 另取 Concurrency=PerTenant=Window=Minimum=MaxAttempts=1、QueueSize=1、QueueWaitMs=100。一次瞬态失败打开熔断器。30000ms 探针 P 暂停，Q 在 P 完成前就得 resilience.open/true、NotSubmitted，Waiting 始终 0。1ms 后 P 成功，Q 仍调用 0 次，只有新请求进入。禁用队列复跑结果相同。P 主动取消时不增代，下一请求取得唯一探针。
- RS03 父令牌可取消且无截止，AttemptMs=20。5ms 建连交付时建连注册 0，10ms 首帧，25ms 第二帧仍成功。30ms 父取消使第三次挂起读取以原父令牌终止，建连回调 1 次、流清理 1 次，随后才释放 scope。

## M3 集成故障

RS07 对 Never、ReadOnly、ProviderKey 各注入第一次提交未知、二次成功与明确永久拒绝，次数分别为 1、2、2；永久拒绝均 1。F18 在 Execution 回调外再施加超时，供应商无幂等、已接收但断言无法确认，记录一次调用和 NeedsReview，重启不能多发。RS08 两个实例同时接受各自上限流量，抛弃一个实例再造，另一实例熔断状态不变。在 F18 的真实 Worker 验证取消链接、长 I/O 忽略取消后释放与队列超时，按绑定记录不支持状态。

### 实例重建与配置演进

RS09 模拟进程崩溃，将策略置 Open 并挂起另一策略的等待者，直接重建实例。新实例快照应为 Closed、Active=Waiting=Sampled=Failed=Generation=0，旧等待者不恢复，未决副作用仍在持久层。更换选项版本时提供重复 MaxAttempts、未知字段、过大整数三种输入，拒绝生成可执行策略。重放分类数值越界时零回调。

RS13 在 `AdmissionTests.cs` 单测在线替换。旧实例 Concurrency=PerTenant=QueueSize=1、QueueWaitMs=100，A 持槽、B 排队。10ms 切新实例，旧实例连续两次 StopAccepting，B 与迟到的旧请求均 resilience.stopped/false、NotSubmitted，回调 0 次。20ms A 完成 1 次且未被换版取消，旧 Active、Waiting 与注册归零，新实例为 RS09 初态。反转先后，让 A 释放并使 B 已获槽才停收，B 仅执行 1 次。F18 另按持久租约 MaxAttempts=1、Never、关闭队列，令已获槽的 A 在替换后返回 Unknown，检查持久意图转 NeedsReview，新实例、调度器及重启恢复均不重发。

### 时间与提交竞态

- RS10 在 `RetryLoopTests.cs` 使用 t=0、TotalMs=3000、StableKey=k，证明截止为 3000 则回调 0 次，改 3001 后第一次 Unknown、下一次 NotSubmitted 且不再重试，最终仍 Unknown。改第二次为已确认成功，返回原值并只记一次成功。将证明在退避期撤销，第二次调用计数 0。四参构造器即使提供 k 也必须拒绝 ProviderKey。
- RS11 `AdmissionTests.cs` 让释放槽、排队 100ms 和总限 100ms 同刻发生，等待者回调 0 次、NotSubmitted、timeout，仍在运行者释放后 Active=Waiting=0。同刻父取消改为抛父令牌。RS12 `BreakerTests.cs` 用 RS04 的迟到成功验证 Sampled=Failed=1，接着及时永久拒绝计数不变。抖动返回 exclusiveUpperBound、非法观察值、成功携重试头分别断言拒绝及无第二次发送。

### RS14 具名策略与代理切片

从 [Boot](boot.md) 的 minimal 工程开始，将本切片放入 `tests/app/Program.cs`。按需加入领域包与受控替身，使用 `dotnet kx build`、`dotnet kx explain --format json`、`dotnet kx test-slice app` 检查实际注册、覆盖和运行结果。仅切片构建启用测试替身，单独验证生产构建不含替身。

主包 M1 在 `src/Kx.Resilience/Attributes.cs` 固定 ResilientAttribute 的方法标记签名，M2 手写 RunAsync 验两次 300ms、等待 10ms 后返回 7，M3 用同一实例跨调用测试开路与停收，M4 独立安装主包。这四步不等待 Boot 或 Aop。以下代理子例全归 F02，须用 Boot、Aop、Generators、Resilience 和 Core 的真实产物。

1. 在上述工程实现 Design 的 IPricesClient，PricesClient、HostTimer 和 HostJitter 都用唯一可访问构造器，分别绑定脚本化单次传输、可控计时和常数 10；用显式 IClock 覆盖 Starter。先跑基线，编译零错。`tests/Kx.Generators.Tests/Features/Boot/ResilienceTests.cs` 去掉 UseService 或 KxReplaySafe、换 ProviderKey、直接返回 Task<int>、增加第二层策略均报 KXBOOT005，从成功基线仅删除 timer 的 KxBind 应只报 KXDI001，不能先缺类型。
2. 由 `src/Kx.Generators/Features/Boot/Resilience.cs` 注册具名管道，`Features/Aop/` 生成异步步骤。先去掉 Options 工厂，连续瞬态失败应调用 3 次；恢复默认根工厂后仅 2 次，固定 jitter=10，首轮 NotSubmitted、第二轮 Confirmed 返回 7，记录两次 Arm 各 300ms、一次等待 10ms、一个成功样本。切为 prod 根显式配置 1 次，不得继续读 default 工厂。
3. 在 `Composition/PricingTests.cs` 验证同 host 两个 scope 使用同一窗口，独立 host 全零。把窗口和下限设 1，失败打开后下一调用直接抛 resilience.open，不能变成 aop.missing_next。到期只准一次探针，成功关闭。Never 配置两次时启动失败，改为 1 后 Unknown 只发一次。退避取消、在线替换、重建按 RS03、RS13 重放。对比手写 RunAsync 与代理的短路表现。
4. F02 为下述矩阵增加 RS14 的逐尝试预算、实际目标调用数和策略归属。另跑 [五次调用](validation.md#五个模块的本地对照实验)，两次加载共三次尝试。该对照未运行真实退避或计时器。

### RS15 · 有明确来源的参考价

- M1 在 `ReadFallbackTests.cs` 预置报价 100、参考价 90，固定同一 Pricing 身份。M2 在主包 ReadFallback.cs 实现手工入口。M3 以独立实例设置 Minimum=1、Window=1、MaxAttempts=1、OpenMs=30000。先以一次可重试的上游失败打开熔断器。新请求在 t=29999 读到 90，Original 保留 open，读委托 0 次、local 1 次、样本数不变，Active=Waiting=0。t=30000 唯一探针返回 100，local 累计仍为 1。busy 和 queue_timeout 各在独立实例重放。再给 RS13 的旧实例装 ReadFallback，A 持槽 B 排队，满载时 C 返回 busy/true，随后停收摘除 B，D 晚到。C、B、D 使用同一有效父上下文，均未进入 read，local 次数依次 1、0、0。把 stopped 合回 busy 应误调两次。
- M4 单独测试 Unknown 超时、已确认的业务拒绝、未分类异常和停收，local 均为 0。local 内取消父令牌必须传播原取消，不得交付 90。用失败改写为 Confirmed 的变体检出原错误丢失，关闭显式兜底后重放 RS14。全程不经过缓存写端、网络替补或第二层重试。

### RS17 · 共享容量内只做一次调用

在 `tests/Kx.Resilience.Tests/SharedCapacityTests.cs` 使用 `Options(MaxAttempts:1,TotalMs:100,AttemptMs:20,Concurrency:1,PerTenant:1,QueueSize:0,QueueWaitMs:0)`、Never、无键。M1 冻结已有 RunAsync 与 Attempt 的调用形式，无新增公开类型。M2 只消费实际 Core 和 Resilience，不引入跨进程包。在两个独立实例中分别暂停一次调用，均可获得各自唯一的本地槽，总数为 2。在同一实例加第三个请求得 busy、NotSubmitted，回调零次。两实例的计数之和不得充当全局许可。首个回调在 t=20 收到取消，t=50 才退出，此前本地槽不能复用。重建另一个实例不得改变首个实例的 Active。

M3 用三次独立脚本分别返回明确未受理且 RetryAfterMs=300、仅知响应丢失、计时器响后才确认。对每项检查回调 1、等待 0，分别保留 NotSubmitted 和 300、Unknown、Confirmed。预先开路、停收与父取消三种场景都无传输。把明确未受理的脚本改成 Retryable=true 且 RetryAfterMs=1、故意配置 MaxAttempts=2、jitter 固定为 0，必须观测到第二次调用并让单次断言失败。M4 净空安装检查运行包仍只直接引用 Core。

在 F41 的 TenantCapacity 驱动复跑 [GV01](governance.md)。等待的 B1 在 RunAsync 外，两个本地实例 Waiting 都为零。B1 获准后让本地上游已 Open，则上游调用 0，核对后释放 B1 一次。另一轮 A2 调用结束却没有远端停机证据，本地 Active=0、共享占用仍为 1，重开后仍禁止补启动。E24 再用真实延期所有者核对传输尝试次数与实际等待。分开保存本地调用、容量归还、持久延期、余额核对证据。

本地反例在 2026-12-24 用 SDK 11.0.101、Microsoft.AspNetCore.App 11.0.1 共享框架中的 System.Threading.RateLimiting 完成。新建独立 net11.0 控制台，仅研究工程加该框架引用。以 `dotnet run -c Release` 在两个 ConcurrencyLimiter 各设置 PermitLimit=1、QueueLimit=2、OldestFirst，各 AttemptAcquire(1) 都成功。在第一个实例 AcquireAsync 两项，第三项被拒绝。取消队首得原令牌。原持有人连续两次 Dispose，只有第二个等待者获准，此时剩余 0，最后归还后剩余 1。源码及测试按下表 .NET runtime 的 MIT 许可提交核对，运行的发行程序集版本为 `11.0.1+d203efbcc95e6e682202de9bfe890a1bfd20a3f9`。两份证据各自记录。该实验不验证分布式容量，产品不引入研究框架依赖。

## M4 发布验收

归档 RS01–17 的时序、计数和错误证据。从实际 NuGet 分别消费单次、全策略两个程序，对比直调完成值、同步抛错、异步完成、退避取消与 8 个并发请求，NativeAOT、当前 NetWasm（N） 分轨记录 p50/p99、每次所分配对象与 CPU、排队峰值、压缩尺寸。10000 次拒绝后无遗留等待者、没有后台任务、无超预算新尝试，运行时依赖中不允许 Polly、ASP.NET Core 或宿主 SDK。

## 文档校验

在 Plan 仓运行 `python3 eng/ci/schedule.py --module resilience` 查阅模块依赖与派发状态。产品测试按阶段保留用例 ID、宿主、上游快照、输入、期望、实际、计数与失败原始证据。文档检查不能替代宿主验收。

## 上游行为与实施映射

运行时主参照为 Polly 8.9.1 与 main 提交 `2f2627dd1dc7e28d3112aef375ad55f4152c45fb` 的 [RetryResilienceStrategy.cs · ExecuteCore](https://github.com/App-vNext/Polly/blob/2f2627dd1dc7e28d3112aef375ad55f4152c45fb/src/Polly.Core/Retry/RetryResilienceStrategy.cs#L46) 和 [RetryResilienceStrategyTests.cs · ExecuteAsync_CanceledDuringDelay_EnsureNotExecutedAgain](https://github.com/App-vNext/Polly/blob/2f2627dd1dc7e28d3112aef375ad55f4152c45fb/test/Polly.Core.Tests/Retry/RetryResilienceStrategyTests.cs#L142)。采用执行前分类、延迟取消与结果处理顺序。Kx 在调用前明确重放安全性与父预算，在同一实例内计算窗口，避免隐式后台调度。以下阈值、租户和未知写入判定由本模块补充。

方法与装配入口另核对[Resilience4j 的 Spring 配置](https://resilience4j.readme.io/docs/getting-started-3)，对应 RS14。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [RetryResilienceStrategy.cs · IsLastAttempt](https://github.com/App-vNext/Polly/blob/2f2627dd1dc7e28d3112aef375ad55f4152c45fb/src/Polly.Core/Retry/RetryResilienceStrategy.cs#L137) | [RetryResilienceStrategyTests.cs · Retry_RetryCount_Respected](https://github.com/App-vNext/Polly/blob/2f2627dd1dc7e28d3112aef375ad55f4152c45fb/test/Polly.Core.Tests/Retry/RetryResilienceStrategyTests.cs#L195) | `PolicyValidator.cs` 将额外重试数换算为含首次的 MaxAttempts，阻止多层放大。 | RS01 非法次数和无键写入均 0 次调用，RS07 永久拒绝只执行 1 次。 |
| 2 | [RetryHelper.cs · GetRetryDelay](https://github.com/App-vNext/Polly/blob/2f2627dd1dc7e28d3112aef375ad55f4152c45fb/src/Polly.Core/Retry/RetryHelper.cs#L17) | [RetryHelperTests.cs · GetRetryDelay_OverflowWithMaxDelay_ReturnsMaxDelay](https://github.com/App-vNext/Polly/blob/2f2627dd1dc7e28d3112aef375ad55f4152c45fb/test/Polly.Core.Tests/Retry/RetryHelperTests.cs#L194) | `RetryLoop.cs` 采用饱和上限与全抖动，先与 RetryAfter 求最大值再核对预算。 | RS02 延迟上界序列 100、200、400、500、500，501 时停止。 |
| 3 | [RetryResilienceStrategy.cs · ExecuteCore](https://github.com/App-vNext/Polly/blob/2f2627dd1dc7e28d3112aef375ad55f4152c45fb/src/Polly.Core/Retry/RetryResilienceStrategy.cs#L46) | [RetryResilienceStrategyTests.cs · ExecuteAsync_CanceledDuringDelay_EnsureNotExecutedAgain](https://github.com/App-vNext/Polly/blob/2f2627dd1dc7e28d3112aef375ad55f4152c45fb/test/Polly.Core.Tests/Retry/RetryResilienceStrategyTests.cs#L142) | `RetryLoop.cs` 在等待后复查取消和同一键，禁止第一帧后重新建流。 | RS03 三组调用数为 1、1、0。 |
| 4 | [TimeoutResilienceStrategy.cs · ExecuteCore](https://github.com/App-vNext/Polly/blob/2f2627dd1dc7e28d3112aef375ad55f4152c45fb/src/Polly.Core/Timeout/TimeoutResilienceStrategy.cs#L26) | [TimeoutResilienceStrategyTests.cs · Execute_CallerCancellation_EnsureExceptionCarriesCallerToken](https://github.com/App-vNext/Polly/blob/2f2627dd1dc7e28d3112aef375ad55f4152c45fb/test/Polly.Core.Tests/Timeout/TimeoutResilienceStrategyTests.cs#L229) | `Budget.cs` 链接父令牌与宿主定时器，等待迟到结果，保留已确认写入。 | RS04 同时取消返回父 token，迟到成功无第二次调用。 |
| 5 | [CircuitStateController.cs · OnActionPreExecuteAsync](https://github.com/App-vNext/Polly/blob/2f2627dd1dc7e28d3112aef375ad55f4152c45fb/src/Polly.Core/CircuitBreaker/Controller/CircuitStateController.cs#L128) | [CircuitStateControllerTests.cs · Flow_Closed_HalfOpen_Open_HalfOpen_Closed](https://github.com/App-vNext/Polly/blob/2f2627dd1dc7e28d3112aef375ad55f4152c45fb/test/Polly.Core.Tests/CircuitBreaker/Controller/CircuitStateControllerTests.cs#L630) | `Breaker.cs` 采用惰性半开与单探针，按逻辑调用计样本，切换代数屏蔽迟到结果。 | RS05 达 50% 后打开，第 30000ms 只放一人，成功清零。 |
| 6 | [RateLimiterResilienceStrategy.cs · ExecuteCore](https://github.com/App-vNext/Polly/blob/2f2627dd1dc7e28d3112aef375ad55f4152c45fb/src/Polly.RateLimiting/RateLimiterResilienceStrategy.cs#L41) | [RateLimiterResilienceStrategyTests.cs · Execute_LeaseRejected](https://github.com/App-vNext/Polly/blob/2f2627dd1dc7e28d3112aef375ad55f4152c45fb/test/Polly.RateLimiting.Tests/RateLimiterResilienceStrategyTests.cs#L42) | `Admission.cs` 将外部限流租约改写为有界租户 FIFO 和轮转准入，所有结束方式归还同一槽。 | RS06 B1 先于 A3，Active、Waiting 与定时器注册全部归零。 |
| 7 | [CircuitStateController.cs · Dispose](https://github.com/App-vNext/Polly/blob/2f2627dd1dc7e28d3112aef375ad55f4152c45fb/src/Polly.Core/CircuitBreaker/Controller/CircuitStateController.cs#L253) | [CircuitStateControllerTests.cs · Disposed_EnsureThrows](https://github.com/App-vNext/Polly/blob/2f2627dd1dc7e28d3112aef375ad55f4152c45fb/test/Polly.Core.Tests/CircuitBreaker/Controller/CircuitStateControllerTests.cs#L164) | `ResiliencePipeline.StopAccepting` 摘除等待项，Inspect 只暴露进程内快照，重启时清空实例态，外部写入仍需独立核对。 | RS08 另一实例不变，RS09 新实例计数全零，RS13 / F18 在线切换保留在途，未知非幂等调用不重发。 |
| 8 | [RetryAspect.retryAroundAdvice](https://github.com/resilience4j/resilience4j/blob/f1c3be8e79d09c70d457b2f89c3f89d03f1b5720/resilience4j-spring6/src/main/java/io/github/resilience4j/spring6/retry/configure/RetryAspect.java#L104-L119) | [RetryConfigurationSpringTest.testAllCircuitBreakerConfigurationBeansOverridden](https://github.com/resilience4j/resilience4j/blob/f1c3be8e79d09c70d457b2f89c3f89d03f1b5720/resilience4j-spring6/src/test/java/io/github/resilience4j/spring6/retry/configure/RetryConfigurationSpringTest.java#L52-L88) | 具名策略取自闭合装配图，方法只接一个重试所有者，用户 Options 覆盖默认。 | RS14 默认最多三次，显式两次，开路后零次。 |
| 9 | [Resilience4j Spring FallbackExecutor.execute](https://github.com/resilience4j/resilience4j/blob/f1c3be8e79d09c70d457b2f89c3f89d03f1b5720/resilience4j-spring6/src/main/java/io/github/resilience4j/spring6/fallback/FallbackExecutor.java#L24-L40) | [testPrimaryMethodExecutionWithFallback](https://github.com/resilience4j/resilience4j/blob/f1c3be8e79d09c70d457b2f89c3f89d03f1b5720/resilience4j-spring6/src/test/java/io/github/resilience4j/spring6/fallback/FallbackExecutorTest.java#L26-L42) | 保留显式选用兜底的体验，静态泛型委托取代按名反射，保留原管道回执。 | RS15 开路零上游调用，未知结果零兜底。 |
| 10 | [.NET ConcurrencyLimiter.Release](https://github.com/dotnet/runtime/blob/9ab2f025191d4acbd4be4b390ee2054933a535a0/src/libraries/System.Threading.RateLimiting/src/System/Threading/RateLimiting/ConcurrencyLimiter.cs#L246-L278) | [CanCancelAcquireAsyncAfterQueuing](https://github.com/dotnet/runtime/blob/9ab2f025191d4acbd4be4b390ee2054933a535a0/src/libraries/System.Threading.RateLimiting/tests/ConcurrencyLimiterTests.cs#L565-L586) | 对照单实例队列取消和退还。持久分片在调用前等待，单次管道关闭本地等待。 | RS17 两实例可各取一槽，未确认停止时跨实例占用保留。 |

第 1 步冻结计数口径，第 2/4/5/6 步并行。第 3 步在 2 与 4 完成后联合验证，再汇合至 7。回退先停止新请求进入旧实例，等在途回调真正结束后释放资源；恢复旧配置也必须保持已知不安全写入只调用一次，旧等待队列不恢复。
