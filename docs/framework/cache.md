# Kx.Cache · 实施与 TestSpec

F06 的跨模块样本由本模块在 M3 定义，先用受控替身跑通。实际联合验证独立按 [联合用例表](gates.tsv) 和调度图执行，不给主包增加其他参与方的运行时依赖。

主包只依赖 Core，内存提供者独立交付。KV 等待 ICfKv 契约可消费后独立接入，不能拉入主包。后续测试一律以显式测试时钟及受控完成顺序驱动。

## M1 合同与边界样本

M1 只冻结公开签名、输入和手工预期，执行性断言在 M2 跑主包与 Memory，M3 另跑 KV 桥。

1. 由 `src/Kx.Cache/{Contracts,CacheKey,CacheFrame}.cs` 持有 Design 定义的公开签名、物理键和帧。不允许以运行时反射推断类型。建立 `tests/Kx.Cache.Tests/{Keys,Frames}Tests.cs` 和 `tests/Kx.Cache.Memory.Tests/{Local,Flights,Composition}Tests.cs`，包含故意返回引用的测试 codec、可计数 loader 和可用屏障。
2. CA01 对 Region=profile，TypeId=v，Schema=1，TenantId=A，SubjectId=u，Id=x，默认键精确为 `kx1|profile|v|1|0|41|75|78`。改变租户大小写、主体、类型或 Schema 任一项均 miss。Tenant 键只在同租户跨主体命中。匿名 Subject、空租户 Tenant、带身份 Public 各报 cache.scope。含分隔符和不同 Unicode 组合不碰撞，字段 ["ab","c"] 与 ["a","bc"] 编码不同，null 和空串不同。以 Region 长度调出 512 与 513 字节物理键，后者报 cache.key，底层 0 调用。
3. CA02 写入时间为 1000，TTL=1，1999 仍命中，2000 为 miss 且删除。另测回拨到 999、溢出、TTL=0、86401，KV 的 59 与 60。总帧长度 65536 可存，65537 报 limit。用独立逐字节向量核对大端时间值、非法魔数、短帧、倒序时间和非法载荷。值 0、false 必须 Found=true，解码空值报 corrupt。

## M2 本地加载与失效

- `src/Kx.Cache.Memory/{MemoryCache,EntryIndex,PendingLoad}.cs` 先实现字节所有权及 LRU，再实现加载登记、加入、替换和 finally 清理。CA03 同一上下文 20 个同键并发读取，仅运行一个 load，结果对象各自独立。两次同租户不同上下文的读取同时遇到未完成加载，各用自己的 load，只有登记者回填。分别令 load 抛错、取消、过期，所有等待者见对应失败，字典与活跃计数归零。第 33 个并行 load、同一上下文不同 TTL 加入在途加载或超过 32 个附加等待者均报 busy。
- 由 `src/Kx.Generators/Features/Cache/` 发射 CacheId 函数，在 `tests/Kx.Generators.Tests/Features/Cache/` 用 [null,"é",false,12] 得到 `-1:2:é1:02:12` 的独立对照，将手工与生成键交叉读写。空清单和不可读属性分别验证 KXCACHE001、002。只调换源码属性次序不改变生成物。
- CA04 固定先后顺序为启动 L1、Remove、启动 L2、完成 L1、加入 L2、完成 L2。断言 L1 不得覆盖或清除 L2，随后只读到 L2。第二条时序为启动 L1、显式 Put(P)、GetOrLoad、完成 L1、再次读取。两次都得 P，新的加载次数 0，L1 仅交付其原等待者。容量 2 时写 a,b，读 a，写 c，b 被淘汰。字节上限单独触发淘汰，单项过大不得驱逐旧数据。修改第一次命中的 DTO 后再读，数据仍为原值。
- CA05 组合应用中先填充受保护键，权限或验证失败时缓存读数 0，授权通过命中时目标调用数 0，未命中时目标调用一次并在成功后回填。业务提交失败不得驱逐，已提交后驱逐失败不得重放写入。故障只记载静态类别，不泄露键值。

### CA08 线格式金样与变异

在 `tests/Kx.Cache.Tests/FrameVectorsTests.cs` 以**字面量**固定下列帧，不能先调用被测写入器再把输出充当预期。逐个核对键、帧、Decode 次数、读结果和宿主提交次数。

```text
profile-v1  kx1|profile|v|1|0|41|75|2d313a323ac3a9313a30323a3132
json60      4b58433100000000000003e8000000000000ee487b226e223a2239303037313939323534373430393933227d
bytes1      4b58433100000000000003e800000000000007d000ff
empty1      4b58433100000000000003e800000000000007d0
```

M2 先用手写载荷跑主包和 Memory。F28 再使用已有的 `tests/Kx.Cache.JsonConsumer/`，直接引用 Kx.Core、Kx.Cache、Kx.Serialization、私有 Kx.Generators 和 Kx.Cache.Memory 编译 Counter 与 Filter。仅移除第五项且检查无传递 Memory 时，构造 MemoryCache<Counter> 处必须编译失败，恢复后以 Counter.JsonCodec 构造 CounterCodec。生成端写 9007199254740993L，独立手写端以十进制字符串精确读回，再以手写端输出让生成端读回。两次载荷逐字节对照 json60 去掉 20 字节头的内容。Version=2 或 TypeId=w 的受控 IJsonCodec 均使构造失败，缓存 I/O 为 0。此工程不并入主包或 KV 桥。

- json60 对应 Design 的 Filter、Counter 示例。独立带 JSON 的消费者写，纯缓存测试只断言传递给 codec 的 24 字节；换手写 codec 读，再反向写读。预期 44 字节完整帧。内存 maxBytes=96 成功，95 报 cache.limit。KV 仅一次 Put，expirationTtlSeconds=60，60999 命中，61000 miss。bytes1、empty1 使用 TypeId=raw 的字节复制 codec，TTL=1，分别得到 [0,255] 与长度 0 的非空数组。两者在 KV 读路径因低于最短 TTL 拒绝。
- 逐个把 json60 截为 0..19 字节、把第 3 字节从 31 改为 32（十六进制，索引从 0 开始）、把第 19 字节加一、交换两个时间段、令写入为 Int64.MinValue 且过期为 Int64.MaxValue，预期 cache.corrupt，Decode 0 次。删除最后一个字节、追加第二个 JSON 值、重复 n、把 n 改为数值或超出 Int64，时钟 1000 时均 corrupt 且 Decode 1 次。将同一坏载荷的时钟改为 61000，预期 miss，Decode 0 次。损坏路径不得额外发起写入和删除。
- CA01 固定 profile/v/1、A/u、Subject，Id 为 244 个 x 时键长 512；Region 改为 profile2 时为 513，报 cache.key。Id 为 U+00E9 和 U+0065 U+0301 时末段分别为 c3a9 与 65cc81。孤立代理项在 Get、Put 和 Remove 均应为 cache.key 且无宿主 I/O。两种不同 T 尝试复用同一三元组、把 TypeId=v 改成 w 或在 Schema=1 时注入 Version=2，组合根均须启动失败，缓存读写计数为 0。

## M3 云适配与跨模块验证

`src/Kx.Cloudflare.Cache/KvCache.cs` 接入 Runtime，`tests/Kx.Cloudflare.Cache.Tests/` 以逐次记录调用的 ICfKv 实测 KV 桥。workerd 和隔离云命名空间另在联合验收运行。

| 场景 | 必须观察的结果 |
| --- | --- |
| CA06 模拟跨位置滞后，创建后仍 miss，删除后仍见旧帧 | 明确报告 Eventual。到内嵌过期时刻后返回 miss，版本化新键不可解码旧值。记录真实部署观测分布，不以任意固定等待时长证明一致 |
| CA07 provider 读取中断、Put 后确认丢失、取消先发生 | 确认失败时 cache.unknown，零自动重写；读取 provider 失败只允许一次经授权的无副作用回源。预取消时宿主调用数 0；正常读写删各一次 |
| F06 对同一 Id 在租户 A 挂起加载后失效并重发，租户 B 的 provider 局部故障 | 旧 A 无权发布，B 只得 B 数据或明确失败。切换配置版本使新 Schema 的缓存为空，身份复验先于任何命中。两端分别记录声明一致性 |

### CA09 并发与取消的精确结算

1. M2 在 `FlightsTests.cs` 让同一上下文的 1 个登记者与 32 个附加等待者同时读取，下一位立即 busy。屏障释放前 load=1、Decode=0，释放后 Encode=1、Decode=33，返回 33 个独立 DTO。令加载者试读失败，所有已加入者得 corrupt，缓存仍为空，后续可重新加载。同键另一个请求绕过登记，先完成 B 后完成 A，仅 A 入缓存，B 的 DTO 修改不影响 A。令 32 个登记分别 Remove 但不结束加载，第 33 个仍 busy，结束一项后才准入。
2. 在 `LocalTests.cs` 暂停过期项的按引用删除，显式写入 P 后恢复，P 不被删除且重新查找命中 P。另在加载期间 Put 一个超过预算的值，Put 得 limit，旧加载仍能发布。命中键携带 TTL=0 调 GetOrLoad，得 ttl，Decode 和 load 均 0。把 Schema 从 1 切到 2，版本 1 的挂起加载在切换后完成，只填版本 1；按对象版本 8 回滚读旧 Schema 时不能命中对象版本 7。
3. M3 在 `tests/Kx.Cloudflare.Cache.Tests/SettlementTests.cs` 注入 transport+NotSubmitted、denied+NotSubmitted、SubmittedUnknown 和正常完成后父取消。写删分别得可重试 provider、不可重试 provider、unknown、成功，提交均只尝试一次。读遇前两类的授权回源次数为 1、0，回源后无自动 Put。再对 Get、Put、Delete 各注入 transport+SubmittedUnknown，端口各调用 1 次。Get 为 cache.provider/true，启用回源时仅作 1 次查询。写删均为 cache.unknown，补发 0 次。读过程中父取消只传播原取消。每次归还环境前在途数 0，已发出写入未结算时不得提前归还。与本地测试分档记录，不把桩结果记作真实绑定测量。

### CA10 与 F06 版本和租户隔离

1. 在 `CompositionTests.cs` 保留 CA08 的 52 字节键，另测 profile_live。对象版本 8 的 A/u 键长 63，末尾追加 313a38。让同一上下文的两人加入一次加载，权威版本为 8，读值替身却返回 (7,70)。两人均得 app.version_conflict，Encode、剩余登记和活动数均 0。KV 显式填充同测，Put=0。再给 (8,80)，一次加载后命中 80。保留版本 7 的键（尾缀 313a37，值 70），Schema 切 2（另登记相符的 v/2 codec）必须 miss，再回到 1 重新取版本 8，只能命中 80。无法取版本时缓存读写为 0。
2. F06 在本地挂起 A 的版本 7 加载，提交更新后 Remove，按版本 8 重发，最后释放旧加载。旧读者可获 70，旧登记不得发布，后读仅 80。另按 CA04 在同一物理键撤销重发以隔离版本变化的影响。KV 单测旧写迟到，仅要求版本隔离并记录 Eventual。B/u 使用同一逻辑 Id，租户段为 42，按 CA09 注入已发出的读传输失败，授权查询一次只返回 B，自动写 0 次。若在读异常返回前取消父令牌，抛携带原令牌的取消异常，查询 0 次。

### CA11 可声明查询与失效的消费切片

独立阶段用 Boot、Aop 的公开签名夹具和实际本地缓存。F06 联合验收才从 [Boot](boot.md) 的 minimal 工程开始，将本切片放入 `tests/app/Program.cs`。按需加入领域包与受控替身，使用 `dotnet kx build`、`dotnet kx explain --format json`、`dotnet kx test-slice app` 检查实际注册、覆盖和运行结果。仅切片构建启用测试替身，单独验证生产构建不含替身。

1. M1 在 `src/Kx.Cache/Attributes.cs` 固定两个方法特性与 ICacheEvictionSink。保存下列预期，M2 用签名夹具编译 Design 的 Prices，显式安装 Cache.Memory 并在应用程序集标记 UseMemoryCache，一份静态 codec、两个方法标记，无手写缓存策略。用 `tests/Kx.Generators.Tests/Features/Boot/CacheTests.cs` 验证漏 UseService、未标键、同区域两条读、失效参数不一致、流返回和与显式 Cache 步骤争用均报 KXBOOT005。失效方法移到源码最前不影响生成结果。
2. M2 在 `src/Kx.Generators/Features/Boot/Cache.cs` 归并区域，在 `Features/Aop/` 合成两条步骤。以可计数 codec 和同键 ICache 替身分别测试默认生成与覆盖。缺提供者 KXDI001、prices 两份同键 ICache<Counter> 工厂仅其一 Primary=true 仍报 KXDI002，撤一份恢复，覆盖时默认缓存构造数 0。F06 用 App.Prices 与槽解析同一代理，重复读命中只解码，跨租户、换版本各新增一次目标调用。
3. M3 在 `tests/Kx.Cache.Memory.Tests/Composition/PriceTests.cs` 预填后让 Retire 冲突，旧值保留且 Remove=0；成功时 Remove=1，注入 cache.unknown 后 ICacheEvictionSink.Record 计数并抛带哨兵的异常，仍须 Retire 成功，写、删、报告各一次，只记录 cache.unknown，错误原文零泄露。改为正常删除、业务抛错时报告均为零；移除 sink 启用空实现不得改变提交结果。改为新权威版本可恢复。切换到请求级 KV 替身，TTL=59 在调用前拒绝。拒绝授权及校验失败时读取数 0，读取版本不一致时 Put=0。重放 CA09 的在途失效和手写同序列，核对发布者身份。
4. M4 在下述矩阵保存独立包实例数和目标/失效次数，CA11 真实应用装配图归 F06。另跑 [五次调用](validation.md#五个模块的本地对照实验)，三次读、两次回填、同租户命中一次。真实加载协调与帧隔离必须另测。

### CA12 用读取阶段区分回源和业务失败

1. M1 在 `tests/Kx.Cache.Tests/ReadThroughTests.cs` 以 v7 价格查询固定正常路径。Hit=0 时 Get、load、Put 为 1、0、0。真正 miss 时为 1、1、1，值为 42，ReadPath 为 Filled。传入同时支持 ILoadingCache 的桩，调用 GetOrLoadAsync 即令测试失败。保留 CA11 默认路径的独立断言。
2. M2 在 `src/Kx.Cache/CacheReads.cs` 先核对 TTL，唯一的缓存故障回源处理只包裹 GetAsync。读取发生瞬态 cache.provider 时为 1、1、0 和 Bypassed。将完全相同的可重试错误改由 load 抛出，仍是 1、1、0，但必须保留异常。改为写出后确认丢失，结果为 1、1、1 与 cache.unknown。损坏、权限失败、非瞬态读取错误、读取期间取消均只读一次，无业务与回填。无效 TTL 三次计数均为 0。
3. M3 以带授权的手写 Cache 阶段重复单元向量，入口拒绝时三个计数全部为 0。v7 加载返回 v8 时拒绝回填。Get 之后、load 结束前、Put 发出后依次停止，核对未发操作数和最后一次已发回执。将异常处理扩大到 load 与 Put 作为负控，必须检测出额外调用或错误成功。F06 用同一错序再验租户隔离。E16 再令下游只读请求在派发前命中开启的断路器。即使显示 RS15 的本地参考报价，缓存 Put 仍须为 0。

**2026-12-24 本地对照。** 在隔离的 net11.0 控制台项目使用 SDK 11.0.101，清空 NuGet 源，以 `dotnet build -p:UseAppHost=true -c Release` 构建，直接运行宿主三次，逐字节比较输出一致。把同一个错误分别从查询缓存和业务源抛出，两条路径的业务、回填次数均为 (1,0)，只有前者成功。确认丢失为 (1,1)，损坏、取消均 (0,0)。该实验只检验手写对照的区分能力，产品实现和 NetWasm 仍按本页验收。

### CA13 · 按后端安装，默认值只能由应用激活

1. M1 建立 `tests/consumers/Cache/{Custom,Memory,Kv,Both,Transitive}/`。Custom 仅引用 Cache，用手写 codec 和计数 ICache。对 0、false 与 miss 分别断言 Found、调用数、帧长和到期时间，编译引用 MemoryCache 或 KvCache 均须失败。
2. M2 在主包 CacheWire.cs 实现 Key、Encode、Frame、Decode 并独立编译 Memory。CA02/09 在 1000 开始加载，Encode 推进到 2000，试读推进到 2500，TTL=1。只编码一次，试读一次，断言写入 2500、到期 3500，3499 命中，3500 miss。负控在 Encode 前或试读前取得时间必须失败。普通 Put 不试读，取 2000。M3 单独构建 KV 桥，重测普通 Put 且 TTL=60，到期 62000。用 CA08 金样在两实现之间互读 TTL=60 的帧，修改传出字节或在解码后改原数组不影响另一个读者。发送前变更 TypeId，两个后端均报 cache.codec，写入零次。
3. M3 在上述消费者执行 CA11 覆盖顺序。Both 启用默认并显式覆盖一种区域，其它区域仍用 Memory。只有传递依赖或只加引用未加特性且缺覆盖时均 KXDI001。移除默认标记后仅保留显式 KV，重新编译成功，内存实现构造计数零。重复标记由 C# 编译器拒绝。
4. M4 按 PK.Cache、PK.Cache.Memory、PK.Cloudflare.Cache 分别检查资产。KV 单独还原和发布均不得携带 Memory 或 SQL。撤销 Memory 后再跑 CA12 和 KV，恢复后重放 CA03、04、09 的重叠故障。

2026-12-24 用 SDK 11.0.101 手写受控时钟对照，读钟在编码前、试读前、试读后分别得到到期 2000、3000、3500。三次结果一致。仅为时序负控，两个后端仍需实测。

## M4 发布验收

在 Plan 运行 `python3 eng/ci/schedule.py --module cache` 查阅依赖。将来以独立消费者比较直接读取、冷 miss、命中、同请求重叠、跨请求重叠与容量饱和，分别用 32 B、4 KiB、60 KiB 的值。普通 .NET、NativeAOT、当前 NetWasm 记录每项错误码、帧字节、等待者释放、实际宿主次数、p95、峰值和压缩体积。主包消费不得携带 KV、SharpFlare 或编译器。CA01–12 的时序、计数、包闭包与平台资格放 `artifacts/framework/<sha>/cache/M4/`。F06 的双租户状态与复验计数在联合用例单独归档。迁移只切新 Schema，旧读者独立过期，回滚恢复旧命名空间并重新核验权限和版本。

## 上游行为与实施映射

运行时主参照为 dotnet/extensions 11.1.0 的 Microsoft.Extensions.Caching.Hybrid。由 [DefaultHybridCache.GetOrCreateStampedeState](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/src/Libraries/Microsoft.Extensions.Caching.Hybrid/Internal/DefaultHybridCache.Stampede.cs#L17) 与 [StampedeTests.MultipleCallsShareExecution_NoCancellation](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/test/Libraries/Microsoft.Extensions.Caching.Hybrid.Tests/StampedeTests.cs#L121) 固定同键协调及其边界。保留同一实例的加载登记、值所有权和载荷回归方法，按 WASM 调用隔离重新约束共享范围，本地与 KV 端口独立验证。

方法与装配入口另核对[Spring 声明式缓存](https://docs.spring.io/spring-framework/reference/integration/cache/annotations.html)，对应 CA11。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [DefaultHybridCache.GetOrCreateStampedeState](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/src/Libraries/Microsoft.Extensions.Caching.Hybrid/Internal/DefaultHybridCache.Stampede.cs#L17) | [StampedeTests.MultipleCallsShareExecution_NoCancellation](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/test/Libraries/Microsoft.Extensions.Caching.Hybrid.Tests/StampedeTests.cs#L121) | `PendingLoad.cs` 把同键共享收紧为同一上下文引用、键与 TTL。固定最多 32 个并行加载和每键 32 个附加等待者。 | CA03 同上下文 20 个等待者只调用一次 load，不同上下文不能共用请求 I/O。 |
| 2 | [DefaultHybridCache.ValidateKey](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/src/Libraries/Microsoft.Extensions.Caching.Hybrid/Internal/DefaultHybridCache.cs#L387) | [SizeTests.ValidateSizeLimit_Mutable](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/test/Libraries/Microsoft.Extensions.Caching.Hybrid.Tests/SizeTests.cs#L97) | `CacheKey.cs` 先执行授权分区、显式成员顺序及严格 UTF-8 编码，再按实际 ASCII 字节计上限，超限直接拒绝。 | CA01 512 字节允许，513 字节报 cache.key，宿主调用 0 次。 |
| 3 | [DefaultHybridCache.GetSerializer](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/src/Libraries/Microsoft.Extensions.Caching.Hybrid/Internal/DefaultHybridCache.Serialization.cs#L21) | [SerializerTests.RoundTripByteArray](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/test/Libraries/Microsoft.Extensions.Caching.Hybrid.Tests/SerializerTests.cs#L29) | `Contracts.cs` 采用显式 ICacheCodec，按三元组静态绑定，拒绝运行时从服务容器查找任意类型。 | CA08 bytes1 与 empty1 分别读到 [0,255] 和非空零长度数组，版本不一致拒绝装配。 |
| 4 | [HybridCachePayload.Write](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/src/Libraries/Microsoft.Extensions.Caching.Hybrid/Internal/HybridCachePayload.cs#L126) | [PayloadTests.V1_FrozenBytes_StillReadable](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/test/Libraries/Microsoft.Extensions.Caching.Hybrid.Tests/PayloadTests.cs#L154) | `CacheFrame.cs` 采用固定历史字节回读方法，改用 KXC1 的 20 字节大端头和独立载荷，不读取上游格式。 | CA08 json60 总长 44 字节，物理键 52 字节，96 字节可存，95 报 cache.limit。 |
| 5 | [HybridCachePayload.TryParse](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/src/Libraries/Microsoft.Extensions.Caching.Hybrid/Internal/HybridCachePayload.cs#L227) | [PayloadTests.RoundTrip_TruncatedAtEveryLength_NeverThrows](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/test/Libraries/Microsoft.Extensions.Caching.Hybrid.Tests/PayloadTests.cs#L353) | `CacheFrame.cs` 先判帧头，再判有效期，最后完整解码。截断头归 corrupt，不把损坏冒充未命中。 | CA08 截到 0..19 字节 Decode 次数为 0。只截 JSON 尾部且未过期时 Decode 次数为 1。 |
| 6 | [DefaultHybridCache.SetL1](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/src/Libraries/Microsoft.Extensions.Caching.Hybrid/Internal/DefaultHybridCache.L2.cs#L179) | [ExpirationTests.ExpirationRespected](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/test/Libraries/Microsoft.Extensions.Caching.Hybrid.Tests/ExpirationTests.cs#L17) | `EntryIndex.cs` 用 LRU 和绝对过期替代隐式两级缓存，读命中和跨位置取值都不延长 TTL。 | CA02 1999 命中，2000 过期。CA06 删除后仍可能读到旧帧，达到内嵌到期时刻必须 miss。 |
| 7 | [DefaultHybridCache.MutableCacheItem.TryGetValue](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/src/Libraries/Microsoft.Extensions.Caching.Hybrid/Internal/DefaultHybridCache.MutableCacheItem.cs#L39) | [StampedeTests.MutableTypesNeverShareFinalTask](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/test/Libraries/Microsoft.Extensions.Caching.Hybrid.Tests/StampedeTests.cs#L456) | `MemoryCache.GetOrLoadAsync` 共享私有字节，每个读者独立解码，禁止将同一可变结果交付多个请求。 | CA04 修改第一次命中的对象后，第二个读者仍得到原始值。 |
| 8 | [DefaultHybridCache.GetOrCreateStampedeState](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/src/Libraries/Microsoft.Extensions.Caching.Hybrid/Internal/DefaultHybridCache.Stampede.cs#L17) | [StampedeTests.CompletedOldOperationDoesNotRemoveReplacement](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/test/Libraries/Microsoft.Extensions.Caching.Hybrid.Tests/StampedeTests.cs#L82) | `PendingLoad.cs` 为每次加载分配独立登记，`MemoryCache.RemoveAsync` 与显式 Put 撤销旧登记，完成时按引用复核归属。 | CA04 旧 L1 完成后 L2 仍可加入，最后只能读到 L2。CA10 / F06 版本不符不编码，不得跨租户回填。 |
| 9 | [DefaultHybridCache.RemoveAsync](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/src/Libraries/Microsoft.Extensions.Caching.Hybrid/Internal/DefaultHybridCache.cs#L281) | [FunctionalTests.RemoveSingleKey](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/test/Libraries/Microsoft.Extensions.Caching.Hybrid.Tests/FunctionalTests.cs#L23) | `MemoryCache.RemoveAsync` 只在已确认提交后由组合根驱逐。授权与验证优先于命中短路，驱逐失败不得重放写入。 | CA05 拒绝路径读取次数 0，写失败保留旧值，驱逐失败无业务重放。 |
| 10 | [DefaultHybridCache.SetDirectL2Async](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/src/Libraries/Microsoft.Extensions.Caching.Hybrid/Internal/DefaultHybridCache.L2.cs#L82) | [UnreliableL2Tests.WriteFailureInvisible](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/test/Libraries/Microsoft.Extensions.Caching.Hybrid.Tests/UnreliableL2Tests.cs#L23) | `KvCache.PutAsync` 保留字节快照，显式区分未提交和发出后失联，禁止把远端写入失败隐藏为成功。 | CA07 发出后确认丢失为 cache.unknown，自动重写 0 次，预取消不发起 I/O。CA09 已确认提交后取消仍成功。 |
| 11 | [CacheAspectSupport.evaluate](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-context/src/main/java/org/springframework/cache/interceptor/CacheAspectSupport.java#L545-L590) | [AbstractCacheAnnotationTests.testEvictException](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-context/src/testFixtures/java/org/springframework/context/testfixture/cache/AbstractCacheAnnotationTests.java#L163-L176) | Aop 代理只在写成功后失效，静态 CacheId 与权威版本限定键。 | CA11 提交失败不删除，确认后失效一次，已提交结果不因失效失败改变。 |
| 12 | [AbstractCacheInvoker](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-context/src/main/java/org/springframework/cache/interceptor/AbstractCacheInvoker.java#L65) | [CacheErrorHandlerTests](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-context/src/test/java/org/springframework/cache/interceptor/CacheErrorHandlerTests.java#L77) | 按 Get、目标、Put 分离错误范围。读取瞬态故障可旁路一次，旁路成功不自动回填。 | CA12 同一错误从两个阶段抛出，目标计数均不超过一。 |
| 13 | [DefaultHybridCache.GetOrCreateStampedeState](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/src/Libraries/Microsoft.Extensions.Caching.Hybrid/Internal/DefaultHybridCache.Stampede.cs#L17) | [StampedeTests.MultipleCallsShareExecution_NoCancellation](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/test/Libraries/Microsoft.Extensions.Caching.Hybrid.Tests/StampedeTests.cs#L121) | 把合并加载限制在显式内存实例，KV 后端只实现普通读写 | CA13 |

并行顺序按 1 建立可控时序替身，2–5 依次冻结键与编码，6–8 使用替身并行开发本地索引、读者副本和登记撤销。9 等待本地状态机合并，10 只等待帧规范与 ICfKv。最后合跑 F06。回退时禁用新 Schema 的读写，先恢复旧编码器和键清单，过期或未验证的旧值直接绕过缓存读取权威数据，不跨版本猜测解码。
