# Aop · 从手写管道到静态代理

生产边仅 `Kx.Aop → Kx.Core`。本模块负责 `src/Kx.Aop/`、`tests/Kx.Aop.Tests/`、`tests/consumers/Kx.Aop.cs` 和生成器内的 `Features/Aop/` 及其同名测试目录。手写路径先用 Core 公开合同和记录型策略实现，不等 Security、事务或缓存包。代理特性在生成器基础设施就绪后并行接入。领域实现由外层消费夹具装配。

## M1 合同与负例

此处冻结公开签名、可编译输入、手写预期与变异，不要求插件已交付。M2 执行实际手写管道，M3 验证本特性的真实发射，跨领域真实调用归 F02、F07、F08 和 E02。

1. `Contracts.cs`、`Attributes.cs`、`KxPipeline.cs` 固定了 Design 的 KxCall、KxPhase 数值、delegate、策略、流清理、同步事务能力、Invoke、InvokeAsync、两种 Stream 签名和声明特性。独立消费者在两个目标各编译一次。搭建 `RecordingAdvice.cs`，事件记录包含操作名、阶段、前后顺序、Attempt、身份、异常分类，严禁原始请求体。
2. A01 `ChainValidationTests.cs` 用无步骤、全阶段、同阶段 -1/0/1、32 项验证合法输入。分别注入顺序倒置、相同相位同序号、未知值、空项、两次 Resilience/Transaction 和第 33 项。确认 aop.invalid_chain，步骤和目标调用均为 0。传入已取消上下文，目标调用仍为 0。
3. 创建 `Features/Aop/ProxyDiagnosticsTests.cs` 的正负声明源文本，按 A07 表中定位建立预期，构建项目不直接引用尚未生成类型。替身事件日志和输入变异必须能独立识别切错顺序、吞掉错误和重复释放。

A12 `TransactionCapabilityTests.cs` 用只返回 next() 的普通同步策略。User 槽通过，移到 Transaction 后生成器只报 KXAOP003 于 typeof，手写调用抛 aop.invalid_chain，连外层 Trace 都未进入。改为异步或流优先只报 KXAOP005。再换为实现 IKxSyncTransaction 的记录型适配器，IsAvailable=false 时生成成功，手写和代理调用均拒绝且零写入。切为 true 后运行 A01、A02、A04 的全部同步事务正例，再切回 false 复用原代理仍拒绝。F02 复测拒绝边界。E02 使用真实同步事务，初值 7，写 9 后抛 E，回滚保留同一 E，重建读取 7。再正常提交并重建读 9。

**A17**　在 `tests/Kx.Aop.Tests/QuoteBoundaryTests.cs` 冻结 IQuote、Positive、目标及手写入口，分别记录策略和目标次数。最小输入只有 Core、Aop，测试中手写 IClock，禁止引用 Testing 模拟生产依赖。

## M2 管道实现

- `Invocation/SyncChain.cs` 和 `Invocation/AsyncChain.cs` 共用 `ChainRules.cs`，先实现展开、逆序退出、短路，再加入 next 的一次性标志、异步任务监管、预算 Link。每次调用创建独立游标，禁止复用上一调用的栈和令牌。
- A02 `OrderTests.cs` 以 Trace、Security、Validate、Idempotency、Cache、Resilience、Transaction、User 和目标组成同步链。期望日志先按此序进入、一次目标、逆序离开。另跑异步链移除 Transaction。缓存命中时最后一层 Cache；授权拒绝和输入失败时 Cache 读取均为 0。两条错误路径留下同一个异常对象。Trace 只结束一次。
- A03 `ReentryTests.cs` 让目标通过 this 调第二方法，再由独立对象通过代理调第二方法，分别只观测 1 和 2 次入口。并发 A/B 共享策略，交换放行顺序，日志互不污染。策略不调 next 正常返回报 aop.missing_next；重复、并发、离开后再调报 aop.invalid_next；故意丢弃未完成 Task 必须等目标清理后报 aop.unjoined。不允许产生第二个目标副作用。
- A04 `ReplayTests.cs` 写入替身前两次抛瞬态错误，第三次成功。开启 replaySafe 且授权一次、校验一次、Resilience 一层时，事务日志为 begin1/rollback1、begin2/rollback2、begin3/commit3，缓存只发布一次。关闭许可后第二次 next 失败且无 begin2。将 Q 的取消注入第一次尝试的额外令牌，P 仍未取消。超时但副作用未知时用不重放策略，目标计数 1。
- A05 `Invocation/AdvisedStream.cs` 实现显式枚举器。`StreamTests.cs` 用空流、两项流、永不完成直到令牌取消的流，覆盖未开始释放、首项后 break、第二次枚举、交叠 Move、取消与预算同时到达。期望对应空轨迹、Abandoned、aop.consumed、aop.busy 和 Canceled。注入第二个 Enter、取源、首个 Move、Current、末次 Move、源 Dispose、逆序 exit 错误。验证仅进入成功者退出一次、源先于 exit、lease 最后、原始错误不被覆盖。无限源只监听 GetAsyncEnumerator 的令牌，用屏障确认已进入 Move，分别单独取消独立父源、枚举源。两次均应在测试超时前收到携带链接令牌的取消，目标与步骤持有同一链接上下文，逆序清理一次、终态 Canceled。变体只传枚举令牌时，父取消后源仍挂起，测试先记录失败再取消枚举源收尾。SDK 11.0.101 双源独立等待探针已复现上述差异。

**A17**　同一个目标依次读 7、0 和已取消的 7。返回 42、拒绝非法编号、按 Core 停止，策略进入 2 次，目标 1 次。换成无步骤的手写链只跑 0，目标返回 42 并多执行一次，证明断言能区分漏装。改用缺失策略的对照后，最初的合法链仍拒绝 0，目标总次数保持 2。

## M3 代理与跨模块故障

Aop.M2 自身手写测试可以先执行，完成门还要等 generators.M2。Aop.M3 启动时递归核验这一完成条件。推迟驱动交付时必须停在 M2 完成门，禁止以签名桩签收代理。实际 KxOutputs 注册 Proxy 单元及名称声明，统一 Seal，按 CanEmit 发射和撤销。

A06 `Features/Aop/ProxyEmitter.cs` 读取用户接口和特性，生成代理构造器、各方法强类型调用和静态阶段顺序。用手写实现、手写管道和生成代理运行 A02–A05 同一输入。void、普通值、可空引用、Task、Task<R>、ValueTask、ValueTask<R>、流逐一执行。用只能取一次结果的 ValueTask 源验证包装不重复消费。由 scope 提供同一份可释放策略，重复调用后仍存活，关闭 scope 时仅一次异步释放。跨程序集引用公开接口，由接口库的 public 工厂创建 internal 代理。应用直接引用代理类的负例必须因访问级别失败。删除工厂只在方法体出现的生成类型引用后，接口库仍可单独编译。

A06 对 Design 所列三组自动策略分别建立最小 v1 运行库桩和选中声明输入，当前驱动只注册本地特性，外部合成类型用签名桩和已登记提供者夹具。每组各删除或改变一次实际调用的返回值（例如把 RunAsync<R> 改为 Task<R>），仅命中该策略的接口在请求特性上报 KXGEN002，撤除该代理及直接依赖，邻接 IQuote 保持。修复后源码与干净构建一致。未声明策略的程序集不得索要这些引用。F02 以真实 Boot BT03、Aop 和 Resilience 复跑 RS14，默认 3 次、显式 2 次、开路 0 次，错误保留，Never 误配在就绪前失败。另以真实 VAL09、CA11 复验校验一次、失效首错不重复提交和接收器仅报告一次。

A13 `ClosedAdviceOrderTests.cs` 在 ITarget 的三个不同名方法分别用 `Guard<Demo.B>`、`Guard<Demo.A>`、`Guard<Demo.A>`，其中 `Guard<T> : IKxAdvice<T,int>`。改排为 A、A、B，发射器及公开工厂的参数依旧为 `(ITarget, IClock, Guard<Demo.A>, Guard<Demo.B>)`，原工厂不改即可编译。scope 只解析两份策略，两个 A 方法共享实例，B 只进入 B 策略。F07 在真实编译器包消费者复跑。

A07 对合法程序集逐次单点变异，定位到最小语法片段，错误数 1。修正后恢复代理，其他接口输出逐字节不变。

| 变异 | 诊断 |
| --- | --- |
| 继承接口或重复 operation | KXAOP001 |
| ref、泛型、同名重载、漏上下文或 Task 包流 | KXAOP002 |
| `typeof` 指向抽象类或不同 R 的策略 | KXAOP003 |
| 同阶段同序、33 项或两个重试阶段 | KXAOP004 |
| Task 套 Transaction、流套 Cache 或回放 | KXAOP005 |
| 已存在同名代理类 | KXAOP006 |

F02 联合集成由本模块持有场景。一个已填充缓存的键对未经授权者拒绝，再以有权主体发送无效 DTO，最后有效请求缓存未命中。依次核对 0/0/1 次缓存读取，合计目标 1 次，Trace 结束 3 次。由外层 Trace 包住真实 SecurityGate，授权后才开 scope，并运行实际 Validation、Cache、Resilience。禁止测试使上述包反向依赖 Aop。E02 合并 F02、F10 等结果后，另在真实 DO 同步事务夹具中将目标写后抛错，重建后读取旧值。此项不作为独立 M3 或 F02 的前置。没有真实事务能力的适配器在入内前拒绝该绑定。

A08 独立阶段只使用版本 1 的标记与绑定签名夹具。F07 以真实 RPC、Security 与两套传输重跑，不要求 Aop.M3 先安装它们。

A08 `CrossContractTests.cs` 将 `[RpcService("catalog",1)]`、`[KxProxy("catalog.v1")]` 和操作 `[RpcOperation("find","GET")]` 写在同一用户声明的接口与方法上。顶层公开接口加 [AccessSurface]，方法为 `[PublicAccess("catalog.v1.find")] Task FindAsync(OrderKey input,KxContext context)`，另声明 `public sealed record OrderKey(long Id);`。F07 用 RpcGenerate 分别选中 Http、SignalR，期望 RPC、Security 与 Trace 全部使用 catalog.v1.find。只改 KxProxy 前缀或合法授权标识时各得 KXAOP007。将合法语法但错误的前缀 catalog.v2 与非法动词 PATCH 叠加。独立夹具的 RPC 原始合法位为 false，零 007，联合验收仅 KXRPC003。只改回 GET，精确一条 KXAOP007 于 KxProxy。前缀复原后改成 [RequireAccess("catalog.v1.find")] 且权限为空，联合仅 KXSECURITY002。恢复 [PublicAccess("catalog.v1.find")] 后重新发射。再撤下 AccessSurface 和方法权限标记，使用显式手写授权表，保留完全相同的入口 ID 与一次验证。

A08 再用 `[RpcService("order_api",1)]`、`[KxProxy("order_api.v1")]` 和同一 find 操作，授权表使用 `order_api.v1.find`。生成应无诊断，HTTP 路径为 `/rpc/v1/order_api/find`，Hub target、代理 Operation 和授权表逐字相等。仅将代理改成 `orderapi.v1` 时，在 KxProxy 上报一次 KXAOP007，不生成该代理。

在组合夹具 `AuditUsageTests.cs` 重跑以下三组。以固定 TraceId `00000000000000000000000000000001` 调用 `order_api.v1.find`，核对每条回调的两个字符串。每组分别开关诊断采样，结果应相同。独立阶段使用签名夹具，F02 才由外层测试工程引用真实 Usage 存储，Aop 保持单一依赖。

| 用例 | 输入 | 审计与资源观测 |
| --- | --- | --- |
| A02 | 分别拒绝授权、校验失败、复用幂等结果、命中缓存。入口已挂 Trace，代理不再挂载 | 每次恰好一条，依次 Failed、Failed、Completed、Completed。目标供应商派发 0 次。另让回调抛错，原拒绝异常或成功值保持，回调不重调 |
| A04 | 单独运行无事务的异步只读链，受控供应商前两次响应为可重试错误，第三次成功。供应商逐次确认 request/count 为 1，EventId 为 d1、d2、d3，时间为 100、101、102 ms。重送 d2 的原始观测 | 审计仅 Completed 一次。相同 Meter 下三次 Inserted、一次 Duplicate，数量合计 3。另跑一次已派发但用量缺测且不可重放的失败，审计一次 Failed，Quantity 为 null。让采集端失败时标记快照不完整，派发次数不变 |
| A05 | 独立代理的流未开始即释放、读一项后 break、取消后再次 Dispose | 分别为 0 次、一次 Abandoned、一次 Canceled。流的每个元素和重复 Dispose 均不追加审计 |

A09 `JoinRaceTests.cs` 同一策略保存 next，先在目标的同步前缀中重入，后在目标挂起期间重入，最后在代理完成后调用。三次均为 aop.invalid_next，副作用始终只有一次。第二组由外层抛 E1、内层等闸门后抛 E2，开闸前代理不能完成，开闸后保留 E1 引用，E2 已观测且 lease 已释放。外层改为直接成功则报 aop.unjoined。内层改为立即完成且外层只保存任务未等待，运行时不推断漏等，返回既定值。直接返回 next 产生的 Task 必须得到正常目标值。

A10 `AttemptBoundaryTests.cs` 用 replaySafe 的只读操作和单一 Resilience 测试策略，固定时钟 100，父截止 200，第一次尝试缩到 110 后仅取消 Q1，第二次缩到 150 且 Q2 未取消。外层 Attempt 始终 1，内层依次得到 (1,110)、(2,150)，父令牌保持未取消。通过 F02 重跑熔断已开、准入满和第三次成功，前两者保留原领域错误、目标计数零，不报 missing_next。直接对无标记方法传预取消令牌，目标零调用。手写异步步骤插入 Transaction、手写流插入 Cache 均拒绝，零 Enter。

A11 `StreamSnapshotTests.cs` 在 Stream 返回后清空调用方步骤列表，首次拉取仍进入原先两个策略。源 Current 自增一次，外层读取两次得到相同值且源计数仅 1。源正常结束后 Dispose 抛 E1，内层 Exit 抛 E2，外层必须看到 Failed 和同一 E1，最后抛 E1。改成在 Move 内抛与当前令牌无关的取消，终态为 Failed。只有关联令牌确已取消的路径记 Canceled。先 Dispose 后尝试 Move 返回 false，不能重新打开源。

A14 `StreamCleanupReportTests.cs` 在手写 Stream、含流代理上均显式注入接收器，断言每条记录的 Operation、TraceId 与分类。空链 Move 抛 E1、源 Dispose 抛 E2，调用方收到同一 E1，仅报一次 aop.source_dispose_failed。A11 的耗尽路径只报一次 aop.exit_failed。再让 Move、源释放和内层 Exit 依次抛错，报告依次为源释放和退出失败。接收器自身每次抛 E3 仍须逐项尝试，外层得到首错，lease 后才关 scope，重复释放无新增记录。仅源释放失败时该错为主错，报告数 0。原签名调用也保留主错。F02 在流组合夹具复验。

A15 `OrderReaderConsumerTests.cs` 独立消费 Design 的 IFind、Find 和 Positive。以记录型替身计数，手写管道和实际代理各运行 42、0、预取消，依次返回 42、orders.invalid_id、原令牌取消，目标次数 1、0、0。增加另一代理作为内部依赖，交错两个租户，外层进入、内层进入、内层离开、外层离开的操作名及身份不串用。仅手装组不安装插件。F07 再加 UseService 和真实策略，检查同一 scope 的代理复用、验证单次和自动阶段冲突 KXBOOT005。

### A16 自调用迁移与绕过检验

- M1 在 `ProxyBoundaryTests.cs` 建旧目标实现 IFind 并另带 Preview，在 Preview 内执行 `((IFind)this).Read(id, context)`。先用手写转发类重现。给每次目标 Read 和 Positive.InvokeAsync 各加一个计数。输入 0 仍进目标，计数 (目标,策略)=(1,0)，这是必须被测试检出的失败样本。将显式转换改为隐式 this，结果相同。
- M2 按 Design 拆分 Preview。使用不同目标和相同输入，分别经直接代理接口、Preview.Run 调用，独立清零。42 返回 42 且 (1,1)，0 得原 orders.invalid_id 且 (0,1)，预取消 (0,0)。活动上下文同 trace、租户与截止，目标收到的预算不变。再把原始 Find 错接给 Preview，0 恢复为 (1,0)，该对照必须失败。只测返回值无法签收。
- M3 手写包装和签名夹具使用同一断言，F02 复跑生成代理和实际装配。F08 将两处 this 写法交给 N14，拆分前只得 KXANA003，拆分后无绕过警告。未装分析器也必须通过计数断言。M4 按 A15 重跑正常、无效和取消三组样本，回退只允许保持同一断言的手写入口。
- 2026-12-24，SDK 11.0.101 独立手写探针把 Read(0) 放在转发对象的 Again 调用内，再直接从包装接口调用。前者实际进入目标一次、策略零次，后者被拒且目标计数不增加。该探针未运行 Kx 代理。

**A17**　在 `tests/Kx.Generators.Tests/Features/Aop/QuoteBoundaryTests.cs` 用 Aop 最小引用夹具重放声明。仅应新增带 BCL GeneratedCode 标记的 IQuoteProxy 及协议固定标记，构造顺序为 target、clock、positive，零 Boot、Cache、Validation、Data、Security 符号引用。策略闭合类型不对报 KXAOP003。删掉代理标记后继续调用代理必须编译失败，不能残留旧树。真实包在 F02 复测。

## M4 发布验收

```sh
python3 eng/ci/schedule.py --module aop
```

该命令在 Plan 根目录查阅任务顺序。后续产品验收时，对无代理、手写、生成三种装配以相同输入运行 0、1、8、32 个合法步骤和 10000 项流；测代理构造、同步每次分配、异步挂起、拒绝短路、流首项/末项、峰值在途项和压缩增量。Worker 验证无 Roslyn、ASP.NET、运行时发射程序集和无关策略。以包执行托管、NativeAOT、当前 NetWasm/workerd（N），逐目标保留编译诊断、阶段日志、主异常分类、包清单和基准，缺一项不得声称该目标合格。

**A17**　将两个消费者从空缓存还原，核对包、运行时引用与实际次数，代理消费者唯一新增的 Kx 编译资产是 Generators。逐目标运行手写与生成入口，删掉所有编译插件仍能重新构建手写入口。任一结果或依赖偏差阻断对应路径。

## 上游行为与实施映射

唯一主参照为 Spring Framework 主线 6774ccd8 的 Spring AOP。先读 [`ReflectiveMethodInvocation.proceed`](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-aop/src/main/java/org/springframework/aop/framework/ReflectiveMethodInvocation.java#L144) 与 [`AbstractAopProxyTests.multiAdvice`](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-context/src/test/java/org/springframework/aop/framework/AbstractAopProxyTests.java#L1247)。保留调用栈和通知次序，改为 C# 显式接口与强类型委托。下表中的 await、流终止和 RPC 操作标识是 Kx 的扩展验收，上游同步代理用例不能直接证明这些行为。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [`DefaultAdvisorChainFactory.getInterceptorsAndDynamicInterceptionAdvice`](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-aop/src/main/java/org/springframework/aop/framework/DefaultAdvisorChainFactory.java#L47) | [`AbstractAopProxyTests.cannotAddInterceptorWhenFrozen`](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-context/src/test/java/org/springframework/aop/framework/AbstractAopProxyTests.java#L724) | 把运行时筛选前移到 `ChainRules.cs` 和 ProxyEmitter，构造时冻结顺序和容量，禁止动态追加。 | A12 缺少事务能力零进入。A01 第 33 项或重号均在调用前报 aop.invalid_chain，零目标调用。 |
| 2 | [`ReflectiveMethodInvocation.proceed`](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-aop/src/main/java/org/springframework/aop/framework/ReflectiveMethodInvocation.java#L144) | [`AbstractAopProxyTests.beforeAdviceThrowsException`](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-context/src/test/java/org/springframework/aop/framework/AbstractAopProxyTests.java#L1281) | 在 `SyncChain.cs` 逐层进入，前置失败不访问内链。外层 Trace 在退出时关闭。 | A02 未授权或无效输入均读缓存 0 次，命中时不进入目标。 |
| 3 | [`ReflectiveMethodInvocation.getProxy`](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-aop/src/main/java/org/springframework/aop/framework/ReflectiveMethodInvocation.java#L108) | [`AbstractAopProxyTests.reentrance`](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-context/src/test/java/org/springframework/aop/framework/AbstractAopProxyTests.java#L281) | 在 `AsyncChain.cs` 隔离本次调用游标，经过代理才拦截，this 自调用不补织入。 | A03 内部调用仅 1 次入口，通过代理为 2 次。未等待内部 Task 报 aop.unjoined。 |
| 4 | [`ReflectiveMethodInvocation.invocableClone`](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-aop/src/main/java/org/springframework/aop/framework/ReflectiveMethodInvocation.java#L192) | [`AbstractAopProxyTests.cloneInvocationToProceedThreeTimes`](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-context/src/test/java/org/springframework/aop/framework/AbstractAopProxyTests.java#L994) | 在 `KxPipeline.Invoke` 仅准许已证明重放安全的 Resilience 步骤重复建立内层调用，各次独立事务。 | A04 两次回滚后第三次提交，缓存发布一次；撤销重放许可后无第二次 begin。 |
| 5 | [`AfterReturningAdviceInterceptor.invoke`](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-aop/src/main/java/org/springframework/aop/framework/adapter/AfterReturningAdviceInterceptor.java#L44) | [`AbstractAopProxyTests.afterReturningAdvisorIsNotInvokedOnException`](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-context/src/test/java/org/springframework/aop/framework/AbstractAopProxyTests.java#L1360) | 将成功通知从普通返回扩展到 `KxPipeline.InvokeAsync` 真正完成，失败保留原错，ValueTask 只消费一次。 | A13 同定义不同闭合策略的参数顺序恒定。A06 手写与生成路径轨迹相同，双接口策略只异步释放一次。 |
| 6 | [`JdkDynamicAopProxy.invoke`](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-aop/src/main/java/org/springframework/aop/framework/JdkDynamicAopProxy.java#L153) | [`AbstractAopProxyTests.declaredException`](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-context/src/test/java/org/springframework/aop/framework/AbstractAopProxyTests.java#L397) | 将 finally 中的资源归还扩展到 `AdvisedStream.cs` 的枚举终态。先释放源，再逆序退出，再释放令牌。 | A05 首项后 break 为 Abandoned，未开始释放无进入记录，A14 清理次错有序报告且不覆盖主错。 |
| 7 | [`ReflectiveMethodInvocation.invokeJoinpoint`](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-aop/src/main/java/org/springframework/aop/framework/ReflectiveMethodInvocation.java#L178) | [`AbstractAopProxyTests.overloadedMethodsWithDifferentAdvice`](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-context/src/test/java/org/springframework/aop/framework/AbstractAopProxyTests.java#L1075) | 在 `ProxyEmitter.cs` 生成直接调用。上游区分重载，Kx 拒绝同名重载并按 RPC 声明统一入口 ID。 | A07 重载只报 KXAOP002。A08 FindAsync 映射 catalog.v1.find，错误前缀只报 KXAOP007。 |
| 8 | [ReflectiveMethodInvocation.proceed](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-aop/src/main/java/org/springframework/aop/framework/ReflectiveMethodInvocation.java#L144) | [oneAdvisedObjectCallsAnother](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-context/src/test/java/org/springframework/aop/framework/AbstractAopProxyTests.java#L236) | 代理嵌套时只用显式 Context，内外层的 next 独立。 | A15 两个请求各自恢复原操作及身份。 |
| 9 | [JdkDynamicAopProxy](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-aop/src/main/java/org/springframework/aop/framework/JdkDynamicAopProxy.java#L207-L208) | [AbstractAopProxyTests](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-context/src/test/java/org/springframework/aop/framework/AbstractAopProxyTests.java#L316-L324) | 复现自调用绕过并拆为独立服务，接口强转也必须能发现。 | A16 对照目标与策略的实际进入次数。 |
| 10 | [ProxyFactory](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-aop/src/main/java/org/springframework/aop/framework/ProxyFactory.java#L60-L64) | [ProxyFactoryTests](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-aop/src/test/java/org/springframework/aop/framework/ProxyFactoryTests.java#L62-L78) | 保留独立代理和逐策略调用计数，Kx 用不可变步骤替代运行中增删通知。 | A17 断言只有显式策略参与，既有手写消费者不变。 |

第 1 步冻结规则后，并行实现第 2–4 步的调用链、第 5–6 步的终止协议和第 7 步的声明负例。最后对比三条路径并跑 F02。代理失配时退回相同顺序的手写管道，授权、事务或资源释放任一断言失败都阻断入口，禁止直接放行原对象。
