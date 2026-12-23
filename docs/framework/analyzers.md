# Analyzers · 编译期误用检查

在 Plan 根目录运行 `python3 eng/ci/schedule.py --module analyzers` 查阅任务依赖。文档 Python 校验不执行产品编译器。以下均为后续实现要求。

本模块持有 `src/Kx.Analyzers/`、`tests/Kx.Analyzers.Tests/` 和 `tests/consumers/Kx.Analyzers.cs`。领域专有规则及同名测试由各领域持有 `Features/<PascalModule>/`，统一驱动所有者负责汇总注册和 SupportedDiagnostics。插件与生成器分别实现、分别打包。早期用签名和程序集名准确的手写最小引用夹具，不要求整个生态已可用。

## M1 合同与负例

1. 创建 `Rules/Descriptors.cs`、`KxAnalyzer.cs`、`Analysis/KnownTypes.cs`、`Analysis/Locations.cs`。按 Design 的 analyzers.md 登记 ID、标题、类别、消息参数、级别与可配置性。使用编译器公开 CompilationWithAnalyzers 接口，分别保存普通编译诊断和插件诊断。每个正例先验证没有掩盖结果的类型解析错误。
2. N01 `DescriptorTests.cs` 先比较分析器实际规则表与生成器诊断清单夹具，不得重复 ID 或遗漏 SupportedDiagnostics。故意加入重复项，检查失败。以 pragma 和编译选项分别测试静态 Context 存储 Error 与直接调用 Warning，前者仍出现，后者可精确压制。Warning 作为 Error 时保留原 ID 与位置。删去一条注册后，用必命中的负例识别静默缺失。
3. `FixtureBuilder.cs` 支持带标记 span 的源、多个语法树、用户文件和生成文件、已编译引用、相同全名不同程序集、别名、中文注释、CRLF/LF 和源文件重排。比较键是路径、UTF-16 源位置、长度、ID、参数，不依赖并发枚举顺序。禁止依靠 grep 文本判断语义。

N11 `ProtocolFixtureTests.cs` 从领域公开声明编译内存引用，按 Design 的 v1 符号表逐项断言程序集身份、AssemblyMetadata、解析到的完整名、元数和签名。缺材料或未命中预定分支均阻断验收。按独立生成器编号清单展开全部保留号段，和六条基础、八条领域金标查重，再按实际登记集合比较描述符。给清单变体额外放入 KXRELIABILITY001，N01 必须失败。各已接入规则都用实际违规复验消息。`stage: SaveAsync` 绑定 async void 方法组时，恰一条 KXRELIABILITY001，位置 SaveAsync，消息 `SaveAsync. Use a synchronous stage.`。只将期望参数改为 CommitAsync 必须检出差异。改为同步方法得到零条。

**N15**　在 `tests/Kx.Analyzers.Tests/RuleActivationTests.cs` 建立 PriceBook 消费项目，先用空引用、仅 Core、Core 加错误 Aop 三组最小签名夹具。保存编译开始时内部已绑定规则集合、操作回调命中和实际诊断，不能由诊断数反推是否安装。禁止公开测试开关。

## M2 分规则实现

| 编号与实现文件 | 负向输入 | 正向对照与断言 |
| --- | --- | --- |
| N02 `Rules/StaticContext.cs` | alias 指向 KxContext 的 static readonly 字段、KxScope 自动属性、参数类型为类 KxContextLease，经隐式引用转换直接赋 static object | 各一条 KXANA001，前两条定位标识符，第三条左侧。局部变量、普通参数、static KxSlot、同名异程序集类型均无诊断 |
| N03 `Rules/ProxyBypass.cs` | 具体变量、new 后直调、隐式 this、显式 this、base 调受保护成员 | 前两条各 KXANA002，后三条各 KXANA003，不重复。接口变量调用和未标记同名重载无诊断。以实现映射确认引用程序集的接口 |
| N04 `Rules/ContinuationEscape.cs`、`Rules/DroppedAwait.cs` | 返回 next、存字段、返回捕获委托、局部函数转换后赋属性、直接丢弃异步 next、丢弃 Pipeline.InvokeAsync、直接丢弃两种 DisposeAsync | 前四项 KXANA004，中两项 KXANA005，末两项 KXANA006。内部局部函数即时执行、直接 await、返回实际 Task、await using、无关同名方法均无诊断 |

另做盲区对照。把 continuation 存为 object 后再经未分析的委托传出，不要求静态规则发现；在实际代理返回后再调用，运行时必须拒绝 aop.invalid_next。用闸门使 Task 在策略退出时仍未完成，实际代理在 F08 检查 aop.unjoined。独立阶段只判定静态诊断。静态缺失不得视为放行结论。

N09 `OperationShapeTests.cs` 逐次替换同一方法体，直接 `next();`、`_ = next.Invoke();`、`Task<int> _ = next();`、`return next();` 的 KXANA005 个数依次为 1、1、0、0，前两者 span 分别为 next 和 Invoke。另以 `Task<int> _;` 预先声明真实变量再赋值，也为 0。普通 await 和 await using 无额外规则命中。静态 object 字段初始化为 Context、赋给同名实例字段、直接 Context 自动属性加初始化器，KXANA001 个数为 1、0、1。两个接口同时映射同一实现，this 调用只报 003，this.other 调用只报 002，显式接口变量零条。将调用名改成隐藏基类成员的非接口方法，零条。

N12 `OperationBoundaryTests.cs` 以 `C.Current = ctx;` 写入 KxContext。手写 `static KxContext Current { set { } }`、用户自动属性、生成 partial 中的自动属性、引用库公开属性分别得一条 KXANA001，位置依次为 C.Current、声明 Current、C.Current、C.Current。删除赋值仅第二组仍报。交换树顺序与并发设置后逐项相同。

N12 的领域组在直接 Never 回调内固定 `var r = await vendor.WriteAsync(req);`。以下 Resend 为同一条 `await vendor.WriteAsync(req);`，Unknown 为静态导入的 Observation.Unknown。非提前退出路径末尾补 `return r;`，各路径均能编译。按行验证 KXRESILIENCE002，命中只定位第二个 WriteAsync。把正例的第二次调用改成 LookupAsync，或在重发前覆盖 r，均为 0。

| 首次写后的代码 | 条数 |
| --- | --- |
| `if (r.Observation == Unknown) { Resend }` | 1 |
| `if (r.Observation == Unknown) return r; Resend` | 0 |
| `if (r.Observation != Unknown) return r; Resend` | 1 |
| `if (r.Observation == Unknown) { Log(); } Resend` | 0 |

**N15**　交付 Design 的静态 Descriptors、Register 及 KnownTypes 查询接口，用两个内部假领域注册实际 OperationAction，分开统计入口绑定和命中。移除 Data 的 CommitAsync 符号但保留其描述符时，描述符去重通过而 N10 的 writer 逃逸必须漏报，负控据此失败。恢复后每编译重新绑定，零跨编译符号。SDK 11.0.101 Roslyn 5.12 独立探针中类 lease 和接口 writer 转 object 都是 IsReference=true、IsBoxing=false，N02、N10 分别对只认装箱的变体检出漏报。

**N15**　复用 KnownTypes 的逐程序集核对，各分支只返回已绑定项。在同一进程依次编译空项目、违规 PriceBook、修复版本及空项目，预期 0、仅 KXANA006、0、0。再并发反序运行，无跨编译残留。修复为返回 ValueTask 并在外部等待。未绑定 Aop 时 Core 结果不变。

## M3 集成与故障

**独立验收边界。** M3 与 M4 只依赖本分析器、已接入的本地规则和公开签名夹具。每个已登记规则必须命中对应违规。源与生成代码并存用预置语法树复现，未接入领域只检查声明边界，不给其真实行为记通过。独立里程碑不等待 Generators、其他领域的包或 F08。双插件消费者和跨域错误归属统一由 F08 复验。

- N05 `GeneratedTests.cs` 将同一 partial 类型分在用户源和 auto-generated 源。用户片段有一个真实违规，生成片段含相同操作，期望总数 1，位置只在用户文件。交换文件顺序，修复后为 0。再把违规移入用户侧 partial 构造器，按所选编译器语法能力分别记录，防止重复回调。生成源码的运行时正确性由对应模块的包消费测试判定。
- N06 `IsolationTests.cs` 以两个不同引用集合同时创建 100 个独立 Compilation，交错重复 10 轮。一个包含 Kx.Core，另一个只有同名替身。并发与串行诊断集合逐项相同，无跨编译污染。至少两逻辑核心环境验证并发，单核只记串行。分别在开始、操作遍历、汇总时取消，重跑与干净启动相同，无 AD0001。
- N07 `DiagnosticTests.cs` 输入带 emoji、中文、空白变更和大小写别名，验证每个位置均属于本次编译对应树且不越界。用测试专用坏分析器报告另一棵树的位置和未声明的 ID，断言测试装置能检测失败。消息不得含原始参数字面量和绝对路径。
- N11 再把 `next(); scope.DisposeAsync();` 放在同一用户文件中。完整 v1 得 KXANA005、006 各一条。仅把 Aop 协议改 2，保留有效 Core，得 006 一条，N08 对 005 的必命中检查须失败。恢复得到两条。只移除 Sqlite 叶包，基础 CommitAsync 的异步 stage 仍报 KXRELIABILITY001。
- F08 复跑 N11、N12 全组并单独使用实际 Aop 运行库、Generators 与 Analyzers 的联合消费者，重跑 N01 的真实规则去重和 N08 全部向量。经别名声明带 ref 的代理接口方法，另有生成文件内同签名普通成员，预期恰好一条定位用户参数的 KXAOP002，零 KXANA 重复。改成单 DTO 后诊断清空、代理可调用。按 A17 分别用 `new IQuoteProxy(target,clock,positive).Read(7,ctx)` 和 `((IQuote)new IQuoteProxy(target,clock,positive)).Read(7,ctx)`，每组零绕过诊断、策略和目标各一次。每次仅改为对应的 new Quote() 原目标，须恰有一条 KXANA002、策略零次、目标一次。独立 N03/N14 以同形标记桩验证，标记换成其他工具、版本或同名非 BCL 类型都不得豁免。领域专有异步事务、重试嵌套和逃逸向量各自复用 N05–N07 骨架。

N08 `VersionAndOwnershipTests.cs` 独立阶段用版本 1 的公开签名夹具对每条已接入规则运行已知违规，确认依赖解析与回调实际命中。缺失引用时不生成虚假诊断。注入版本 2 或删去必要签名后，仅分析器消费者的正向命中测试必须失败，不能将零诊断判为可用。F08 换成真实运行库，先重放合法基线和版本变异。双插件消费者分别收到唯一 KXGEN001/002。F08 用以下独立用户源，真实引用 Kx.Core、Kx.Rpc、Kx.Rpc.Http、Kx.Http、Kx.Security、Kx.Serialization 及两个私有插件。声明以实际 v1 为准，RpcBinding.Http=0，KxJsonAttribute(string typeId,int version) 接受 1..65535，CredentialRef 是 Kx.Security 的 public sealed class，公开无参构造。分别在仅生成器和双插件下执行同一套输入。

```csharp
#nullable enable
using System.Threading.Tasks;
using Kx.Core;
using Kx.Rpc;
using Kx.Security;
using Kx.Serialization;
[assembly: RpcGenerate(typeof(Shop.ICatalog), RpcBinding.Http)]
namespace Shop;
[KxJson("catalog.update",1)]
public sealed partial record class Update(string Label);
[AccessSurface, RpcService("catalog",1)]
public interface ICatalog {
    [PublicAccess("catalog.v1.submit"), RpcOperation("submit","POST")]
    Task SubmitAsync(Update input, KxContext context);
}
```

先验证合法基线无错。仅换为 `CredentialRef Label`，Security 在同一用户成员报 KXSECURITY004 一次，禁止重复报普通字段类型错误和 KXANA，撤销禁止成员的 JSON、访问表与依赖 RPC。改为 `[property: SecuritySensitive] string Label` 再核对唯一安全诊断。恢复普通 string，再只将 JSON 版本改成 0，仅报 KXSERIALIZATION001。恢复 1 后所有输出和干净编译一致。另仅加载 Serialization 的读取器重跑 CredentialRef，以领域不支持的类型拒绝，不凭 Security 缺席而生成。

N10 `DomainOperationTests.cs` 在已接入领域规则的版本 1 夹具运行，F08 换真实包。CommitAsync 的 stage 由具名参数传入 async void 方法组、把静态类型为 IAtomicWriter 的 writer 直接经引用转换存入 object 字段、在同一 store 内再次提交，按次只得 KXRELIABILITY001、002、003。修正为普通同步方法、只调用 Put、把第二次提交移至外层 await 之后，各为零。用两个默认 Options 实例嵌套 RunAsync 得 KXRESILIENCE001，内层改成 MaxAttempts=1 清零。Never 回调中先等待 vendor.WriteAsync(req)，若返回 Unknown 再写同一 req 得 KXRESILIENCE002，换成 vendor.LookupAsync(req) 清零。相同源放在标记为自动生成的树中不报告，交换语法树顺序后用户位置不变。Sqlite 叶包缺席时只停用 CommitSqliteAsync 检查，基础提交违规必须仍命中。

N10 的 Data 分支由 Data 在驱动 M2 后实现。只读 Data 的 IDataWork、DataOperation、DataCommit、DataPropagation、IWriteSet、IDataSession（含只读 long Generation）、可选 Kx.Data.Projection 中的 ProjectionStore.Stage、ProjectionImage、ProjectionStamp 公开声明和 Repositories 的 CRUD 签名，按需提供具名依赖桩。以具名实参传 async void 方法组 SaveAsync、异步 lambda、Transaction<object> 的回调以引用转换把 Task 作为 object 返回，分别只报 KXDATA001，参数 0 为 SaveAsync、async、Transaction。改成同步且已物化的结果清零。把 w 赋到字段、外部局部变量、存储的闭包中分别命中 KXDATA002。在同步 stage 内调 CommitAsync 或 Transaction 分别只得 KXDATA003。顺序 StageUpdate、StageInsert、StageDelete、Publish 及 Transaction 内合法 Nested 各零条。移除 Repositories 后前三条规则仍须命中。另建同名异程序集夹具保证零误报，真实包由 DA05、DA06 和 F08 复测。

N10 增加 Data 回调来源矩阵。令 work 静态类型为 IDataWork，op 为 DataOperation，reply 为 ReadOnlyMemory<byte>，d 为 dynamic。分别替换 `work.CommitAsync(op, stage, reply)` 和两种 Transaction 的回调实参。每个负例单独编译并确认没有 C# 本身的错误，按 Design 断言 KXDATA001 一条、位置与英文参数。再以 pragma、NoWarn、规则级别 none 复跑，结果不变。

| 输入 | 期望 |
| --- | --- |
| 直接 `w => {}`、`static w => {}`、`tx => 1`、同编译非虚同步方法组或局部函数、括号包裹和具名实参重排 | 0 条。以同程序集第二个源码文件提供实现体也通过 |
| 单赋值局部 v、转发参数、字段、属性、工厂返回、条件选择、组合委托、`new Action<IWriteSet>(Save)`、`(Action<IWriteSet>)Save`、`(Action<IWriteSet>)(object)v`、`(Action<IWriteSet>)d` | 定位实参表达式。即使 v 初始值为合法同步 lambda 也拒绝。Transaction 用对应 Func 类型复跑 |
| 原同步方法改为引用程序集方法组、抽象或可改派的虚方法组、接口方法组、`v.Invoke` | 定位方法名。引入同签名外部 async void 和外部普通 void 均拒绝 |
| `w => v(w)`、`w => d.Apply(w)`、`w => SaveAsync(w)`（同编译 async void）、`tx => (object)Task.CompletedTask` | 分别命中转发、动态调用、异步调用、异步返回。同步 `tx => next()` 且 next 返回 int 则 0 条 |
| `work.CommitAsync(op,d,reply)`、`work.Transaction<int>(d)`、`work?.Transaction<int>(d)` | 每项定位入口名。换成 `d.Transaction<int>(d)` 时成员组为空，0 条并记为未覆盖，禁止当作同步证明 |

同一组以未加载插件、去掉协议元数据及生成文件复跑，N08 的必命中断言应能区分这些未覆盖路径。SDK 11.0.101、Roslyn 5.12.0.0 的独立语义探针已观察到 lambda 和方法组的隐式 DelegateCreation，显式转换与 new 的非隐式节点，局部变量与参数的 LocalReference、ParameterReference。静态 IDataWork 接收者加动态实参时 GetMemberGroup 返回对应入口，包含条件访问；接收者本身为 dynamic 时为空。另以最小仓库签名桩编译 [订单示例](repositories.md) 中的 CommitAsync、Transaction 调用，两项均得到隐式 DelegateCreation，目标 AnonymousFunction 的 IsAsync=false。该探针只检查 Roslyn 操作形状，未执行产品诊断。

N10 的 DA14 迁移夹具与 RP17 夹具在同一个直接同步 stage 内先 StageUpdate 再 `store.Stage(w, image)`，换为 `store.Stage(image: image, writes: w)` 复跑，两组 KXDATA002 均为零。分别改成 `saved = w;` 再用 saved 进行 Stage（saved 是回调外字段），或在回调内把 `() => store.Stage(w, image)` 保存为字段的委托。两例各在第一次逃逸的 w 上报一条 KXDATA002。合法调用不能抵消已发生的逃逸。移除投影成员后重复原始字段逃逸测试仍须命中，F08 以真实 Data 和可选 Data.Projection 声明复验。

N13 `ConsumerBuildTests.cs` 在空项目从候选包直接加载分析器，使用独立 Core、Aop 元数据夹具。按 Design 的两行例子先编译 Wrong，再改为 CloseAsync 并 await，分别得唯一 KXANA006 和零条。尝试 NoWarn 与 pragma 均不得隐藏 006。仅将某一具体调用的 KXANA002 提升为错误，改成接口调用后恢复。真实局部变量名为下划线时不得误报。SDK 11.0.101 自建两个方法的 Roslyn 语义探针已读到 Discard、LocalReference 两种目标。另核对 KXBOOT 和 KXREPOSITORIES 号段不与本插件重复，用 F08 复验真实双插件。

### N14 验证诊断实际生效并修复自调用

1. M1 在 `tests/Kx.Analyzers.Tests/ProxyCastTests.cs` 用本地签名夹具定义有 KxProxy 的 IFind，Read 方法有 KxUse，Find 实现并有调用方 Preview。按顺序替换接收者为 `this`、`((IFind)this)`、`((IFind)new Find())`、构造注入的 IFind、接口局部变量及 `((IFind)(object)this)`。依次预期 KXANA003、003、002、无、无、无，均定位 Read。未标 KxUse 的同名成员、来自其他程序集的同名标记和生成文件均为 0。前两条的消息必须具体建议移动到独立服务。
2. M2 在 `Rules/ProxyBypass.cs` 对两个具体接收路径共用生成代理符号识别，再加一条只解一层直接转换的分支，先核验源类型与接口实现，再进入既有合并与定位。C# 14/15、别名、显式接口实现、partial 声明跨文件分别复跑，重排编译树仍给同一结果。新增警告不能抢占生成器负责的签名错误。
3. M3 在消费工程的诊断副本加入 `_ = scope.DisposeAsync();` 和两条强转调用。`dotnet build --no-incremental` 的结果必须含一条 006 Error 和两条 Warning 002、003，按原始位置去重，忽略控制台重复摘要。换成 await 后将 002、003 提升为错误，应仅失败于两处 Read。拆为注入 IFind 后成功。删除插件或设置 RunAnalyzers=false 再放回负例，此时本验收必须因缺少预期诊断而拒绝。不得把缺失的诊断计作通过。独立 M4 从候选包重放，F08 另在真实接口执行 A16 的计数对照。
4. 本地 2026-12-24，SDK 11.0.101、Roslyn 5.12.0.0 双语言版本探针中，单次强转的两种源分别为 Conversion → InstanceReference 和 Conversion → ObjectCreation，均是引用转换且非自定义。接口入参及别名分别为 ParameterReference、LocalReference，双次转换的直接源为 Conversion。此处只验证编译器操作模型。

**N15**　N10 的投影桩分别切换为正确签名、旧命名空间、同名异程序集、协议 2、静态方法、ref 参数和错误返回类型。只有第一组登记一个受信形参，换序后仍绑定序号 0。每组都有独立字段逃逸控制，均命中 KXDATA002。只留 Data 与 Core 的编译仍须诊断字段逃逸。F08 换实际 Data、Projection 和 Repositories 重放。

## M4 发布验收

独立阶段对比无插件与仅安装本分析器候选包的签名夹具。F08 再用真实运行库执行无插件、仅分析器、仅生成器、同时安装两者四种组合。核对每组诊断归属、成功编译的包引用及运行时依赖闭包。5.12.0 与 5.13.0 诊断驱动、固定 SDK 实际安装均需加载，无 AD0001、CS8032、CS9057。将干净项目和 1000 个真实用例的编译时间、峰值内存、回调数、逐文件诊断数分别归档。只改变用户空白时位置跟随、总数不变。相同源和相同生成器设置下，启用分析器前后成功消费者的公开 API 与运行行为一致，发布产物无 Kx.Analyzers 或 Roslyn。WASM 两条链分别检查消费包，不把编译器插件部署进 Worker。报告同时保留未覆盖输入类别和 N02–N07 的反例。

**N15**　F08 四种插件组合逐一打包修复后的类库并在空缓存下游编译。检查 nuspec、ResolveLockFileAnalyzers 的 Kx 资产、输出目录和程序集引用。下游未安装插件时零 Kx 编译资产，显式装 Analyzers 后违规副本再报 KXANA006。SDK 11.0.101 本地离线探针用两份独立 net11.0 示意插件验证了这四种选择。按无插件、仅分析器、仅生成器、双插件依次筛选实际 Analyzer 项，直接消费为 0、1、1、2。PrivateAssets=all 时四个下游均为 0，改成 none 后两个依赖都出现在 nuspec。产品仍须以 netstandard2.0 候选和规定 Roslyn 版本重测。

## 上游行为与实施映射

唯一主参照为 dotnet/roslyn 主线 41e83418 的诊断驱动。以 [`AnalyzerDriver.Initialize`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/Core/Portable/DiagnosticAnalyzer/AnalyzerDriver.cs#L394) 和 [`DiagnosticAnalyzerTests.TestReportingNotConfigurableDiagnostic`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/CSharp/Test/Emit3/Diagnostics/DiagnosticAnalyzerTests.cs#L1130) 确定并发、诊断归属和抑制原则。只通过公开回调实现检查。下表的 Kx 类型、代理和错误码来自领域契约，Roslyn 负责提供可复现的回调与位置语义。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [`AnalyzerDriver.FilterDiagnosticsSuppressedInSource`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/Core/Portable/DiagnosticAnalyzer/AnalyzerDriver.cs#L1207) | [`DiagnosticAnalyzerTests.TestReportingNotConfigurableDiagnostic`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/CSharp/Test/Emit3/Diagnostics/DiagnosticAnalyzerTests.cs#L1130) | 在 `Rules/Descriptors.cs` 标记不可配置的 Error，允许局部压制直接调用 Warning。 | N01 pragma 不得压制静态上下文错误，可压制代理绕过告警；重复 ID 注册被拒绝。 |
| 2 | [`AnalyzerDriver.ExecuteSymbolActions`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/Core/Portable/DiagnosticAnalyzer/AnalyzerDriver.cs#L1801) | [`DiagnosticAnalyzerTests.TestNoDuplicateCallbacksForFieldDeclaration`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/CSharp/Test/Emit3/Diagnostics/DiagnosticAnalyzerTests.cs#L675) | 在 `Rules/StaticContext.cs` 区分声明与写入，可报告的直接类型优先报声明，其他写入只报目标。 | N12 手写 setter 仍报左侧。N02 三个反例各一条 KXANA001，同名异程序集、不可变槽均为 0。 |
| 3 | [`AnalyzerDriver.ExecuteDeclaringReferenceActions`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/Core/Portable/DiagnosticAnalyzer/AnalyzerDriver.cs#L1911) | [`DiagnosticAnalyzerTests.TestInvocationInPartialMethod`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/CSharp/Test/Emit3/Diagnostics/DiagnosticAnalyzerTests.cs#L3170) | 在 `Rules/ProxyBypass.cs` 按实际接口实现解析调用目标，this 与 base 路径优先于一般绕过。 | N03 两个直接调用各报 KXANA002，三个内部调用各报 KXANA003，接口调用为 0。 |
| 4 | [`AnalyzerDriver.GetOperationsToAnalyze`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/Core/Portable/DiagnosticAnalyzer/AnalyzerDriver.cs#L3008) | [`DiagnosticAnalyzerTests.TestRegisterOperationBlockAndOperationActionOnSameContext`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/CSharp/Test/Emit3/Diagnostics/DiagnosticAnalyzerTests.cs#L3621) | 在 `Rules/ContinuationEscape.cs` 追踪本方法内直接逃逸，在 `Rules/DroppedAwait.cs` 区分丢弃、await 与返回 Task。 | N04 四个逃逸各报 KXANA004，丢弃调用与释放分别报 005 和 006，正确等待为 0。 |
| 5 | [`AnalyzerDriver.ShouldSuppressGeneratedCodeDiagnostic`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/Core/Portable/DiagnosticAnalyzer/AnalyzerDriver.cs#L626) | [`DiagnosticAnalyzerTests.TestGeneratedCodeAnalyzerPartialType`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/CSharp/Test/Emit3/Diagnostics/DiagnosticAnalyzerTests.cs#L1555) | 在 `KxAnalyzer.Initialize` 明确排除生成片段，定位仍以手写操作所在树为准。 | N05 交换 partial 文件顺序仍只报 1 条，修复后为 0。F08 签名错误只归 KXAOP002。 |
| 6 | [`AnalyzerDriver.CreateAnalyzerGateMapAsync`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/Core/Portable/DiagnosticAnalyzer/AnalyzerDriver.cs#L2251) | [`DiagnosticAnalyzerTests.TestConcurrentAnalyzer`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/CSharp/Test/Emit3/Diagnostics/DiagnosticAnalyzerTests.cs#L1405) | 在 `Analysis/KnownTypes.cs` 为每次编译独立建立符号表。禁止保存进程级用户符号或串行化所有分析。 | N06 100 个编译交错 10 轮与串行集合一致，零 AD0001，单核不计并发证明。 |
| 7 | [`AnalyzerDriver.IsInGeneratedCode`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/Core/Portable/DiagnosticAnalyzer/AnalyzerDriver.cs#L1255) | [`DiagnosticAnalyzerTests.TestReportingDiagnosticWithInvalidLocation`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/CSharp/Test/Emit3/Diagnostics/DiagnosticAnalyzerTests.cs#L1007) | 在 `Analysis/Locations.cs` 校验主位置和附加位置所属树，按 UTF-16 计算起点与长度。 | N07 假树和越界负例被识别，中文及 emoji 后的位置与标记精确一致。 |
| 8 | [`AnalyzerDriver.GetAnalyzerActionsAsync`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/Core/Portable/DiagnosticAnalyzer/AnalyzerDriver.cs#L2043) | [`DiagnosticAnalyzerTests.TestAnalyzerWithNoSupportedDiagnostics`](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/CSharp/Test/Emit3/Diagnostics/DiagnosticAnalyzerTests.cs#L1263) | 由 `VersionAndOwnershipTests.cs` 在每个已装载的规则集触发已知错误，防止回调缺席被当成干净编译。 | N11 核对独立签名及消息，N12 四条重发分支命中数 1、0、1、0。N08 版本不符时独立消费者的命中测试失败；双插件路径只有一次 KXGEN001，禁传凭证只报 KXSECURITY004。 |
| 9 | [AnalyzerDriver](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/Core/Portable/DiagnosticAnalyzer/AnalyzerDriver.cs#L960) | [TestReportingNotConfigurableDiagnostic](https://github.com/dotnet/roslyn/blob/41e834187be12e62d01cfc2255765abbf8ab36b7/src/Compilers/CSharp/Test/Emit3/Diagnostics/DiagnosticAnalyzerTests.cs#L1130) | 在实际消费构建验证不可配置错误和可升级警告。 | N13 用 NoWarn 时仍报告释放错误，修复后清零。 |
| 10 | [JdkDynamicAopProxy](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-aop/src/main/java/org/springframework/aop/framework/JdkDynamicAopProxy.java#L207-L208) | [AbstractAopProxyTests](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-context/src/test/java/org/springframework/aop/framework/AbstractAopProxyTests.java#L316-L324) | 将代理和当前对象的调用差异转成直接强转误用检查，普通接口参数仍以业务验证为准。 | N14 两种强转各一条准确诊断，修正后零条。 |
| 11 | [ResolvePackageAssets](https://github.com/dotnet/sdk/blob/2b2b3b81a48ded73d2583c6eb1682ab6a5eb8790/src/Tasks/Microsoft.NET.Build.Tasks/ResolvePackageAssets.cs#L989-L1011) | [GivenThatWeWantToUseAnalyzers](https://github.com/dotnet/sdk/blob/2b2b3b81a48ded73d2583c6eb1682ab6a5eb8790/test/Microsoft.NET.Build.Tests/GivenThatWeWantToUseAnalyzers.cs#L257-L271) | 对照 C# 的实际编译资产选择，同时检查签名绑定和下游传播。 | N15 错版投影不受信且不影响基础规则，包不传递。 |

第 1 步固定描述符后，并行完成第 2–4 步的三组规则与第 5–7 步的分析隔离。第 8 步先完成本地签名夹具，在 F08 复验双插件及领域组合。定位、严重度、版本或并发行为回归时，独立阶段退回通过本地 N01–N12 断言的分析器，联合阶段退回已通过 F08 的插件组合，并重新编译受影响消费者。不得以静默停用分析器或全局压制告警为通过条件。
