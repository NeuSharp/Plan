# Kx.Validation · 实施与 TestSpec

F04 的跨模块样本由本模块在 M3 定义，先用受控替身跑通。实际联合验证独立按 [联合用例表](gates.tsv) 和调度图执行，不给主包增加其他参与方的运行时依赖。

实施只引用 Core。下述取值均为待跑断言。先以手写样本建立预期，再对照生成器与跨模块入口。

## M1 合同与负例

以下只冻结签名、样本及手工预期，M2 实跑 VAL01、VAL02 和生成断言。

1. `src/Kx.Validation/{Contracts,Attributes,ValidationResult}.cs` 落下 Design 的 API 和参数检查，`tests/Kx.Validation.Tests/{Rules,Result,Paths,Budget,Chain}Tests.cs` 建独立测试。结果构造后改动传入数组，不得改变 Errors。错误数 33、路径含错误转义、错误码含空格、Truncated 与数量不符时拒绝。
2. VAL01 测试根 null、字段 null、空串、制表符、空格、U+00A0、中文与一个非 BMP 字符。Required 只拒绝前述 null 和空串，NotBlank 另拒绝制表和空格，U+00A0 通过。一个非 BMP 字符满足 Length(1,1)，孤立高代理项为 encoding。IntRange 两端和 long.MinValue/MaxValue 做 checked 对照，不准浮点往返。
3. VAL02 在 `tests/Kx.Generators.Tests/Features/Validation/` 用不匹配的类型、逆序范围、父子循环、重名字段和 ref 方法分别锁定 KXVALIDATION001 至 005 与源码位置。相同 DTO 由两个根引用，改一个根只重算其输出，文件调序不改变两者。单元编译包含正、负样本及生成物实际编译。给独立 sealed 根添加 `[Required] public string this[int i] => "";`，仅该根报 KXVALIDATION001 且无输出，普通根仍生成。移除标记后恢复且索引器访问数为零，Each 对已标列表仍按索引逐项访问。

VAL02 以 `[ValidateCall] void Put([NotBlank] string @context, [Required] string context1)` 生成末参 context2。输入 `(" ","x",ctx)` 仅得 /context 的 blank。源方法已有末参 KxContext ctx 时仍恰好三个参数。同时声明 Put(string s) 与 Put(string s,KxContext ctx) 并标记后得 KXGEN003，无残缺 CallValidator。

## M2 生成与预算执行

- `src/Kx.Generators/Features/Validation/{Parser,Graph,Emitter}.cs` 依次提取用户符号、判环、排序并生成短路判断、访问计数和路径片段。生成物只引用公开 API。构造不含反射的手写对照，按 UTF-16 确定性种子枚举控制字符、有效代理对、孤立代理项与转义组合。
- VAL03 声明 `[FieldName("a/b~c"), Each, IntRange(0,9)] int[] Items`，输入 [0,9,10] 得唯一 `("/a~1b~0c/2","range")`。另一个属性线名 `~1` 路径为 `/~01`。切换语言，文本可以改变，代码、路径、顺序不变。共享同一对象的两个属性各报告一次。ValidateCall 的参数名作为首段，不重复添加根段。
- VAL04 在深度 16/17、单列表长度 1024/1025、单字符串 65536/65537、总节点 4096/4097 边界检查正常或 limit。32/33 个错误均只返回 32 项，后者 Truncated 为真。超过上限的列表不读取元素。第 33 项错误后计数 getter 不得继续增加。取消和 deadline 同时到达时先取消，非输入原因的 getter 失败为 validation.fault。
- `src/Kx.Validation/ValidationChain.cs` 防御性复制外部 checks。VAL05 用三个计数检查器，local 无效时后续均为 0，第二个外部检查失败时为 [1,1,0]，第二个抛异常得 validation.unavailable。调用中取消和预算耗尽不转为无效值。检查器从不同时运行。

## M3 集成与故障

测试消费者在 `tests/Kx.Validation.Tests/Composition/` 复现 F04。在 VAL03 线名上同时声明相同的 `[JsonPropertyName("a/b~c")]`，经 Http、Rpc 及 SignalR 入口，比较编码前的路径与代码；HTTP=400，Hub 仅给协议允许的错误，目标调用计数 0。先拒绝权限时验证器计数 0。配置校验走 IConfigCheck，异常不能替换旧快照。注入带控制字符的输入，只允许静态代码和声明路径进入错误输出。流输入 [有效、无效、有效] 只提交第一次，读取 2 次，释放 1 次。组合消费者的引用不传播至主包。

### VAL06 从 JSON 到错误帧

在独立组合消费者使用 Design 的 Payload 输入，把属性顺序倒置、斜线改为 `\u002F`，两次结果仍严格按 range、blank 排列。比较 HTTP problem 的每个字段和数组内容，Hub Completion 必须有 0x1e 而无 result。缺 z、Items 中数字改为字符串或同名字段重复时在 RPC 绑定层报 rpc.payload，验证器计数 0。显式 z=null 能绑定并且验证返回 blank。独立 DTO 根与 Design 的 `[ValidateCall] void Submit([Nested] Payload payload, KxContext context)` 分开注册。调用链 local 使用 `new SubmitValidator(new IOrdersCallValidator(clock))`。原样本调用级依次得 /payload/a~1b~0c/2 的 range、/payload/z 的 blank，DTO 级去掉 /payload，两者各执行一次且 Truncated=false，业务调用 0。在未选 Boot 的独立调用验证器上删除参数 Nested 后调用级无错，改为 [Required,Nested] 传 null 仅得 /payload 的 required。

同一个 TraceId 下交错运行两个操作，首个令 33 个元素越界，第二个仅 z 为空。第一个内部只保留索引 0..31 且 truncated=true，第二个只有 /z 且 truncated=false，两份 HTTP 输出不得交换。额外构造 `/a~01`、`/a~2`、`a`，依次接受、拒绝、拒绝；第一个片段还原为字面量 a~1，只解码一次。用登记的测试 DTO 回放，错误数组出现 null、长度 33 或错误数为 1 且 truncated=true 均拒绝。

### VAL07 图遍历、调用级交接与释放

- M2 在 `BudgetTests.cs` 为 a、b、c、d 四个 Each 列表生成独立计数器。长度依次为 1024、1024、1024、1019，根 1 加属性 4 加元素 4091 恰为 4096，全部成功。把 d 改为 1020，第 4097 个节点恰为 `/d/1019`，返回 limit 且 d 的索引读取仅 1019 次。每个 Count 读取一次。长度 1 的数组加 Length(2,3) 和 Each，容器仅得 length 且索引读取 0 次。单测含空串与 null 的 Each+NotBlank，依序得 blank、required；字段 Required+NotBlank 对空串只报 required。
- M2 在 `ChainTests.cs` 用重复实例、17 个不同检查器、null 元素分别触发构造失败。外部检查器返回 null 或抛与当前上下文无关的取消异常得 unavailable，本地同类错误得 fault。第一个检查器挂起时替换组合根注册清单，旧调用仍执行旧第二项，新调用只执行新表。挂起期间取消则等首项 finally 完成，第二项调用 0，作用域释放一次。展示层注册 zh-CN/range=越界，zh-CN 得越界、zh 得 range，原结果不变。
- M3 在 `Composition/IssueProjectionTests.cs` 用等签名投影夹具，F04 以实际协议类型复跑。依次从 ValidationResult 转 RpcValidationException、HttpValidationException，复制后改变临时列表不影响结果。零项、33 项、1 项且截断均不能构造有效错误投影。32 项短路径且截断时内部标志为 true，HTTP 仅输出 32 个错误，不含 truncated；Hub 仅返回 validation.invalid。另用 32 条各含 2047 个 ASCII a 的单段路径，HTTP 只保留前 7 条且 problem≤16384 字节，内部仍有 32 条。故障和不可用分别得 500、503，均无 errors。独立测试载体 v1 的单行 UTF-8 `{"errors":[{"code":"range","path":"/d/1"}],"truncated":false}` 重读得一项无效，未登记 v2 解码次数为 0。主包依赖检查不得出现 Rpc、Http、Serialization。

### VAL08 与 F04 本地故障和停止条件

在 `ChainTests.cs` 以同一组样本分别直调和接入链，故障点依次放在首属性、Count、首个索引。进入时 now=9、deadline=10。抛出前同时推进到 10 并取消应得原令牌 OperationCanceledException，只推进时钟得 core.deadline_exceeded，两者都不变得 validation.fault、消息 Validation failed、Retryable=false。三例后续 getter、外部检查和业务均 0 次，不能返回 Violation。F04 另注入未停止的访问异常，HTTP 500 无 errors，Hub 仅 signalr.internal，不能伪装为 validation.invalid。换新上下文与有效实例，链通过，外部检查 1 次。

### VAL09 单一校验入口与切片

F04 真实应用验收从 [Boot](boot.md) 的 minimal 工程开始，将本切片放入 `tests/app/Program.cs`。按需加入领域包与受控替身，使用 `dotnet kx build`、`dotnet kx explain --format json`、`dotnet kx test-slice app` 检查实际注册、覆盖和运行结果。仅切片构建启用测试替身，单独验证生产构建不含替身。

1. M1 在空业务项目声明 Design 的 ISubmit 与 SubmitInput。使用 `tests/Kx.Generators.Tests/Features/Boot/ValidationTests.cs` 固化两种路径，漏 Nested、裸参数规则、双挂 Validate 报 KXBOOT005。无 UseService 的独立 ValidateCall 仍只生成 CallValidator。M1 只保存预期，M2 用公开签名夹具实测生成。
2. M2 由 `src/Kx.Generators/Features/Boot/Validation.cs` 建立链与依赖，`Features/Aop/` 发射嵌套步骤。用两个倒序登记的 check.20、check.10 检查器，对 0、1 分别断言仅 local、local→10→20→目标。10 返回无效后 20 和目标均为 0；以同键手写 local 替代，原 local 为 0，两份替代即使仅一份 Primary=true 仍报 KXDI002。同根加 Preview(SubmitInput q,KxContext context)，只给 Send 调用规则和替代。Send(0) 为 /q/Id，Preview(0) 为 /Id，链槽不同，替代只调用一次。
3. M3 在 `Composition/SubmitTests.cs` 用真实验证链和受控入口分别模拟代理、HTTP、Hub、RPC 两端，F04 再用真实绑定与应用切片。以同 trace 两租户交错进入，验证回调借用的 scope 与入口打开者同引用，外部检查和目标各取同一请求门面，链实例跨域不复用。RPC 双绑定用独立契约 [RpcService("shop",1)]、[RpcOperation("send","POST")] 与同样的 Send 形参，均按 shop.v1.send 绑定，双桥共用一条静态链声明。删除外部检查、导出及显式覆盖后，RPC 调用模式仍只接受带 scope 回调。Send(0) 双桥各报 /q/Id 且目标为零，尝试省略回调必须编译失败。仅撤下调用规则改为同编译默认对象模式才恢复直调入口，回调路径和默认路径的错误顺序一致。入口独占时计数 getter 只读一次、无第二个 Validate 步骤，校验无效不构造服务。DTO 模式得 /Id，调用模式得 /q/Id。检查器抛错得 unavailable，取消待 finally 完成，下一 scope 用新实例成功。禁止把计数值作为原始输入输出。
   - F04 再选两条 OrderDraft 操作，在源码中互换顺序且改变一个操作的检查器。根生成的 HTTP 与 Hub 工厂按 (Operation,形参序号,DTO) 自动接线。用有效输入确认各自检查器都只到正确操作，再传空白 Note，入口各验一次、目标构造和调用均为零。HTTP 仅给 /Note 的 blank，Hub 只给 validation.invalid。故意交换同型回调必须由有效输入计数检出。SDK 11.0.101 的同型委托对照可编译，互换后路径断言确实失败。将 DTO 迁到独立契约库，撤同键公开门面报 KXDI001，恢复后再跑。
4. M4 从已打包的独立项目跑下述矩阵，附检查顺序、有序路径与值泄露检查。VAL09 真实代理和入口生成步骤归 F04。与本地实验分别归档。

### 五个模块的本地对照实验

2026-12-23 在空 net11.0 控制台项目实测（SDK 11.0.101，`dotnet run -c Release`，无包）。CFG10 的简化输入用 `int.Parse(env ?? selected ?? "2", NumberStyles.None, CultureInfo.InvariantCulture)`，default 对应 null，prod 对应 "3"。依次构造不可变记录 (7,default)、(8,prod)，环境改 "5" 单独读得 5。给 9 输入 "x"，构造抛 FormatException，赋值未执行，旧读者与当前版本仍为 7、8。

复现实验可把下段放在启用隐式 using 的 Program.cs。SEC10 观察验证与归还，VAL09 观察 scope 与校验，CA11 观察读与回填，RS14 观察尝试。每行按以上七项输出累计值。

```csharp
int verify=0, release=0, scopes=0, validate=0, reads=0, fill=0, attempts=0;
Dictionary<(string,int),int> cache=[];
async Task<string> Run(bool permit,string tenant,int id) {
    try { verify++; await Task.Yield(); if (!permit) return "deny"; }
    finally { await Task.Yield(); release++; }
    scopes++; validate++;
    if (id<1) return "/q/Id";
    reads++;
    if (cache.TryGetValue((tenant,id),out int value)) return $"hit{value}";
    for (int attempt=1; attempt<=3; attempt++) {
        await Task.Yield();
        if (++attempts==1) continue;
        cache[(tenant,id)]=++fill;
        return $"miss{fill}";
    }
    throw new Exception();
}
foreach (var (p,t,id) in new[]{(false,"A",0),(true,"A",0),(true,"A",7),(true,"A",7),(true,"B",7)})
    Console.WriteLine($"{await Run(p,t,id)}={verify}/{release}/{scopes}/{validate}/{reads}/{fill}/{attempts}");
```

实测依次为 `deny=1/1/0/0/0/0/0`、`/q/Id=2/2/1/1/0/0/0`、`miss1=3/3/2/2/1/1/2`、`hit1=4/4/3/3/2/1/2`、`miss2=5/5/4/4/3/2/3`。只核验 C# 逐次控制流、finally 和计数预期。字典、布尔许可和首轮失败均为替身，不覆盖并发、真实身份、版本键、时钟、生成代码、Kx 包或 WASM。产品验收必须重跑同序列和各页故障用例。

### VAL10 取回原校验结果，禁止为取详情重跑

1. M1 在 `tests/Kx.Validation.Tests/InputFailureTests.cs` 固定派生异常与基类捕获。构造空、有效、含 1 项、含 32 项且截断的结果，分别断言拒绝前两者、后两者保留原引用、顺序和 Truncated。清空传给 ValidationResult 的源列表后明细保持，异常 Message、Error 和 InnerException 中均无请求值。
2. M2 在 `src/Kx.Validation/InputValidationException.cs` 增加公开类，VAL09 对应的代理模板只改校验无效分支。成功的返回、请求级检查和停止条件不变。直接使用链的应用仍返回 ValidationResult。以无 Validation 引用的代理验证没有新增类型依赖。
3. M3 在 `tests/Kx.Validation.Tests/Composition/InputFailureTests.cs` 装入 VAL09 的 check.10，让第一次检查返回 `("/q/Id","stock")`，第二次通过。记录第一次调用 local=1、10=1、20=0、业务=0，catch 后格式化两次仍是同一计数。负控显式重跑生成完整第二次业务调用，检查变 2，目标变 1。再让 10 抛故障，必须得到 validation.unavailable 且无字段。以同 trace 两个 scope 交错不同路径、两个 locale 的展示，结果不得交换。F04 用已有 HTTP、RPC、Hub 入口回放相同失败，比较编码前 Path、Code，协议线上不得出现异常类型或输入值。

**2026-12-24 本地对照。** 在隔离的 net11.0 控制台项目使用 SDK 11.0.101，清空 NuGet 源，以 `dotnet build -p:UseAppHost=true -c Release` 构建，直接运行宿主三次，逐字节比较输出一致。让第一次异步检查抛带只读问题的派生异常，第二次通过。捕获基类并取字段后检查数和目标数为 (1,0)，错误地再执行原请求变为 (2,1)。该实验只检验手写对照的区分能力，产品实现和 NetWasm 仍按本页验收。

### VAL11 · 规则结果与展示分开

1. M1 `tests/consumers/Validation/Standalone/` 只用 Validation 与 Core，手写 IValidator，冻结 Id=0、1、100 的预期，M2 实跑，分别产生 1、0、1 个错误。对无平台依赖的固定样本比较 Path、Code、Truncated。
2. M2 改成生成路径并重复 VAL10。对同一错误先用两种显式 locale 格式化，再换当前线程区域。缺词条显示 Code，前后原始错误完全相同。格式化替身调用不得出现在 Validate 内。
3. M3 分别在 F04 的传输夹具复跑嵌套路径。移除文本服务、禁用所有传输仍可运行本地规则。直接调用不存在的 HTTP 类型必须编译失败，改用对应适配项目成功。
4. M4 对比三端仅允许外壳差异，核对本地程序集无 HTTP、RPC、SignalR、Aop 或配置依赖。删掉一个路径转义步骤应能让三端断言同时失败。

## M4 独立验收

在 Plan 运行 `python3 eng/ci/schedule.py --module validation` 查阅任务和依赖。以下均为将来的验收要求。同一包在独立消费项目跑手工、生成及混合链，普通 .NET、NativeAOT、当前 NetWasm 逐目标留下强类型调用记录。比较生成代码与直接手写的分配、p95、压缩体积和构建时间。未用传输、配置或编译器不得被根化。保存 VAL01–10 的预期与实际、生成文件摘要、诊断和发布依赖到 `artifacts/framework/<sha>/validation/M4/`。F04 的两端结果单独随联合用例保存。规则顺序、路径及码变化视为公共行为变更，旧消费者重放一致前不作兼容发布。

VAL04 基准固定 Payload 的 z="ok"。长度 1、100、1024 各测全 0 和仅首项 10，预期为空或仅 /a~1b~0c/0 的 range，均不截断。仅在 100、1024 把前 33 项置 10，返回索引 0..31 的 range、Truncated=true，计数列表对照中索引 33 及以后读取 0 次。共八格可测，长度 1 的饱和格标为不适用。另以 32、33 个全为 10 的元素核对截断标志 false、true。手写与生成结果一致后才比较性能。

## 上游行为与实施映射

运行时主参照为 Spring Framework 7.1.1 的 Validator 体系。以 [Validator.forType](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-context/src/main/java/org/springframework/validation/Validator.java#L151) 和 [ValidatorTests.supportsForType](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-context/src/test/java/org/springframework/validation/ValidatorTests.java#L27) 锁定精确类型匹配。保留独立验证器、嵌套路径和结果收集，改为显式类型图、确定性预算与可移植的错误投影。DataBinder 的深度检查只用于推导拒绝边界，不自动扩展输入对象。

方法与装配入口另核对[Spring 方法校验](https://docs.spring.io/spring-framework/reference/core/validation/beanvalidation.html)，对应 VAL09。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [Validator.forType](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-context/src/main/java/org/springframework/validation/Validator.java#L151) | [ValidatorTests.supportsForType](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-context/src/test/java/org/springframework/validation/ValidatorTests.java#L27) | `Features/Validation/Parser.cs` 对声明类型做精确符号匹配，`Graph.cs` 在生成前拒绝循环和无效签名。 | VAL02 父子类型互指报 KXVALIDATION003，ref 参数报 KXVALIDATION005。 |
| 2 | [ValidationUtils.rejectIfEmpty](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-context/src/main/java/org/springframework/validation/ValidationUtils.java#L103) | [ValidationUtilsTests.validationUtilsSunnyDay](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-context/src/test/java/org/springframework/validation/ValidationUtilsTests.java#L59) | `Emitter.cs` 发射 Required 的空值与空串检查，保留单独空格。 | VAL01 null 和空串返回 required，单个空格通过 Required。 |
| 3 | [ValidationUtils.rejectIfEmptyOrWhitespace](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-context/src/main/java/org/springframework/validation/ValidationUtils.java#L179) | [ValidationUtilsTests.validationUtilsEmptyOrWhitespace](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-context/src/test/java/org/springframework/validation/ValidationUtilsTests.java#L117) | `Emitter.cs` 发射按固定码点集合判定的 NotBlank 与按 Unicode 标量计数的 Length，避免宿主空白表差异。 | VAL01 制表符为 blank，U+00A0 通过，非 BMP 字符长度 1，孤立代理项为 encoding。 |
| 4 | [AbstractErrors.setNestedPath](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-context/src/main/java/org/springframework/validation/AbstractErrors.java#L39) | [DataBinderTests.validatorWithErrors](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-context/src/test/java/org/springframework/validation/DataBinderTests.java#L1314) | `PayloadValidator.Validate` 用分段栈替换点号拼接，输出 JSON Pointer。每个标量只保留首项失败，不输出被拒值。 | VAL03 [0,9,10] 只得 /a~1b~0c/2 与 range。 |
| 5 | [DataBinder.setMaxNestedPathDepth](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-context/src/main/java/org/springframework/validation/DataBinder.java#L337) | [DataBinderTests.nestedPathDepthExceededDoesNotAutoGrowNestedPath](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-context/src/test/java/org/springframework/validation/DataBinderTests.java#L2308) | `Features/Validation/Emitter.cs` 在取下一层之前计算剩余预算，列表和总节点另计，不创建子对象。 | VAL04 第 17 段或第 4097 节点得 limit，列表长 1025 时元素读取 0 次。 |
| 6 | [ValidationUtils.invokeValidator](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-context/src/main/java/org/springframework/validation/ValidationUtils.java#L44) | [ValidationUtilsTests.invokeValidatorSunnyDay](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-context/src/test/java/org/springframework/validation/ValidationUtilsTests.java#L50) | `ValidationChain.ValidateAsync` 把同步委托改为本地规则先行和串行异步检查，区分无效输入、检查不可用和停止。 | VAL05 第二个检查失败时调用计数 [1,1,0]，抛错则为 validation.unavailable。 |
| 7 | [SimpleErrors.rejectValue](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-context/src/main/java/org/springframework/validation/SimpleErrors.java#L86) | [DataBinderTests.validateObjectWithErrors](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-context/src/test/java/org/springframework/validation/DataBinderTests.java#L1461) | `ValidationResult.cs` 只持有路径与规则码，错误帧映射留在调用级输出适配器，舍弃上游 rejectedValue。 | VAL06 同 trace 的两份结果分别为 32 项与 1 项，互不交换。F04 HTTP 400、Hub 无 result。VAL07 截断标志仅在内部保留。VAL08 故障不投影字段错误。 |
| 8 | [MethodValidationAdapter.validateArguments](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-context/src/main/java/org/springframework/validation/beanvalidation/MethodValidationAdapter.java#L214-L227) | [MethodValidationAdapterTests.validateArguments](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-context/src/test/java/org/springframework/validation/beanvalidation/MethodValidationAdapterTests.java#L75-L109) | Boot 只选一个验证器，保留参数路径并剔除拒绝值。 | VAL09 调用模式只报 /q/Id，DTO 模式只报 /Id，失败不进目标。 |
| 9 | [MethodValidationInterceptor](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-context/src/main/java/org/springframework/validation/beanvalidation/MethodValidationInterceptor.java#L152) | [MethodValidationProxyTests](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-context/src/test/java/org/springframework/validation/beanvalidation/MethodValidationProxyTests.java#L58) | 保留有界的本次错误集合，避免为展示问题再调用外部服务。 | VAL10 基类捕获后取字段，检查器只执行一次。 |
| 10 | [Validator.forType](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-context/src/main/java/org/springframework/validation/Validator.java#L151) | [ValidatorTests.supportsForType](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-context/src/test/java/org/springframework/validation/ValidatorTests.java#L27) | 绑定精确声明类型，规则执行不依赖展示端 | VAL11 |

并行顺序为先按 1 固定解析模型，再由 2–3、4–5 与 6 分别完成标量、对象图和执行链。在 7 汇总时先用手写 DTO 断言，再替换为生成物并复跑传输合同。回退须同时恢复上一版本的规则、字段名和错误清单。生成器不可用时只允许经过同一组向量验证的显式验证器，缺少规则直接拒绝装配。
