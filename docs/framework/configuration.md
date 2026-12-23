# Kx.Configuration · 实施与 TestSpec

F03 的跨模块样本由本模块在 M3 定义，先用受控替身跑通。实际联合验证独立按 [联合用例表](gates.tsv) 和调度图执行，不给主包增加其他参与方的运行时依赖。

每个阶段验收到对应编号，以下均为待实现步骤。M1 仅冻结签名、输入与手写预期，CFG01、CFG02 的运行和生成断言从 M2 起执行。运行时只需 Core。测试使用固定部署源，CF 适配等 Runtime 的 ICfEnvironment 契约可消费后单独合入，不阻塞手工 Binder。

## M1 合同与负例

- 在 `src/Kx.Configuration/{Contracts,Attributes}.cs` 固定 Design 全部公开签名。在 `tests/Kx.Configuration.Tests/` 加 `SourceTests.cs`、`BindingTests.cs`、`SnapshotTests.cs`、`FlagsTests.cs`、`SecretTests.cs`。基线为 `app.limit:int`、`app.nested.values:IReadOnlyList<string>`、`app.live:bool=false`、`SecretRef("API_KEY")`，匿名上下文，Revision=1。
- CFG01 设 Defaults.limit=2、Profile.limit=3、KX__APP__LIMIT=5，按所有层内排列得到 5。重复键、空段、单下划线和非 ASCII 报 key。空串、空格、前导 +、01、2147483648 报 format，缺失报 missing。未知键报 unknown。键数 1024/1025、长度 128/129、单值 4096/4097、字符合计 65536/65537 分别在合并层断言边界与 limit。
- CFG02 在 `tests/Kx.Generators.Tests/Features/Configuration/` 建编译样本。重复路径、循环 record、secret 标在 string 和默认 true 的 feature 依次报 KXCONFIGURATION001、002、003、003，定位到冲突参数。无修改、只换源码顺序时快照字节一致且 Binder 发射不重复。修改一个根只改变该根。

## M2 绑定、快照与生成

1. 写 `ConfigInputMerger.cs`、`FixedConfigSource.cs` 与 `ConfigStore.cs`。测试调度器在 ReadAsync 和 Accept 处设置屏障，读操作只见上一次完整值。在 `SnapshotFlags.cs` 静态捕获旗标。
2. 在 `src/Kx.Generators/Features/Configuration/` 实现属性读取、环检测、键表、静态构造和诊断。CFG03 以 values.0=a、values.1=b 绑定只含此列表的嵌套 record，断言生成和手工两路都得到 [a,b]。Profile 仅 values.0=c 得 [c]，仅 values.1=c 报 index。经只读集合尝试覆写失败。live 缺省及未知名均 false，覆盖后 true，已捕获旧对象不变。
3. CFG04 先 Capture 报 unavailable。1 发布后，2 的嵌套校验失败报 invalid 并保留 1。3 的读取被挂起，4 先成功，恢复 3 报 stale，重复 4、0 也报 stale。5 在读取后取消、6 在提交前到截止时间、7 源异常，依次观察取消、core.deadline_exceeded、source，Capture 保持 4。并发 100 个读者不得见跨版本拼接。检查错误均带 Design 所列模块前缀。

CFG04 另设 deadline=100。固定时钟 99 时发布成功，移到 100 再刷新得 core.deadline_exceeded，源新增调用 0 次。复位到 99，让 Binder 返回前推进到 100，Accept 增量 0，错误同前且原引用不变。预取消时直调固定源和无参 Binder，均抛携带原令牌的 OperationCanceledException。

### CFG07 文件与静态绑定逐段复核

在独立消费者 `tests/Kx.Configuration.Tests/Fixtures/` 保存 Design 的 338 字节 UTF-8 配置文件及手写的 AppSettings 断言。把 `ConfigFile` 线 DTO 放到调用方，静态 codec 仅属于独立消费项目，另一组直接传 `ConfigInput`。固定两个入口产生相同 Revision、3 个最终键、相同对象值，两个重排后的 JSON 文档再导出须与原文件逐字节一致。使环境层 limit 覆盖无效的 profile.limit="abc" 仍得 5，移除环境层 limit 时才报 format。将 c 改为非 ASCII 的 é，读取 U+00E9，按默认 JSON 转义重写为 `\u00E9`，单个字符串值的长度计 1 而非 6。

| 单次改变 | 必须观察 |
| --- | --- |
| revision 改成数字、带前导零、9223372036854775808、null，或将 value 改为 JSON 布尔 | configuration.input，Store 未收到候选值 |
| 键值对象多一个未知属性、重复 value、顶层重复 profile、漏 defaults、缺少结束大括号或多第二个值 | input。重复属性包括解码后同名的 `key` 与 `k\u0065y` |
| 两条 Setting 具有相同 key；Defaults.values.0 改为 values.2 导致低层索引有洞 | 前者 key，后者 index，即便高层仅保留索引 0 |
| 仅改变一个输入的 revision 为 "9223372036854775807" | 精确通过。再次发布同一版本得 stale，不对版本执行自增 |
| Worker 文件含非空 environment | 拒绝装配，宿主读取数 0。改为 [] 后，按 LIMIT、LIVE 顺序各读一次，仍生成相同值 |
| 添加 `app.apikey` 企图代替秘密参数，或未经登记的名字请求 UseAsync | 前者 unknown，后者 secret_denied。回调计数、秘密访问数均为 0 |

逐项从刚发布成功的 Revision=1 快照重新开始，坏输入不得改动旧引用。分别在输入前补空白到 1048576 和 1048577 字节，前者可读取，后者 limit。只归档错误类别、阶段、配置版本和调用计数，禁止记录实际配置值。

## M3 适配与故障

- 在 `src/Kx.Cloudflare.Configuration/{WorkerConfigSource,WorkerSecretSource}.cs` 实现 Worker 连接，在 `tests/Kx.Cloudflare.Configuration.Tests/` 跑计数环境和本地受控端口，workerd 与真实隔离部署另归联合验收。CFG05 两个请求交错，逐一切换环境标记，不得跨请求复用 handle。只读取已声明变量，未提供变量回退。缺失的密钥、空密钥、未授权名称使回调数为 0，允许名正常时回调一次。清单冲突装配失败。注入合成哨兵，断言配置快照、生成物、日志、错误与证据零匹配，报告只留计数。
- CFG06 在回调前取消，无回调。回调后取消，至多一次且不重新执行。Worker 重建换 Revision 与密钥，运行中的调用保持旧快照，新调用只见新绑定。无云凭据时仅记录未验证，云适配发行以真实部署报告为条件。

### CFG09 与 F03 校验阶段及旧读者隔离

在独立消费者 `RefreshIsolationTests.cs` 用 Design 的 PortSettings、PortCheck，M3 只用计数检查器及受控入口，F03 换用真实生成验证器和 Security。匿名部署上下文发布 7（app.port=443、app.probe 为空串）。公开 status 保持匿名，受保护 document.read 经当前 u/A 和两项 Permit 放行，各捕获一次 7。每次刷新只计本轮增量。

1. 提交 8（70000、一次性合成哨兵）。Bind 成功 1 次，Accept、Validate、Probe 匹配各 1 次，仅有 /Port 的 range，秘密读取 0 次。外部为 configuration.invalid，错误与跟踪匹配数 0。当前和两名旧读者均持有原 7。再请求 status 时 verifier 0 次，document.read 无凭据得 security.unauthenticated，有效凭据重新验证 1 次才通过。
2. 独立负控把 app.probe 改为未知键，必须 configuration.unknown，Accept 与 Validate 均 0 次。只观察版本未变会误收此例。恢复已知键，以 9（443、空串）发布，旧读者仍见 7，新请求见 9。

### CFG08 调用归属、异常和同版本竞争

在 `src/Kx.Cloudflare.Configuration/WorkerSources.cs` 实现唯一公开装配工厂。`tests/Kx.Cloudflare.Configuration.Tests/CompositionTests.cs` 用变量和秘密两表同时登记 KX__APP__LIVE，再分别测表内重复、非法名与非空基线环境层，全部 ArgumentException 且读取 0 次。成功装配后篡改原始数组与基线，读到的仍是装配前副本。变量与秘密各在第一次读取注入 cloudflare.transport + NotSubmitted，刷新与 UseAsync 均为 configuration.source/false，宿主各调用 1 次，回调 0 次，旧快照引用不变。另以受控 IConfigSource 抛 source/true 和合成消息，刷新保留 true，消息仅为完整错误码，无自动重读，下一次正常刷新成功。委托主动抛无关 token 的取消异常为 secret_use，在原 token 取消后正常返回 17 则仍得 17，调用计数各 1。最后归还环境，未完成回调数为 0。

在 `SnapshotTests.cs` 以匿名刷新发布 7，已授权请求捕获 7，带身份刷新报 scope 且 source 未增加调用。挂起两个 Revision=8 的候选，live=true 的先完成，false 后完成报 stale。旧请求仍读 false，新请求读 true。让 Revision=9 在 Accept 内取消，另测 binder 返回 null，分别为原取消与 invalid，快照引用恒为 8。部署演练用模式 1 的 app.limit→模式 2 的 app.capacity 显式复制原字符串，用 9 发布，反向映射只允许以 10 回退。未登记映射、跨部署重用 8 或试图从 Int64.MaxValue 回绕均不切流。Worker 请求级 Store 单独运行，禁止用进程内共享实例伪造跨部署版本检查。

CFG08 另从活动版本 7 同时准备 8 与 9，在控制面临界区外挂起 8。先切 9，再恢复 8，断言 8 为 stale、成功切流仅 1 次。7 的在途请求只借旧环境，新请求只借 9。10 切换前故障仍用 9，修复后以 10 发布反向映射内容。再模拟条件替换成功但回执丢失，下一发布须先读回活动版本，禁止重复切流。

### CFG10 分环境启动和强类型注入

CFG10/11 的应用项目独立于主包，领取 [Boot](boot.md) 的 KxApplication、StandardStarter、IKxLifecycle、KxApplicationHost.StartAsync 与 OpenScope 公开契约，以及 Generators 的组合槽声明。M2/M3 不等待 Boot 实现。F03 取得 BT03、T10 可运行产物后，才从 Boot 的 minimal 工程开始，在应用直接加 Kx.Configuration，保留 Core、Boot、私有 Generators 和模板分析器，将本切片放入 `tests/app/Program.cs`。按需加入领域包与受控替身，使用 `dotnet kx build`、`dotnet kx explain --format json`、`dotnet kx test-slice app` 检查实际注册、覆盖和运行结果。仅切片构建启用测试替身，单独验证生产构建不含替身。

1. M1 在 `src/Kx.Configuration/ConfigProfiles.cs`、`Attributes.cs` 固定 Select、UseSettings。用 Design 的 Shop、无键单例 ShopCheck 手写下列预期，实际执行放 M2。删除工厂时 default 得 Revision=1、Limit=2。对非法 profile、重复项、构造后改输入数组分别断言 ArgumentException、ArgumentException、值不变。
2. M2 在 `src/Kx.Generators/Features/Boot/Settings.cs` 读取声明并投影依赖、预热和 Scoped 槽，由 Core/Composition 生成槽和 InspectSettings_0Async。仅在编译夹具引入 Boot 签名，预热按调用形状比对，值由真实 ConfigProfiles、Binder、ShopCheck、Store 验证。用 `tests/Kx.Generators.Tests/Features/Boot/SettingsTests.cs` 在两个独立构建中分别编译 default/prod 根，断言 2/3，同键环境覆盖后均为 5。另加同键 IConfigSource 返回 6，旧工厂构造数 0。误拼 prdo 在 Select 报 configuration.input，缺源非默认根、两个源、前缀重复分别 KXDI001、KXDI002、KXBOOT006；破坏 Binder 时不发射消费它的根。
3. M3 在独立消费者 `Composition/ShopStartupTests.cs` 用计数源和真实主包，手装 Store 重放下列版本与拒绝，不依赖 Boot、Validation。F03 以真实启动、预检与切片复跑。删 Boot 引用须在 KxApplication 处编译失败，恢复后才测真实生命周期。在同一 scope 分别用 Settings、SettingsSlot 和构造注入读取，引用相等，Capture 一次。版本 7→8 后另一 scope 得 8。9 的格式错误与越界校验分别为 configuration.format 与 invalid，保留 8，10 修正后新读者才切换。冷启动直接给坏值，业务构造与对外开放各 0。冷启动失败后不可发布失效来源或部分新值。
4. M4 在下述目标矩阵附独立绑定与快照引用证据。CFG10 的 Boot 有效注册来源和入口生成代码差异归 F03，不归档值。额外运行 [策略消费实验](validation.md#五个模块的本地对照实验) 的分层输入对照。该实验只模拟选层和失败前不赋值。

### CFG11 候选值来源和失败定位

1. M1 在 `tests/Kx.Configuration.Tests/InspectionTests.cs` 手写预期。prod 的 shop.limit 依次为 Defaults=2、Profile=3、Environment=5，CFG10 的发布值为 5，Origins 仅含 (shop.limit,Environment)。删环境覆盖得到 Profile，再删命名组内该键得到 Defaults，再移除基线得到 Declared。另加可空字段、两项列表、秘密参数，验证 Absent、整表替换与秘密项缺席。
2. M2 在 `src/Kx.Configuration/Inspection.cs` 固定只读结果，在 Configuration 的 Binder 生成单元让 Bind 和 Inspect 复用同一转换逻辑。生成的 Inspect 显式传入含 Fallback、IsList 的叶路径表和转换委托，ConfigInspector.Run 复用 ConfigInputMerger，不能另写第二套合并算法。非法的 shop.limit 覆盖得 (configuration.format,shop.limit,Environment)，被覆盖的非法标量不转换。未知键、非法密钥伪装、带哨兵的构造器异常和 check 拒绝都不能露原文，所有失败零 Origins。两个独立编译把 shop.limit 分别声明为默认整数与列表。Profile 只给 shop.limit.1，均报 index 且未调用 bind，前者两定位字段为空，后者为 shop.limit、Profile。换成未知前缀同样不定位。
3. M3 用真实生成的 ShopBinder 与 CFG10 的 ShopCheck（Limit 范围 1..65535），Inspect 与 Store 均传入同一检查器。版本 8 的 70000 必须成功绑定、检查一次并报 configuration.invalid，位置为空。删检查器后预检会误过，断言必须检出。版本 9 的 6 正常。分别记录绑定、检查与发布次数。预检不得改变已发布版本 7，不能触发秘密读取。8 的拒绝不切流，9 在正式刷新后才可见。故意让非匿名用户预检，断言 configuration.scope。取消发生在 check 中时无报告。分别对 `string`、列表和带 SecretRef 的根扫描结果所有公开字段及 ToString，原始值、未知键和秘密名称出现一次即失败。负控把胜出层固定为 Defaults，第一例必须失败。
4. F03 在 prod 根同键增加优先 IConfigSource，提供 Environment 的 shop.limit 覆盖值 6，低级 ConfigProfiles 仍会选出 5。预检、正式启动、未替换来源的切片各自读源与 ShopCheck 各一次，检查器均观察到 6，旧工厂始终零构造。预检返回 (shop.limit,Environment)，预热、正式提交与业务构造均为零。坏格式预检只报 configuration.format、shop.limit、Environment，检查器零调用。移除优先来源并重新构建，三者都恢复 5。生产 explain 与切片报告均须显示所选工厂及 prod，不能记录实际值。

**2026-12-24 本地对照。** 在隔离的 net11.0 控制台项目使用 SDK 11.0.101，清空 NuGet 源，以 `dotnet build -p:UseAppHost=true -c Release` 构建，直接运行宿主三次，逐字节比较输出一致。直接按优先级选三层的最后一项，用 Int32 对 5、哨兵字符串依次转换，再删除覆盖项。预期 Environment 成功、Environment format、Profile 成功。另用同版 csc 编译 sealed PortCheck 到 IConfigCheck<Shop> 的错误赋值，得 CS0029。手写三次消费同一个显式源，计数 3 对 0，撤下后低级来源才首次触发。上述实验只检验手写对照的区分能力，产品实现和 NetWasm 仍按本页验收。

### CFG12 · 配置与宿主解耦

1. M1 `tests/consumers/Configuration/Fixed/` 仅直接引用 Configuration，静态源给 app.limit 默认 2、Profile 5、KX__APP__LIMIT 7。手写 binder 和 check，冻结 7 的预期，M2 同步实跑。引用 WorkerSources 的负夹具编译失败。
2. M2 在独立 Generated 工程显式启用生成器，调换输入顺序仍为 7。让 check 返回 false，旧租约不变，模拟秘密源的调用次数始终为零。
3. M3 `Worker/` 单独加 Cloudflare.Configuration，变量按白名单读取，验证同样的快照。两次调用换绑定，第二次不得读取旧环境。移除变量后按层得到 5，属于绑定故障时不回落。
4. M4 比对 Fixed、Generated、Worker 的依赖和公开 API。前两者无宿主，三者都不需要 Validation、Cache 或 Security。联合消费项目在 F03 用真实校验器复跑 CFG08、CFG09、CFG10、CFG11。

## M4 独立消费与放行

在 Plan 运行 `python3 eng/ci/schedule.py --module configuration` 查阅任务和依赖。以下均为将来的验收要求。以手写/生成的相同消费者运行普通 .NET、NativeAOT、当前 NetWasm，按目标报告。1/64/256 个字段对比绑定分配、Capture p95、生成增量时间和压缩体积。热读一万次宿主调用数为 0。最小消费包不得携带 CF、Validation、Roslyn。把 CFG01–11 实际值与错误码、诊断位置、版本时序、包依赖和宿主矩阵存入 `artifacts/framework/<sha>/configuration/M4/`。新配置键只允许带兼容默认值，删除、重命名、转换规则变化先升级配置版本，在独立部署中回放旧样本并阻止混用。

## 上游行为与实施映射

运行时主参照为 Spring Boot 4.2.1 的配置绑定器。以 [Binder.findProperty](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot/src/main/java/org/springframework/boot/context/properties/bind/Binder.java#L463) 和 [BinderTests.bindToValueWhenMultipleCandidatesShouldReturnFirst](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot/src/test/java/org/springframework/boot/context/properties/bind/BinderTests.java#L136) 核对真实优先级，保留优先源胜出与绑定后校验。对 Worker 采用显式分层输入、构造器生成、单次调用的密钥访问与一次性快照发布。下表的版本竞争和秘密隔离是 Kx 新增约束。

方法与装配入口另核对[Spring Boot 环境选择](https://docs.spring.io/spring-boot/reference/features/profiles.html)，对应 CFG10。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [Binder.findProperty](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot/src/main/java/org/springframework/boot/context/properties/bind/Binder.java#L463) | [BinderTests.bindToValueWhenMultipleCandidatesShouldReturnFirst](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot/src/test/java/org/springframework/boot/context/properties/bind/BinderTests.java#L136) | `ConfigInputMerger.cs` 将按优先级先命中改为低到高整层覆盖，保留等价的最终值。 | CFG01 三层依次给 2、3、5，任意层内排列均得到 5。 |
| 2 | [SystemEnvironmentPropertyMapper.map](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot/src/main/java/org/springframework/boot/context/properties/source/SystemEnvironmentPropertyMapper.java#L52) | [SystemEnvironmentPropertyMapperTests.mapFromStringShouldReturnBestGuess](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot/src/test/java/org/springframework/boot/context/properties/source/SystemEnvironmentPropertyMapperTests.java#L28) | `WorkerConfigSource.ReadAsync` 只取声明名，`ConfigInputMerger.cs` 将 KX__ 和双下划线静态映射为路径，不接受宽松别名。 | CFG01 单下划线报 key。CFG07 读 LIMIT、LIVE 各一次，得到 5 和 true。 |
| 3 | [NoUnboundElementsBindHandler.isOverriddenCollectionElement](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot/src/main/java/org/springframework/boot/context/properties/bind/handler/NoUnboundElementsBindHandler.java#L117) | [NoUnboundElementsBindHandlerTests.bindWhenUsingNoUnboundElementsHandlerShouldBindIfUnboundCollectionProperties](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot/src/test/java/org/springframework/boot/context/properties/bind/handler/NoUnboundElementsBindHandlerTests.java#L102) | `ConfigInputMerger.cs` 逐层检验索引，再整表替换旧列表，未消费键一律拒绝。 | CFG03 高层只有索引 0 时仅保留 c，只有索引 1 时报 index。 |
| 4 | [Binder.bindDataObject](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot/src/main/java/org/springframework/boot/context/properties/bind/Binder.java#L485) | [BinderTests.bindToBeanWithCycle](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot/src/test/java/org/springframework/boot/context/properties/bind/BinderTests.java#L276) | `Features/Configuration/Graph.cs` 在编译期拒绝循环。生成 `AppSettingsBinder.Bind` 直调唯一构造器，不递归探测运行时 bean。 | CFG02 循环 record 报 KXCONFIGURATION002。CFG03 只含列表的嵌套对象非空。 |
| 5 | [Binder.bindProperty](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot/src/main/java/org/springframework/boot/context/properties/bind/Binder.java#L477) | [BinderTests.bindToValueWithPlaceholdersShouldResolve](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot/src/test/java/org/springframework/boot/context/properties/bind/BinderTests.java#L144) | `AppSettingsBinder.Bind` 保留静态标量转换，明令禁用占位符展开。文件适配器先验证线类型，保留重复键证据。 | CFG07 338 字节金样得 9007199254740993，JSON 布尔作为 value 报 input，字符串 `${OTHER}` 原样保留。 |
| 6 | [ValidationBindHandler.onFinish](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot/src/main/java/org/springframework/boot/context/properties/bind/validation/ValidationBindHandler.java#L95) | [ValidationBindHandlerTests.bindShouldValidateNestedProperties](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot/src/test/java/org/springframework/boot/context/properties/bind/validation/ValidationBindHandlerTests.java#L85) | `ConfigStore.RefreshAsync` 校验整棵候选对象，再在发布段复核 Revision。由 `SnapshotFlags.Enabled` 读取已捕获版本。 | CFG04 4 先发布后 3 报 stale。CFG08 切 9 后禁止再切 8。CFG09 / F03 仅在校验器实际拒绝 8 时通过，旧请求仍看到 7。 |
| 7 | [ValidationBindHandler.validateAndPush](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot/src/main/java/org/springframework/boot/context/properties/bind/validation/ValidationBindHandler.java#L125) | [ValidationBindHandlerTests.validationErrorsForCamelCaseFieldsShouldContainRejectedValue](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot/src/test/java/org/springframework/boot/context/properties/bind/validation/ValidationBindHandlerTests.java#L192) | `WorkerSecretSource.UseAsync` 与输入绑定分离。拒绝值不能进入错误，回调只在名称和实际绑定同时有效时执行。 | CFG05 合成秘密在错误、日志、证据均为 0 次。CFG06 取消后回调不重放。CFG08 同版仅首个成功，清单冲突读取 0 次。 |
| 8 | [Profiles.getAccepted](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot/src/main/java/org/springframework/boot/context/config/Profiles.java#L191-L193) | [ProfilesTests.iteratorIteratesAllDefaultProfilesWhenNoActive](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot/src/test/java/org/springframework/boot/context/config/ProfilesTests.java#L258-L265) | ConfigProfiles.Select 按根选择一组覆盖，默认与显式组不叠加。 | CFG10 default、prod、环境覆盖分别得 2、3、5，未知组不启动。 |
| 9 | [ConfigurationPropertySourcesPropertySource](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot/src/main/java/org/springframework/boot/context/properties/source/ConfigurationPropertySourcesPropertySource.java#L43) | [ConfigurationPropertySourcesPropertySourceTests](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot/src/test/java/org/springframework/boot/context/properties/source/ConfigurationPropertySourcesPropertySourceTests.java#L56) | 检查实际胜出层，仅显示声明中的路径，不公开用户值。 | CFG11 按环境、分组与基线依次撤去覆盖，再给环境传入坏值。 |
| 10 | [SystemEnvironmentPropertyMapper.map](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot/src/main/java/org/springframework/boot/context/properties/source/SystemEnvironmentPropertyMapper.java#L52) | [SystemEnvironmentPropertyMapperTests.mapFromStringShouldReturnBestGuess](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot/src/test/java/org/springframework/boot/context/properties/source/SystemEnvironmentPropertyMapperTests.java#L28) | 外部命名映射由独立来源进入，主包只保留固定三层合并 | CFG12 |

并行顺序按 1 固定输入后，以 2–3 实现合并、4–5 实现静态构造、7 建立环境替身，三路独立。6 在两条转换路径同值后合并，真实环境与 F03 按调度图放行。回退时保留当前已验证快照，重新发布旧内容必须使用更大的 Revision。秘密源失败时关闭依赖该秘密的操作，禁止用旧明文顶替。
