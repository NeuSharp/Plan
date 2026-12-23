# Generators · 统一增量管线与静态 DI

在 Plan 根目录运行 `python3 eng/ci/schedule.py --module generators` 查看并行前置项。此命令只检查文档与计划。以下为后续实现和证明标准。

本模块独占 `src/Kx.Generators/` 和 `tests/Kx.Generators.Tests/` 中的驱动、共享基础和 `Features/Core/`。各领域分别拥有自己的 `Features/<PascalModule>/` 与同名测试子目录。Scheduler 与 Batch 按 G16 在 Execution 特性的同名子目录交付读取器与测试，其余领域提供 Register 和测试，不改全局顺序。驱动所有者按模块名 Ordinal 在集成时增补注册调用，未接入前领域测试直接调本特性。SQLite 生成器保持原实现边界。[Core](core.md) 的手写装配独立实施，编译测试先用公开签名夹具。

## M1 合同与负例

1. 锁定 Design 的 generators.md 中命名、各标记构造器与错误码。创建 `DriverTests.cs`，固定语言版本、引用程序集、逻辑路径、UTF-8、换行和分步跟踪。使用 GeneratorDriver 运行再更新编译，分别保留输入编译错误、生成诊断、最终编译错误和输出。不得把未生成的引用错误算成预期诊断。G01 冻结生成器 v1 诊断清单，金标含连续 KXHTTP001–006、KXSIGNALR001–004、KXRPC001–007，显式检查 KXHTTP006、KXSIGNALR004、KXRPC007 与 N01 保留集无交叉。M1 只冻结签名、声明和手写预期，以下实际图与驱动断言自 M2 起执行。
2. G01 在空程序集、仅引用 Core 但无声明、仅有同名不同命名空间特性、只有 SQLite 声明四组中，除内部标记外领域文件为零。给无 Core 程序集增加真实 KxComposition 与 KxExport，预期 KXGEN002。未知 schema、强制 hint 冲突、重复输入逻辑名各自只报 001、003、004，不污染独立有效根。
3. G02 `Features/Core/GraphDiagnosticsTests.cs` 从有效根逐次只改一处。删必要依赖→KXDI001，两个无键实现满足同一标量→002，A→B→A、自环、集合含自己、已命中可选回边、工厂参数回边和装饰额外依赖回环→003，Singleton→Transient→Scoped/Context 和 Singleton→列表→Scoped→004，双构造或未闭合泛型→005，重复 id、装饰优先级冲突、导出重名→006。断言 location、附加路径和受影响根无输出。把缺失参数改为可空默认 null 后恢复；把已解析回边改成可空但仍可解析，仍拒绝。

G11 `OutputOwnershipTests.cs` 锁定 Design 的三个 hint 样本，给 Demo 改名为 Demo2 只有业务 hint 变化。新增两份测试特性产物，分别预留同一命名空间中的 Reader 和 Reader，交换注册先后仍各在所属声明报 KXGEN003，均无输出。第三份独立 Writer 始终可编译。第二份改为 reader 后恢复两份输出。再保留不同 C# 名称并单独注入仅大小写不同的 hint，仍阻断二者。预占 __KxSlots 只报 KXDI006。专用变异来自测试注册路径，不向生产生成器增加配置项。

G13 `ExportShapeTests.cs` 对零项、两项和指定 main 的 `[KxExport("All", typeof(IReadOnlyList<IReader>))]` 逐一编译，每次只报 KXDI006 于导出，整根无产物。改为导出显式 ReaderGroup，构造参数分别为无键列表和标有 KxFrom("main") 的列表。预期空数组、id 为 a,b 的数组、仅 main 的数组，不发集合槽。另将合法标量出口的根名/出口名逐个改为 App/App、ReadSlot/Read、__KxSlots/Read、App/__KxSlots。仅第三组定位根，其余定位导出，各报一次 KXDI006，无 KXGEN003。App/Read 恢复 Read、ReadSlot、一个私有嵌套容器及可由外层访问的 internal 槽字段，最终编译无 CS0542、CS0122。

**G16**　在 `src/Kx.Generators/Pipeline/DtoShape.cs` 冻结 G09 的共享不可变字段模型，先用手写签名验证，四个消费域分别接入。在 `tests/Kx.Generators.Tests/FeatureIsolationTests.cs` 固定空工程、PriceBook 和含无关传递引用的 PriceBook。用最小 Core 公开契约定义无参 PriceBook，Read() 返回 42，Scoped 绑定 price，导出 Quote。库内手写公开门面 `static int Current(KxScope scope) => Prices.Quote(scope).Read()`，Prices 是本库 internal 组合根。下游只调用公开门面。基准集合只含固定标记和预定的一个 Composition，单列 SDK 内置生成器。

## M2 增量生成与装配

按 Design 的 Core v1 编译夹具和随附 Core 公开签名在测试项目建 `Fixtures/CoreV1.cs`，缺少对照材料时不能验收。G03、G04 独立运行时以测试程序集 Kx.Core 提供与版本 1 完全同签名的最小槽、作用域缓存和释放夹具。记录每次 resolver.Get 的目标槽，核对边和实际构造，不能以这些结果替代 Core 的所有权证明。F07 换成真实候选 Core 后重跑两项及 C11。签名变化先修夹具和错误向量，再更新所有特性。

- 先实现 `KxGenerator.cs`、`Pipeline/Models.cs`、`Pipeline/HintNames.cs`、`Pipeline/Diagnostics.cs`、`Pipeline/KxOutputs.cs`，再并行开发 `Features/Core/Markers.cs`、`BindingReader.cs`、`Graph.cs`、`SlotEmitter.cs`。驱动只注册特性。特性把符号变成值模型，图阶段输出已解析节点、导出及拓扑顺序，发射阶段只读模型。按 Design 分开位置和内容。生成源通过最终编译和实际执行才算正确。
- G03 `CompositionTests.cs` 用 edge 和 local 两根，各含键 main、other，两条无键注册 id=b,a，闭合泛型 Order 和 Item，两个顺序 20、10 的装饰器、静态工厂与可选 null。分别检查键选择、列表 a,b、Order/Item 独立、进入 10→20、退出 20→10、未启用 Profile 名字不出现在生成文本。比较手写版的上下文、单例共享、两次 scope 隔离和异步释放次数。变更 id 只影响列表的明确排序。构造器、装饰器和 KxProvide 各接收一次 KxContext。两次开域使用相同 trace、不同身份、令牌和截止，分别断言与当前 scope.Context 同引用，取消其一不影响另一域。检查发射体直传 resolver.Context，无 KxSlot<KxContext> 或对应绑定 id。为该形参加 KxFrom 报 KXDI006，改成单例捕获报 KXDI004，撤回后同轮恢复。
- G04 `GrowthTests.cs` 为 8、32、128、512 个连续菱形创建同构图。每层左右引用同一前驱，合并点依赖两边，全部 Singleton。预期基础节点 1，加每层 3 个槽和 4 条边，目标调用后每节点仅构造一次。按语法树统计节点及边引用，不得内联展开全部路径。另建未导出大子树，检查不生成其槽。构图深度以显式堆栈处理，4096 节点长链只编译并验证终点回边，不以堆栈溢出作为诊断。

**G16**　实现各候选的延迟签名检查，按本键记录 Read、Bind、Emit。空输入禁止领域签名读取和输出，未触发的模块不能留下单元。测试用两种假领域源对照冲突与失效，撤下唯一声明后其所有角色消失，PriceBook 的内容与 hint 保持。独立 CI 只需已登记特性及其桩。

## M3 增量、故障与组合

**独立验收边界。** M3、M4 只检验本生成器、准确的程序集签名夹具和当前已登记的本地特性。独立 Core 根核对的是 CompositionPlan 和生成的 Composition，Boot 的报告字节属于 F07。先固定本次应有的注册清单，再与实际驱动比对；已登记项丢失即失败。未接入的领域公开面由夹具提供，涉及其发射结果、运行时副作用和最终协议的断言只在 F07 记账。不能用夹具冒充实际生成、编译或执行。独立里程碑不等待其他领域的包和 F07。

- G05 `IncrementalityTests.cs` 重用同一 driver 的返回值，基线是两个程序集、每个两个根。依次无修改、只改空白、改 alias、改一个已用构造参数类型、移除首声明、交换文件输入顺序、换绝对工程路径。前三轮和最后两轮所有保留的输出字节一致；变更类型只重发受影响根；删除后旧文件消失。检查每个 Emit 的 TrackedSteps 与输出键，同一输入次序的空白变更不可触发 New/Modified。增删、重排另按 hint 对照字节和实际重算次数，单列驱动位置变动。另将同一错误向下移动两行，诊断位置同步移动。对应 Roslyn [MultipleInputs_RemoveFirst_ModifySecond](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/CSharp/Test/Semantic/SourceGeneration/GeneratorDriverTests_Attributes_FullyQualifiedName.cs)。
- G05 加预编译库 `public sealed class Reader { public Reader(IAudit audit) {} }`，IAudit 可见但未提供。应用仅以 KxBind 引入 Reader 并导出。缺项唯一 KXDI001 定位 typeof 内 Reader，附 Reader(IAudit)、参数 0。标记向下移动两行，诊断跟随，追加显式依赖恢复。再用外部装饰器内层之后的参数复测，序号 1。SDK 11.0.101 Roslyn 5.12 独立元数据实验中参数无用户源位置，当前语法类型的零基坐标从 (0,15) 移到 (2,15)。
- G06 `FailureTests.cs` 在语义读取、图遍历和 AddSource 前分别取消，取消不变为用户错误或 CS8785；从最后成功的 driver 重跑与新 driver 完全相同。向一个根注入图错误，其他根继续生成。交换本插件与两个提供 JSON 和 SQLite 输入边界的测试生成器的注册顺序，使用用户声明和预编译引用，两次结果相同；刻意引用另一生成器刚输出的类型时必须拒绝依赖该顺序的方案。
- F07 联合复验由本模块组织，使用 Rpc、Configuration、Core 真实声明，分开编译公共 DTO 与应用。先仅改注释，再将 DTO 的公开 wire 字段从 int 改为 long 并同步期望。前者零内容变化；后者依赖具体字段的读取器和描述符必须更新。只转发 DTO 类型的代理及无关 DI 根不变。候选包驱动的两端消费者必须编译、执行大于 Int32 的无损值且运行时不含 Roslyn。

G12 `OutputDependencyTests.cs` 分两组运行。先对 Design 的 App 验证读取 ReadSlot 零构造，同一 scope 的 Read 与 Get(ReadSlot) 引用同一包装对象，异步释放从外到内各一次。仅从 v1 夹具删去 KxSlot 构造器的第三参 factory（替身构造体同步改为不使用该参数），该根仅 KXGEN002，定位 KxComposition 且附缺失的三参签名，零产物。不调用缺失的导出，把消费者行为验证留在成功轮。

第二组在测试注册路径中令 A 发 Reader，B 直接依赖 A，C 独立发 Writer。A 单独引用可变的 v1 签名。复用 driver，依次运行成功、删签名、恢复，输出分别为 A+B+C、C、A+B+C。中间轮只有 A 的 KXGEN002，旧 B 消失，C 字节不变。增加依赖 B 的聚合表后它与 B 同步撤销、恢复。再省去 A 的整个注册但保留 B 的 Requires，只有 B 报缺失 A 的 KXGEN002。补回 A 并倒序注册，结果与原序相同。F07 复跑 G11–G13，另用同编译的 KxJson 根与 Rpc 适配器替换 A、B，非法 JSON 版本只在根报 KXSERIALIZATION001，修复后两者恢复。

### 从独立夹具到 F07 联合复验

独立阶段的 G07 检查 Core/Composition 和当前已接入特性的角色、顺序及输出。G08 核对协议版本、缺失签名和通用冲突，专属诊断只对已登记特性运行。G09 用 DTO 签名夹具验证字段值模型、引用程序集可见性和增量失效。G10 用手写同签名服务和槽夹具验证生成装配的图、槽导出与工厂绑定。分别记录在本模块执行的断言集合。

F07 使用真实领域实现，完整复跑 G03、G04、G07、G08 的领域诊断、G09、G10 和双程序集增量用例。联合验收必须覆盖全部 17 个特性，记录各自的实际输入、角色和消费结果。以下列出完整向量。

G07 `FeatureRegistrationTests.cs` 根据 Design 表逐一启用 17 个特性。其中 Core/Composition 为生成器本身交付，Core 的运行时单独验收。其余 16 个领域分别提供能触发每个 Role 的最小声明和同域反例。每轮只安装该领域必需的包及候选插件，比较 `(Module,Role,Owner)` 集合、生成文件名、公开成员和可执行输出。另将全部 17 个特性在同一消费者中启用，输出键集合必须等于独立集合按所有者归一后的并集，每个键仅一次。SQLite 专用插件不进入这 17 项。除声明显式依赖的角色外，单特性测试不允许产生其他模块的服务、路由或导入。对 @assembly 聚合表随机打乱输入顺序 20 次，输出必须保持逐字节一致。

G08 `RuntimeSurfaceTests.cs` 制作公开签名相同但 Kx.Generation 元数据分别缺失、重复、为 2 的程序集，调用侧得到 KXGEN001。值为 1 然后删去槽构造参数 factory、已编译 DTO 的静态 JsonCodec getter 或一个必需的委托形参，均为 KXGEN002。只移除显式请求的 RPC 桥应得到 KXRPC005。再添加无关 public 方法，旧消费者仍通过。缺失的是未使用运行库时不得发不相关的诊断。分别预占导出名、标记 DTO 的 `JsonCodec` 和 `__KxJsonCodec`。前者报 KXDI006，后两者每次只报一条 KXSERIALIZATION005，定位已有成员且不发射冲突根。另构造无领域专属码的重复 hint name，只有此类通用冲突报 KXGEN003，不覆盖已有实现。

G09 `SharedDtoTests.cs` 采用 Design 的 catalog.change 声明（单独建消费者，区别于 Serialization 示例）。独立阶段对照 DtoShapeReader 的源码与引用结果，Revision、Label 的 Ordinal 是 0、1，二者带属性目标的规则及可空性保留。以下字节和运行调用由 F07 验证。分别在一个程序集和“契约程序集 + 两个消费程序集”运行。输入 Revision=9007199254740993、Label="v"，期望精确 UTF-8 JSON `{"Label":"v","Revision":"9007199254740993"}`，无 BOM、无尾 LF。Serialization 的 JsonCodec 只在契约声明方生成一次。HTTP、Hub 两个客户端同用该编码，不允许为已标记类型再产生字段读取器。将同一消息经用户声明的 ChangeCodec 交 Messaging 和 Cache，拆开各自外层帧后内部 JSON 同字节，读回 long 保持精确。去掉 KxJson，只给 RPC 自有 codec 验收，不再编译依赖已删除静态属性的适配器。另将有 long 的 DTO 用作 AI 工具输入，预期仅 KXAI003。对生成的同一 DTO 只改 NotBlank 验证规则，序列化、缓存和 RPC 字段模型均不应因无关诊断位置变化重发。

G10 `CompositionBridgeTests.cs` 按 ServiceGraph 例子将同一 CatalogSlot 传给 HTTP 与 Hub，记录槽引用、构造次数和身份。访问槽本身不触发构造，授权或验证失败仍为零，两个合法调用各产生一份 scoped 目标和代理。将 Build 首参由 CatalogHandler 改成 ICatalog，只有 KXDI003；改成当前轮生成的 ICatalogProxy 类型则 KXDI005。把该类型仅放回工厂方法体后，在同一轮编译成功。

G14 `CompositionInputTests.cs` 独立组用两个测试生成器，一方发 PostInit 的 Early 和常规的 Later，另一方以 GetTypeByMetadataName 读取。用户体中 new Later()。倒序注册后仍须读到 true、false，最终编译零错误。该对照已在 SDK 11.0.101、Roslyn 5.12.0.0 实测，两次均符合，不代表 Kx 已运行。再用签名夹具分别给同一根追加一个默认项和一个显式项，验证用户胜出、取消输入后回到默认、互换顺序字节不变、两个导出返回同一槽。独立消费者从实际插件包加载，不要求 Boot 或 Repositories 包就绪。联合夹具另按 VAL09 增删同键检查，验证变更只重发受影响的装配和传输签名，删除检查及链导出后复原。

F07 使用 17 个真实特性。Boot 的最小集合包含 Core/Composition，公共根按 UnitKey 合并一次，不能把这一合法依赖计为多余产物。用 BT03 改时钟，用 A15 检查代理，删时钟后撤销 Application 和该根 Composition，其他根不变。另建单独预编译的 Shop.Schema，应用声明 Repository 与两个 RepositoryQuery，执行 IOrderRepositoryImpl 工厂并核对 Implementation 仅一份。无效查询只报 KXREPOSITORIES 领域码，诊断夹具去掉对失败类型的用户调用。把 IOrderRepositoryImpl 放进同编译 KxProvide 参数则 KXDI005。保留手写工厂体时成功。领域标记扩展只更新已有角色，禁止重复发射 MessageDispatch、Routes 或 JobTable。

### G15 多实现接入与兼容回归

- M1 将 Primary 加到 PostInit 的 KxBind、KxProvide 可命名布尔属性。省略和 false 生成相同规范值。`PrimarySelectionTests.cs` 以 Design 的 Delivery 为输入，IRate 只读 Price，AirRate 和 RoadRate 的无参构造各增独立计数，价格分别为 12 和 7。Comparison 构造器记录 preferred 与 all。旧单绑定 road 时 Rate 给 7。
- M2 在 `Features/Core/` 的声明投影和标量解析建立每组唯一首选索引，列表不读这个索引。添加 air 并标记 road，在同一 scope 调用 Rate、Compare、Rate，稳定给 7、[12,7]、7。两实现各建一次，Rate 与 preferred 和 all[1] 引用相同。换成返回 IRate 的 `[KxProvide("road", KxLife.Scoped, Primary=true)]` 工厂，结果相同。加入 Key=bulk、Profile=edge 的其他首选不影响默认组。只保留 Rate 导出时 air 槽和构造数都为零。首选工厂失败不得调用 air 兜底。
- M3 只保留 Rate 导出并删除 compare 注册。撤回首选只得一条 KXDI002，定位 KxExport，候选 air、road。仍不导出 Compare，只恢复 compare 注册，同轮得两条，分别在 Rate 与 preferred，整根无输出。另将两项均设首选只得一条 KXDI002，定位 road 的 Primary，再将消费者改为只依赖列表仍拒绝。恢复两个导出和唯一首选并切至 air，Rate 改为 12。加入 Singleton 持有包含 Scoped 的列表仍报 KXDI004。
- M3 同一 driver 先 road 再 air，对照 CompositionPlan 中 Rate→road、compare→[road,air,road] 变为 Rate→air、compare→[air,air,road]。故意保留旧指向必须检出。比较重排前后导出、边和 Composition 源码，语义不变时全部一致，改首选只更新受影响的根。独立 M4 用已打包插件和签名夹具。F07 使用真实 Core、Boot，把两项导出和绑定移至带 StandardStarter 的 Kx.Generated.App，对照同一执行结果和 v1 注释的选中 id、导出及有序依赖，混入上一轮旧注释须失败。
- 本地 2026-12-24，SDK 11.0.101、Roslyn 5.12.0.0 在 C# 14 和 15 读取两个同类多次标记。显式 Primary=true 对应一个布尔 NamedArgument，未写属性时集合为空。主键与绑定顺序不能取自属性数组下标。该实验没有执行 Kx 生成器。

**G16**　F07 在真实 17 项登记后，按 G07 逐域增加、删除、换错版再恢复。CA11 保留 StandardStarter 的无键时钟与 prices 键的单例 ICacheCodec，单独引用内存实现仍缺缓存绑定，追加显式 UseMemoryCache 后成功，自备同键 ICache 后默认退让。单独 Scheduled 只需 Scheduler 与 Core，引入 Integration.Groups 仍只有本地项，加 DurableSchedules 后同一调度只进持久项。加带 Chunk 的 Job 后仍只发一份 JobTable。RPC 同接口双绑定删一条必需流桥，整接口停发，第二个独立非流接口保持。对每步比较增量重跑和干净编译的角色、诊断与源码。

**G09 签名夹具的引用集。** 编译器自身与应用分别锁引用。2026-12-24 用 SDK 11.0.101 自带的 Roslyn 编译 DtoShapeReader 手写签名消费者，显式传入 `-nostdlib -warnaserror`。其 Microsoft.CodeAnalysis 依赖 System.Runtime 10，配 11.0.1 的 net11.0 参考程序集会报 CS1701。改用 Microsoft.NETCore.App.Ref 10.0.16 的 net10.0 全部参考程序集，正例零诊断。只把第二个 CancellationToken 形参改为 int，调用点仍报 CS1503。禁止忽略警告或混用这两组引用。此对照仅验证共享形状的编译边界。实际插件仍按本页的打包目标与两版应用消费者分别验证。

## M4 发布验收

`tests/consumers/Kx.Generators.cs` 用签名夹具分别执行无插件手写、仅本插件、与测试分析器并存、与测试生成器并存四组。候选插件必须由实际 NuGet 包加载。与真实 Analyzers 的组合在 F08 验收。SQLite 专用插件独立发布，双方包就绪后另做共存回归，不能作为本模块 M4 或 F07 的前置项。固定 SDK 编译器和 Roslyn 5.13 驱动分别加载。检查无 CS8032、CS9057、CS8785 和缺失 DLL，包中无 lib/runtime 资产，无传递 Roslyn。net10.0、net11.0 消费者发布后检查实际调用、裁剪和模块隔离。当前 NetWasm（N）只运行生成的消费代码。保留每个变异的输入、诊断、源摘要、步骤状态、实际解析次数、峰值分配、冷/热编译时长、生成/压缩字节及工具链版本。不得把锁定源码快照当作包可安装的证据。

**G16**　从独立本地源打包 PriceBook，检查 nuspec、包内路径、`dotnet msbuild <项目> -nologo -t:ResolveLockFileAnalyzers -getItem:Analyzer` 输出中筛选的 Kx 插件及 AssemblyRef。用只安装 PriceBook 的干净下游通过库的传递依赖 Core 创建根和作用域，再调 Current，结果仍为 42，下游无插件、无新增 Kx 生成树。把测试副本 PrivateAssets 改成 none，必须在 nuspec 检出泄漏。记录空输入与单根的生成时间、分配和输出体积，基线按现有性能门执行。

## 上游行为与实施映射

唯一主参照为 dotnet/roslyn 主线 41e83418 的增量生成驱动。以 [`GeneratorDriver.RunGeneratorsAndUpdateCompilation`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/Core/Portable/SourceGeneration/GeneratorDriver.cs#L66) 和 [`GeneratorDriverTests.IncrementalGenerator_Runs_Only_For_Changed_Inputs`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/CSharp/Test/Semantic/SourceGeneration/GeneratorDriverTests.cs#L1769) 约束输入、失效和产出，消费端仅调用公开 Roslyn API。第 3–4 步补用 Pure.DI 的依赖图用例，解决 Roslyn 本身没有定义的服务生命周期与代码增长问题。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [`GeneratorDriver.RunGeneratorsCore`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/Core/Portable/SourceGeneration/GeneratorDriver.cs#L231) | [`GeneratorDriverTests.IncrementalGenerator_PostInit_AddEmbeddedAttributeSource_Adds`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/CSharp/Test/Semantic/SourceGeneration/GeneratorDriverTests.cs#L2501) | 由 `KxGenerator.Initialize` 仅一次登记内部标记定义，领域特性须由直接声明触发。 | G01 无标记、同名假特性、仅 SQLite 的三组领域输出数均为 0。 |
| 2 | [`SyntaxValueProvider_ForAttributeWithMetadataName.ForAttributeWithMetadataName`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/Core/Portable/SourceGeneration/Nodes/SyntaxValueProvider_ForAttributeWithMetadataName.cs#L83) | [`GeneratorDriverTests_Attributes_FullyQualifiedName.FindCorrectAttributeOnTopLevelPartialClass_OneAttributeOnOnePartInDifferentFiles`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/CSharp/Test/Semantic/SourceGeneration/GeneratorDriverTests_Attributes_FullyQualifiedName.cs#L2029) | 在 `BindingReader.cs` 按全名过滤、校验程序集后将 partial 片段归于同一所有者；候选只保留字段值。 | G07 每次只启用一个领域，20 次重排后输出名称与字节完全一致。 |
| 3 | [`LifetimesValidatorVisitor.Visit`](https://github.com/DevTeam/Pure.DI/blob/c97a46673b2db8168d4757627b24ce33e65c53bb/src/Pure.DI.Core/Core/LifetimesValidatorVisitor.cs#L26) | [`LifetimesTests.ShouldSupportSingletonScopedPerResolveInEnumerable`](https://github.com/DevTeam/Pure.DI/blob/c97a46673b2db8168d4757627b24ce33e65c53bb/tests/Pure.DI.IntegrationTests/LifetimesTests.cs#L170) | 在 `Features/Core/Graph.cs` 追踪每个集合成员的实际所有者，把检查扩展到命中可选参数、工厂和装饰器。 | G02 经过列表捕获 Scoped 报 KXDI004。G03 列表按 id 为 a,b，装饰按 10→20 进入。 |
| 4 | [`LifetimesValidatorVisitor.AppendDependency`](https://github.com/DevTeam/Pure.DI/blob/c97a46673b2db8168d4757627b24ce33e65c53bb/src/Pure.DI.Core/Core/LifetimesValidatorVisitor.cs#L17) | [`CycleCodeGrowthTests.ShouldGrowLinearlyForScreensWithOverrideReadingDiamond`](https://github.com/DevTeam/Pure.DI/blob/c97a46673b2db8168d4757627b24ce33e65c53bb/tests/Pure.DI.IntegrationTests/CycleCodeGrowthTests.cs#L113) | 由 `Graph.cs` 拒绝环，`SlotEmitter.cs` 按可达节点生成唯一槽。只迁移菱形增长压力，不保留上游的延迟循环模型。 | G04 512 层有 1537 槽、2048 条边。G10 工厂把自身接口作为依赖只报 KXDI003。 |
| 5 | [`GeneratorDriver.UpdateOutputs`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/Core/Portable/SourceGeneration/GeneratorDriver.cs#L485) | [`GeneratorDriverTests.Generator_HintName_MustBe_Unique_Across_Outputs`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/CSharp/Test/Semantic/SourceGeneration/GeneratorDriverTests.cs#L480) | 在 `Pipeline/HintNames.cs` 预留角色、声明和名称，冲突时先抑制发射，禁止后到覆盖。 | G12 上游失败撤销所有下游，G13 拒绝保留名和集合出口。G08 预占 DTO.JsonCodec 仅报 KXSERIALIZATION005，通用 hint 冲突报 KXGEN003。协议 2 报 KXGEN001，引用库缺 getter 报 KXGEN002。 |
| 6 | [`GeneratorDriver.GetRunResult`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/Core/Portable/SourceGeneration/GeneratorDriver.cs#L183) | [`GeneratorDriverTests.IncrementalGenerator_Can_Add_Comparer_To_Combine_Node`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/CSharp/Test/Semantic/SourceGeneration/GeneratorDriverTests.cs#L2024) | 在 `Pipeline/Models.cs` 按内容比较数组，诊断位置和可发射内容分开追踪。 | G05 只改空白不重发，原错误下移两行准确定位。F07 修改公开字段只更新引用它的绑定。 |
| 7 | [`GeneratorDriver.SetGeneratorException`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/Core/Portable/SourceGeneration/GeneratorDriver.cs#L578) | [`GeneratorDriverTests.Cancellation_During_Execution_Doesnt_Report_As_Generator_Error`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/CSharp/Test/Semantic/SourceGeneration/GeneratorDriverTests.cs#L734) | 在 `KxGenerator.cs` 透传取消，在 `Pipeline/Diagnostics.cs` 只处理可预期的输入错误。内部异常保持失败。 | G06 三个中断点均无 CS8785，重新执行输出与干净驱动相同。 |
| 8 | [`GeneratorDriver.RunGeneratorsAndUpdateCompilation`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/Core/Portable/SourceGeneration/GeneratorDriver.cs#L66) | [`GeneratorDriverTests.User_Source_Can_Depend_On_Generated_Source`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/CSharp/Test/Semantic/SourceGeneration/GeneratorDriverTests.cs#L242) | 用 `SharedDtoTests.cs` 和 `CompositionBridgeTests.cs` 区分最终用户编译绑定与生成器读取其他生成产物，后者禁止。 | G09 仅生成一次 JsonCodec，9007199254740993 无损往返。G10 代理只出现在工厂体时编译成功。 |
| 9 | [BeanRegistrationsAotProcessor.processAheadOfTime](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-beans/src/main/java/org/springframework/beans/factory/aot/BeanRegistrationsAotProcessor.java#L30) | [注册与别名测试](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-beans/src/test/java/org/springframework/beans/factory/aot/BeanRegistrationsAotProcessorTests.java#L34-L58) | CompositionPlan 统一规范化原始注册，别名导出复用同一槽。 | G14 交换顺序等价，失效时撤销联动输出。 |
| 10 | [DefaultListableBeanFactory](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-beans/src/main/java/org/springframework/beans/factory/support/DefaultListableBeanFactory.java#L2090-L2113) | [DefaultListableBeanFactoryTests](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-beans/src/test/java/org/springframework/beans/factory/DefaultListableBeanFactoryTests.java#L1835-L1845) | 将首选候选前移到编译期，集合和显式键隔离。 | G15 重复首选稳定定位，换唯一首选只更新受影响的根。 |
| 11 | [ResolvePackageAssets](https://github.com/dotnet/sdk/blob/2b2b3b81a48ded73d2583c6eb1682ab6a5eb8790/src/Tasks/Microsoft.NET.Build.Tasks/ResolvePackageAssets.cs#L929-L946) | [GivenThatWeWantToUseAnalyzers](https://github.com/dotnet/sdk/blob/2b2b3b81a48ded73d2583c6eb1682ab6a5eb8790/test/Microsoft.NET.Build.Tests/GivenThatWeWantToUseAnalyzers.cs#L328-L344) | 从 SDK 实际选中的生成器资产核对目标和包，而后验证单驱动的领域输入。 | G16 空、单根和组合还原可区分。撤销后无旧产物。 |

完成第 1–2 步后，图解析与发射（3–4）、名称与失效（5–6）、错误恢复（7）并行。第 8 步先按独立阶段边界验证，真实消费链另在 F07 汇合。若增量结果与全新编译不同，独立阶段退回最后通过本地断言的生成器，联合阶段退回最后通过完整 G05–G13 的生成器与运行库组合。允许以同协议手写装配维持独立消费者，禁止用空输出或反射替代缺失代码。
