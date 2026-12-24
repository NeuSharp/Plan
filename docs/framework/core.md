# Core · 手写装配即可独立验收

所有测试先使用手写槽和手动时钟，不等待生成器、AOP、真实宿主或任一上层实现。Kx 目录由本模块独占 `src/Kx.Core/`、`tests/Kx.Core.Tests/`、`tests/consumers/Kx.Core.cs`。模块只提交英文源码、XML 注释、测试和候选包输入。以下编号是计划中的断言。

## M1 合同与负例

1. 按 Design 的 core.md 锁定公开签名。用 `Context/KxContext.cs`、`Context/KxContextLease.cs`、`Context/IClock.cs`、`Context/IIdSource.cs`、`Errors/KxError.cs`、`Errors/KxException.cs` 和 `Composition/` 下按类型同名文件组织。测试项目运行 MSTest，消费者在 net10.0 和 net11.0 都编译。负向编译夹具只作为测试输入，禁止进入生产编译。比较 DTO 可空性和可访问性，不能以签名数量替代。
2. `ContractTests.cs` C01 使用 TraceId `0123456789abcdef0123456789abcdef`。拒绝大写、长度 31/33、全零、非十六进制和空引用。拒绝给 Context 属性赋值、异步跨 await 缓存 KxResolver、Root.Get、以 int 创建槽。分别校验错误所在标记位置与语义类别；另有正确消费者排除错误引用或目标框架不匹配导致的假阴性。断言包依赖集合为空，引用程序集元数据中 Kx.Generation 恰有一个值 1。槽名 null 抛 ArgumentNullException，空串、空白、前后空格、内嵌换行和孤立高代理抛 ArgumentException。含合法代理对原样读回。同根两个名为 worker 的 Singleton 槽各自构造一次，引用不同。
3. `ContextTests.cs` C02 用固定时钟 100 和截止 105，匿名→u/A→Child(default,200) 仍是 u/A、105，原对象匿名。重复 u/A、改 u/B、u/null 补 A 均抛 core.identity_bound。空白、换行、孤立 U+D800 或 U+DC00 均拒绝。合法代理对通过，U+00E9 与 U+0065 U+0301 保持不同，大小写不同的租户不能合并。Child 取 104、null、long.MinValue、long.MaxValue，分别得 104、105、最小值、105。100/104 放行，105/106 抛 core.deadline_exceeded。双方 null 保持无限。用先失败再修复的变异证明不会因漏测而通过。

**C15**　在 `tests/Kx.Core.Tests/PriceBookBoundaryTests.cs` 固定 PriceBook 和 PriceHost 两个外部消费项目输入。前者面向 net10.0、net11.0，唯一业务方法 `int Read(KxContext context, IClock clock)` 检查停止后返回 42。成功次数由调用方记录，不在 PriceBook 存状态。两个项目仅从独立本地源安装候选包，宿主另引用编好的价格库。

**C01 位置记录的公开面。** 在 `KxErrorTests.cs` 使用命名参数和默认 Retryable 构造，解构后按位置核对两个字符串与 false，复制与原值结构相等。两个字符串分别传 null，断言构造失败及参数名。在独立源码尝试 `error with { Retryable = true }` 及分别重写 Code、Message，三处均须 CS0200。用 SDK 11.0.101 的 net11.0 引用集、C# 14 与 15 验过签名夹具。照抄位置参数而不显式定义只读属性时赋值反例编译成功，显式只读后两版均拒绝。派生属性覆盖的 CS0506 均指向 Error。

## M2 实现与单元验收

上下文及错误、槽及缓存、释放器可在公开面冻结后分人并行。合入顺序为 Context → 生命周期与解析 → 释放；测试尽量由独立调用方持有日志。

| 编号与文件 | 操作 | 唯一通过条件 |
| --- | --- | --- |
| C03 `LinkTests.cs` | 父 P 与附加 Q 可取消，传 default、P、Q 到 Child。另经 Link 枚举 P/Q 先后、预取消、同时到期、重复 Dispose；再取消未取消的源。用不支持链接的测试替身覆盖异常分支 | 前两项继承 P，第三项 core.link_required。预取消 P 或 Q 或复用已取消的 P 时 Link 成功，Context 立即可见取消。截止与当前值均为 105，显式 ThrowIfStopped 抛 OperationCanceledException，令牌与 Context.Cancellation 相同，读钟 0 次。lease 不反向取消源，释放后访问抛 ObjectDisposedException。缺能力抛 core.link_unsupported，业务计数 0 |
| C04 `LifetimeTests.cs` | 两个 root，每个两个 scope，每个调用 Get 两次，工厂分别构造 singleton、scoped 和 transient。另给两个同名不同槽、相同槽别名、显式工厂、多实现列表和闭合泛型 | 三种生命期构造数分别 2、4、8。只共享同一槽的预期实例。以引用计数，重写 Equals 的不同实例仍独立 |
| C05 `ResolutionTests.cs` | 先将 Scoped 缓存，再试 Singleton→Transient→Scoped 和 Singleton→Context。加入 A→A、A→B→A、瞬态自环、null 返回、第一次抛错第二次成功、构造中从 scope 再入 | 依次为 core.captive_scope、core.cycle、core.null_service、原异常后成功、core.reentrant。失败后路径为空，后续独立解析可成功；首次成功的子依赖仍归所有者，外层失败不触发二次释放 |
| C06 `OwnershipTests.cs` | D 为异步依赖，B、C 各经不同槽返回同一对象并依赖 D，A 依赖 B/C，A 双接口。另传独立对象但 Equals 相等、同一对象跨活跃所有者 | 释放日志 A.async、B.async、D.async 各一次。相等对象分别释放，跨所有者 core.owner_conflict。每轮 scope 关闭后不会被根缓存继续持有 |
| C07 `ShutdownTests.cs` | 其中两个释放器先后抛 E1/E2，中间一个 await 暂停。停顿期间重复关闭、解析和关闭 root，结束后再次释放 | 依次 core.closing、ObjectDisposedException、core.scopes_active；放行后全部清理，聚合顺序 E1、E2。单错保持原对象。Closed 再次释放不做事，根可继续正常关闭 |

C03 的替身在测试编译变体替换内部双令牌链接工厂；禁止增加公有测试开关。C06 在托管端以 WeakReference 配合隔离栈帧和强制 GC 复查，以计数和活跃表清空作跨宿主主断言。

**C15**　让时钟固定在 1000。无 Root 时分别给截止 1001 和 1000，前者返回 42，后者按 C02 报截止，业务累计一次。把时钟移回 999 但传已取消请求，应保持一次。生产 Core 文件和签名均不新增宿主选项。

## M3 集成与故障

- C08 `InterleavingTests.cs` 用显式放行点交错 A/B 两请求 1000 轮，每轮在第一次读取身份和第二次读取间交换执行权、取消 A、关闭 A。B 从不看见 A 的租户或异常，仍可调用。托管版本再以 32 并发调用竞争同一 Singleton，构造一次。单 reactor 上重放同步重入，禁止依赖线程竞争来覆盖该分支。
- C09 `ScopeBoundaryTests.cs` 用手写流在首项后挂起，提前关闭根失败；取消、break、末项抛错时依次释放枚举器、以链接上下文打开的 scope、外层 lease。scope 释放器挂起时取消 Q，恢复后 lease.Context 可读且已取消；注入释放异常仍关闭 lease，此后读取抛 ObjectDisposedException。独立 DI 调用在操作、scope、root 分别抛 E0/E1/E2 时直接内层异常按原引用依次为三者，不展开嵌套聚合；仅 E0 时原样重抛。丢弃旧实例后在新 root 重放同一任务 ID，检查新 Singleton 与新验证上下文，历史进度只来自持久化替身。另测任务主错与 DI 释放错同时发生时，容器调用方可见有序二者，流内部仍按 Streaming 契约保留读取主错。
- F01 在独立消费者使用 Security 实现重新跑 C02、C03。验证认证失败、已撤销和新请求换租户三路，计数分别为 0、0、1。第一组另验截止。固定 100，先验 A/u 成功，只绑定不调用，子上下文派生截止 200 仍取 105，尝试重绑 B 抛 core.identity_bound，到 105 业务计数 0。另组在 100 重新建匿名入口，按 SEC03 的 document.read、资源 r、read/owner 两项 All，逐路创建独立凭据引用和 verifier。首路无认证结果，第二路重取时已撤销返回 null，第三路按新入口核实 B/u、过期 120、资源归 B 且两项许可，截止 105，在 104 调用一次。故意复用首组的已验证身份必须能检出撤销后额外调用。真实 Security 的回归归联合验收，Core 本身不导入 Security 也不等待它发布。若 F01 改变上下文边界，先修 core.md、C02/C03 和生成器夹具，再复查全部消费者。

C10 `BoundaryTests.cs` 使用同一个导出槽模型，手写代理外层槽依赖一个实际处理器槽。只取槽零构造，第一次 Get 后构造计数 1，再次 Get 仍为 1。换作用域得到新代理，根级时钟仍为同一对象。用另一个 root 复用该槽，验证没有跨 root 共享实例。恢复输入附带不同的 SubjectId、TenantId 和更长的 deadline，拒绝把它们直接绑定回 Core。生成装配等价性由 G10 反向复核，Core 测试不安装生成器。

C11 `OwnerFrameTests.cs` 用 Design 的 H/S/D 图并给每个实例分配可见的递增编号。A、B 使用同一 TraceId 但不同主体。正常关闭的日志精确为 A 的 HA、D2，B 的 HB、D3，根的 S、D1。使第一次 S 在 D1 后抛错，工厂捕获后读取自己的 Context 并创建回退 D2，第二次解析 S 才成功并创建 D3。A 的回退只能读 A，根最终释放 S、D3、D1，A 只释放 D2 与其回退服务。反向让 HA 在登记 D2 后失败，重试时 S 构造数仍为 1，A 的释放顺序为成功 HA、重试 D、D2。四种路径均不能残留路径节点。

C12 `CloseRaceTests.cs` 让 A 的最外层释放器在首次 await 挂起。B 在此窗口取 A 同一可释放实例，断言 core.owner_conflict，原实例释放回调仍只有一次。另一无关槽在 B 中立即可用，A 的缓存命中请求抛 ObjectDisposedException，根仍报 core.scopes_active。放行、关闭 B、关闭根，三次均可完成。托管端再用屏障分别强制 Get 先入和 Close 先入，前者登记并释放一次，后者构造零次。单 reactor 只用显式挂起点，不能阻塞等待另一线程。

C13 `RequestInputTests.cs` 和 `DrainTests.cs` 只引用本模块。用同一槽为 A、B 开域传入不同只读门面。A 连读命中同一对象，B 只见自己的对象，缺省工厂计数 0。同名新槽或普通开域取该槽报 core.input_missing。传 Singleton、Transient、可释放对象均报 core.invalid_input，活动数不增加。重复注入通过 API 形状负编译和内部 TryAdd 失败分支分别验证。Singleton 读取已注入值仍为 core.captive_scope。首个 DrainAsync 后两种 OpenScope 均失败，A 关闭后 B 仍可发起解析。B 的释放器挂起时两次 Drain 均未完成，放行后即使释放器抛错也都完成，错误只给 B 的关闭者。随后根只销毁其自有实例。SDK 11.0.101 双异步释放器探针中外层错误遮住原错，C09 的显式汇合不能简化为两个 await using。

### C14 外部容器借用和逐入口迁移

1. M1 在 `tests/consumers/Kx.Core.cs` 增加独立调用者。固定共享 Client 实现 ICatalog 和 IAsyncDisposable，首次关闭后查价抛 ObjectDisposedException。旧入口与 Core 入口各查 42，均返回 7。ReadOnlyCatalog 仅实现 ICatalog，Lookup 只依赖 ICatalog 和 KxContext，自有异步清理计数器。另编译一个 sealed BadOrder 派生类，以 `base(new KxError("orders.invalid","Invalid order."))` 初始化，私有哨兵仅放只读 Detail。禁止重写 Error 的反例断言 CS0506，位置是派生属性名 `Error`。改成 virtual 后必须检出反例失效。
2. M2 在 `ExternalOwnerTests.cs` 用同一 Client 建两根，每根独立工厂和槽。A 根两请求共用一个门面，B 根有第二个门面。三次 Lookup 各自保留正确主体、三次独立释放。令 A 的第二个请求清理挂起，此时 Drain 未完成，B 和旧入口仍读 7。放行并卸下 A，A 开域失败，B 继续工作。关闭 B 后再次从旧入口读取成功。此刻客户端释放数 0，宿主终止后恰为 1。门面构造总数 2。
3. M3 换新进程，仅将 A 工厂改为直接返回原 Client。关闭 A 后释放数变 1，旧入口失败，测试必须检出。恢复门面后重复正常路径。Lookup 抛 BadOrder 时按 KxException 捕获同一对象，只投影登记码，哨兵和原消息不进入输出。再令其释放失败，依 C09 断言业务异常仍为第一项。M4 只装候选 Core，核对包依赖无宿主和验证库。

**C15**　用同一 Slot、同一 Root 的两个 scope 重放有效与超时请求。Scoped 构造两次，Singleton 一次，两者均只完成一次业务读取。故意把第二次的请求换成第一次未过期的上下文，业务计数必须变成二。另将无行为的同名 Boot 测试桩作为私有依赖植入测试副本，要求还原图检查即失败，不能只查 nuspec。

## M4 发布验收

用只安装候选 Core 的独立消费者运行 C01 正例和 C02–C15 的适用切片，逐目标记录差异。托管、linux-x64 NativeAOT、当前 NetWasm/workerd（N）独立记录。对比直接构造、只带 Context、三种槽深度 1/8/32、有无异步释放四组。固定 10000 次解析，记录实际槽创建数、峰值活跃数量、每次分配、CPU、墙钟、冷启动、压缩字节；托管并发单列。未使用 DI 的 Worker 不得根化生成器、反射扫描、上层模块和宿主 SDK。若链接器不能处理 ref struct 工厂、异步清理或取消链接，阻断对应目标声明，保留最小复现并重跑 C03/C07/C08/C11/C12。

```sh
python3 eng/ci/schedule.py --module core
```

在 Plan 根目录查阅任务顺序。后续产品验收须附 API 差异、负例编译报告、逐用例构造/释放轨迹、宿主特性、包内清单和基准原始样本。不得把此计划的通过条件写成已通过证据。

**C15**　保存各目标的 project.assets.json、包元数据、程序集 AssemblyRef 和消费者输出。Kx 运行时集合均只有 Core，编译器资产中没有 Kx，同目标两种宿主复用同一价格库二进制。当前裁剪及 NetWasm 检查另记录 PriceBook 的真实入口与发布体积，不把托管通过当作发布结果。

## 上游行为与实施映射

唯一主参照为 dotnet/runtime v11.0.1 的 Microsoft DI，先读 [`ServiceProviderEngineScope.CaptureDisposable`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/Microsoft.Extensions.DependencyInjection/src/ServiceLookup/ServiceProviderEngineScope.cs#L84) 与 [`ServiceProviderEngineScopeTests.SharedSingletonIsDisposedAfterDependents`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/Microsoft.Extensions.DependencyInjection/tests/DI.Tests/ServiceProviderEngineScopeTests.cs#L158)。沿用作用域所有者和逆序清理，将运行时类型查找改为静态槽。Trace 和取消直接核对同一提交的 BCL，租户核验、预算和休眠后的重建是 Kx 增补。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [`Activity.CreateFromString`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Diagnostics.DiagnosticSource/src/System/Diagnostics/Activity.cs#L1970) | [`ActivityTests.ActivityTraceIdTests`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Diagnostics.DiagnosticSource/tests/ActivityTests.cs#L512) | 在 `KxContext.cs` 按 32 位非零小写格式校验，Child 只缩减预算，WithIdentity 不允许再次绑定。禁用隐式 Activity.Current 传身份。 | C01 全零与大写均拒绝。C02 截止 105 不被 200 放宽，u/A 改为 u/B 失败。 |
| 2 | [`CancellationTokenSource.CreateLinkedTokenSource`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Private.CoreLib/src/System/Threading/CancellationTokenSource.cs#L842) | [`CancellationTokenTests.CreateLinkedToken_SourceTokenAlreadySignalled_TwoTokens`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Runtime/tests/System.Threading.Tasks.Tests/CancellationTokenTests.cs#L471) | 在 `KxContext.Link` 保留预取消传播，`KxContextLease.Dispose` 只释放自建源，计时交宿主。 | C03 任一路预取消时 Link 返回，ThrowIfStopped 抛 OperationCanceledException，反向取消次数 0。 |
| 3 | [`CallSiteRuntimeResolver.VisitScopeCache`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/Microsoft.Extensions.DependencyInjection/src/ServiceLookup/CallSiteRuntimeResolver.cs#L126) | [`ServiceProviderValidationTests.BuildServiceProvider_ValidateOnBuild_DoesNotThrow_WhenKeyedSingletonInstanceAndScopedShareServiceType`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/Microsoft.Extensions.DependencyInjection/tests/DI.Tests/ServiceProviderValidationTests.cs#L298) | 将按服务键选缓存改为 `KxScope.Get` 按槽对象身份选缓存，同一类型的两个绑定可独立选择寿命。 | C04 两根各两作用域各调用两次，三种构造数为 2、4、8。 |
| 4 | [`CallSiteValidator.VisitCallSite`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/Microsoft.Extensions.DependencyInjection/src/ServiceLookup/CallSiteValidator.cs#L15) | [`ServiceProviderValidationTests.GetService_Throws_WhenScopedIsInjectedIntoSingletonThroughTransient`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/Microsoft.Extensions.DependencyInjection/tests/DI.Tests/ServiceProviderValidationTests.cs#L30) | 在 `KxResolver.Get` 先检查实际所有者再查缓存。把跨瞬态捕获检查扩展到 KxContext。 | C05 预先解析过 Scoped 仍抛 core.captive_scope，错误路径不会污染下次解析。 |
| 5 | [`CallSiteRuntimeResolver.VisitRootCache`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/Microsoft.Extensions.DependencyInjection/src/ServiceLookup/CallSiteRuntimeResolver.cs#L80) | [`CircularDependencyTests.FactoryCircularDependency_DetectedAtResolutionTime`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/Microsoft.Extensions.DependencyInjection/tests/DI.Tests/CircularDependencyTests.cs#L211) | 在 `KxScope.Get` 给工厂调用保留构造栈。全部寿命均拒绝回边，失败弹栈且不发布。 | C05 A→B→A 抛 core.cycle，首次工厂抛错后再调可成功。 |
| 6 | [`ServiceProviderEngineScope.DeduplicateDisposables`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/Microsoft.Extensions.DependencyInjection/src/ServiceLookup/ServiceProviderEngineScope.cs#L327) | [`ServiceProviderEngineScopeTests.SharedSingletonResolvedAsMultipleServices_IsDisposedOnce`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/Microsoft.Extensions.DependencyInjection/tests/DI.Tests/ServiceProviderEngineScopeTests.cs#L137) | 将释放前去重前移到 `KxRoot` 引用登记，首次登记位置不变，另一活跃所有者不得重复接管。 | C06 A、B、D 逆序各释放一次，别名 C 不多释放 B。 |
| 7 | [`ServiceProviderEngineScope.DisposeAsync`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/Microsoft.Extensions.DependencyInjection/src/ServiceLookup/ServiceProviderEngineScope.cs#L162) | [`ServiceProviderEngineScopeTests.DisposeAsync_TwoServicesThrows_DisposesAllAndThrowsAggregateException`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/Microsoft.Extensions.DependencyInjection/tests/DI.Tests/ServiceProviderEngineScopeTests.cs#L112) | 在 `KxScope.DisposeAsync` 逐个 await 后汇总异常，另设 Closing 状态，活动 scope 存续时不关根。 | C07 E1、E2 有序聚合，中途再次关闭报 core.closing，关闭后重放为空操作。 |
| 8 | [`CallSiteRuntimeResolver.VisitCache`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/Microsoft.Extensions.DependencyInjection/src/ServiceLookup/CallSiteRuntimeResolver.cs#L135) | [`ServiceProviderContainerTests.GetRequiredService_ResolvingSameSingletonInTwoThreads_SameServiceReturned`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/Microsoft.Extensions.DependencyInjection/tests/DI.Tests/ServiceProviderContainerTests.cs#L529) | 在 `KxRoot.OpenScope` 与槽发布之间只保留同步门闩，清理在锁外等待。WASM 用显式交错替代线程假设。 | C08 32 路只构造一次，1000 轮 A/B 交错中身份串用为 0。 |
| 9 | [`ServiceProviderEngineScope.BeginDispose`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/Microsoft.Extensions.DependencyInjection/src/ServiceLookup/ServiceProviderEngineScope.cs#L283) | [`ServiceProviderContainerTests.RootProviderDispose_PreventsServiceResolution_InChildScope`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/Microsoft.Extensions.DependencyInjection/tests/DI.Tests/ServiceProviderContainerTests.cs#L334) | 把上游根释放后拒绝解析改为 `KxRoot.DisposeAsync` 在流结束前主动拒绝关闭，重建时不迁移缓存。 | C09 首项挂起时拒绝关闭，流结束按枚举器、scope、外层 lease 顺序清理。C10 新根不复用旧实例。 |
| 10 | [DefaultSingletonBeanRegistry](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-beans/src/main/java/org/springframework/beans/factory/support/DefaultSingletonBeanRegistry.java#L727) | [disposableBean](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-beans/src/test/java/org/springframework/beans/factory/support/DefaultSingletonBeanRegistryTests.java#L57) | 在 KxRoot 区分根持有与请求借用，排空完成后再释放。 | C13 两次等待均完成，跨请求错读和借用对象释放均为零。 |
| 11 | [DefaultSingletonBeanRegistry](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-beans/src/main/java/org/springframework/beans/factory/support/DefaultSingletonBeanRegistry.java#L556) | [DefaultSingletonBeanRegistryTests](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-beans/src/test/java/org/springframework/beans/factory/support/DefaultSingletonBeanRegistryTests.java#L58-L72) | 比对注册和销毁的边界。Kx 只拥有工厂返回的可释放对象，外部宿主以门面借出。 | C14 主机继续使用旧入口，错误归属必须令对照失败。 |
| 12 | [DefaultSingletonBeanRegistry](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-beans/src/main/java/org/springframework/beans/factory/support/DefaultSingletonBeanRegistry.java#L130-L145) | [DefaultSingletonBeanRegistryTests](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-beans/src/test/java/org/springframework/beans/factory/support/DefaultSingletonBeanRegistryTests.java#L28-L54) | 对照显式注册、同一实例复用与关闭后的边界。上下文无需启动容器。 | C15 独立库与两种宿主寿命返回一致，跨请求误用可检出。 |

第 1–2 步与第 3–5 步并行。第 6–7 步以第 3 步的所有权模型为起点，随后合流执行 8–9 和 F01。若生成路径与手写槽行为不等价，保留手写消费者并退回 G10。若链接取消、所有权或异步释放本身失效，阻断该宿主，不以忽略取消或同步阻塞降级。
