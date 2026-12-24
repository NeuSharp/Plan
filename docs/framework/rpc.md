# Rpc · 固定服务声明与两套传输对照

在 Plan 用 `python3 eng/ci/schedule.py --module rpc` 查看依赖。接口声明与生成器可先行。单次 HTTP、Hub 及两种流式桥在 M3 分别接入，使用同一套输入和对照，不互相依赖。以下用例均待执行。

## M1 合同与负例

1. 在 `src/Kx.Rpc/Contracts.cs` 固定三个 Attribute、形状、描述符和 IRpcJson。建立 `tests/Kx.Rpc.Tests/Fixtures/` 的 ICatalog v1、Find、Item、Watch、Change 和两个独立消费程序集。记录 find、submit 和 watch 对应方法名、HTTP 路径、Hub target、JSON、响应形状及错误白名单。
2. `tests/Kx.Generators.Tests/Features/Rpc/` 先写拒绝用例。泛型方法→KXRPC001，缺末尾 context 或嵌套流→002，非法 major、重复 operation 或重复绑定→003，递归 DTO、GET 集合→004，未引用请求的桥→005，同时指定不同 FieldName 与 JsonPropertyName→006，ClientOnly 的 POST 加占位符只报 KXRPC007。驱动与金标必须登记到 007。每种再修复一次验证旧诊断消失，且不会留下不可用的半份客户端。
3. 对照 [Spring HttpServiceMethodTests](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/test/java/org/springframework/web/service/invoker/HttpServiceMethodTests.java) 的 service、reactorService、typeAndMethodAnnotatedService、multipleAnnotationsAtMethodLevel，分别固化普通任务、流、名称合成及重复元数据的行为。JVM 运行时代理与 RxJava 类型转换不适用。手写 RpcMethod 和类型化 codec 的测试应先于生成器可用。

## M2 主实现

* `src/Kx.Generators/Features/Rpc/` 分为 ContractReader、DtoGraph、CodecEmitter、ClientEmitter、ServerEmitter、SchemaEmitter。DtoGraph 读取 G09 的 `Kx.Generators/Pipeline/DtoShape.cs`，按有序 operation 形成值相等模型，单方法变化不得使无关接口重新发射。分别只生成 HTTP、只生成 Hub、同时生成两者。以桥的契约双桩编译，查无重复定义、无反射读取、无隐式 JsonSerializable 生成顺序。两个程序集分别修改空白和同一 DTO 类型，记录增量追踪并复编两端，对应 F07。
* `CodecTests.cs` 输入 Int64 最小值、最大值、9007199254740993、decimal 1.2300、-0、NaN、字符串中的引号和多字节字符。长整数精确往返且为字符串，金额输出 "1.23"，负零规范化，NaN 拒绝。重名键（含转义后等值）、缺失必需键、null 与空数组、非法 UTF-8、过深节点、1025 项数组与 65537 单元字符串应按契约区分。未知字段跳过仍检查其内部重名。
* `SnapshotTests.cs` 逐项核对 GET 查询含空格、+、斜杠和汉字的 UTF-8 百分号编码，重复标量、未知键、GET 有正文、POST 带查询必须拒绝。分别导出 OpenAPI 与 TypeScript，断言 operationId 唯一、参数必需性、空返回 204、流媒体类型和 string 大整数，用户 context、身份和凭据引用均不出现。重排声明后输出逐字节一致。[HttpServiceProxyFactoryTests](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/test/java/org/springframework/web/service/invoker/HttpServiceProxyFactoryTests.java) 的 httpExchangeAdapterDecorator 和 requestValuesProcessorAddedAfterBuildDoesNotAffectFactory 对应 channel 装配和已冻结路由不受外部列表变更影响。

## M3 双传输与故障

1. `src/Kx.Rpc.Http/` 与 `src/Kx.Rpc.SignalR/` 各自实现公开 channel 端口和生成代码调用的编码辅助函数。测试放在同名 `tests/<包名>.Tests/`。真实比较放在外部组合应用中，禁止为测试增加两个桥的相互引用。使用无共享服务状态的固定目录，输入 item=7、租户 A，服务返回 Item(7,"月")。HTTP 200 与 Hub Completion 的 DTO 逐字段相同。提交成功 204 与无 result 的 Completion 等价。未知操作 HTTP 404 与 signalr.unknown 均不进入 handler，客户端映射 rpc.unknown，对应 F13。
2. 使用下文 R-Field 独立契约，把线名 a/b~c 的数组索引 2 设为非法值，确定两个入口在编码前均产生 /a~1b~0c/2 和同一规则码，服务构造数与调用数均 0，对应 F04。用真实批准、拒绝、撤权和授权源离线双桩分别检查 401/403/503 与对应 Hub 错误。传入身份形似合法的附加 JSON 字段不改变已核验的主体。对照 [Spring Messaging InvocableHandlerMethodTests](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-messaging/src/test/java/org/springframework/messaging/handler/invocation/reactive/InvocableHandlerMethodTests.java) 的 cannotResolveArg、exceptionInResolvingArg 和 invocationTargetException，分开记录绑定、验证、实际调用失败。
3. watch 返回 sequence 1..3。对照 SSE 与 Hub 的事件语义，逐项比较 Kind、Value、Cursor。阻塞第 2 项并取消，对应请求体和订阅停止、枚举器与 scope 各释放一次。首帧前异常检查 HTTP problem 与 Hub Completion，第一项后失败检查 SSE 中断与 Hub 错误，已交付值不可撤回。验证 stream 的显式游标与 Last-Event-ID 双传时拒绝。把响应写丢于成功提交之后，调用计数保持 1，禁止自动重发。

## M4 发行与迁移

消费独立 nupkg，按 R-Isolation 验证契约、两种单次调用、两种流、同应用双传输和缺包负例。生成器关闭时手写注册仍可用。对托管与发布后 NativeAOT、NetWasm分别记录 DLL 依赖、代码量、增量生成缓存、P95、峰值内存、每次 DTO 编解码分配。与同一手写端点和同协议输入比较，单桥不得带进另一协议。并存 ICatalog 与 ICatalogV2，v1 客户端仍命中旧端点，v2 命中新 target。故意复用旧 major 改必需字段的反例应被公开契约和 schema 差异检查拒绝。归档双向客户端结果、脱敏 wire 语料和实际发布版本，未实测宿主不作兼容声明。

### R-Bytes · 独立核算 JSON 字节与精度

使用 Python 3.11+ 直接核对指定输入。第一组 Change 的规范输出长 59 字节，第二组的 23 字节原始中文输入应生成 26 字节转义输出。这里只用 ASCII 属性名，其他线名的排序以 UTF-16 序数为准。

```python
import json
hex59 = ('7b22416d6f756e74223a22312e3233222c224964223a223930303731393932'
         '3534373430393933222c2254616773223a5b2278222c6e756c6c5d7d')
data = bytes.fromhex(hex59)
value = json.loads(data)
assert len(data) == 59 and value['Tags'] == ['x', None]
assert int(value['Id']) == 9007199254740993
assert int(float(value['Id'])) == 9007199254740992
assert json.dumps(value, separators=(',', ':'), sort_keys=True).encode() == data
raw = '{"Id":"7","Name":"月"}'.encode()
escaped = bytes.fromhex('7b224964223a2237222c224e616d65223a225c7536373038227d')
assert (len(raw), len(escaped)) == (23, 26)
assert json.loads(raw) == json.loads(escaped)
print(len(data), len(raw), len(escaped))
```

分别用无标记 DTO、同次编译 KxJson、已编译引用 KxJson、已打包外部消费程序集执行以下矩阵。第二和第三种记录适配层调用次数，每个顶层 DTO 每次读或写恰好一次。移除单独引用程序集的 JsonCodec 应产生 KXGEN002，同编译缺失所需 Serialization 单元时直接依赖者报 KXGEN002，已登记但声明非法时仅保留源错误。两组均断言依赖接口的 Contract、Codec 和选中两桥的四份输出全停，独立接口仍可编译；恢复登记或修复源错后六份输出齐全（F07）。检验 Rpc 包自身依赖不随消费方选择改变。

| 替换或输入 | 目标判定 |
| --- | --- |
| 对 hex59 将 Id 的字符串换成裸数值、"+7"、"07"、"-0" 或 "9223372036854775808" | 五组分别拒绝，HTTP 400、Hub 同 ID 错误，业务未调用 |
| Amount 写成 "1.2300"、"123e-2"、"0.00000000000000000000000000001" 或数值 1.23 | 非规范文本、指数、超过小数容量和 wire 类型不符分别拒绝。传入内存 decimal 1.2300 时写出 "1.23" |
| `{"Id":"7","\u0049d":"8"}`，或未知对象内同键重复 | 解码后重复即 rpc.payload。单独追加未知的有效对象可以跳过 |
| Watch 的 Cursor 缺失、显式 null、空字符串 | 缺失为 rpc.payload，null 从初始位置读，空串在恢复校验报 streaming.cursor |
| 以 `EF BB BF` 前缀、`C0 AF` 非法 UTF-8 或未配对的 U+D800 转义作为输入 | 全部拒绝，不产生 U+FFFD 后继续调用 |
| HTTP 返回 200 HTML、204 有正文、错误体 16385 字节、错误体 status 与 HTTP 不符 | 前两项 rpc.payload，后两项 rpc.remote，Body 都释放一次 |
| Hub arguments 为包含一段 JSON 字符串的数组，或包含两个对象 | 形状拒绝，禁止二次 JSON 解码和丢弃多余参数 |

### R-Consumer · 使用两个独立应用验证

1. M2 在 ServerEmitterTests 将 Find.Id 线名改成 key，仅配置 ResourceMember="Id" 时 KXRPC006，改 key 后重编。GET key=7 与 Hub [{"key":"7"}] 的选择器均返回 "7"。将重复 key 写成转义同名，授权与 DTO 构造计数均 0。用同 TraceId 交错两次校验异常，HTTP 错误数组独立，Hub 只出现 validation.invalid。
2. M3 在 Clients/Blazor 和 Clients/Browser 两个样例分别接 HTTP 和官方 Hub。Find 输入 9007199254740993 按字符串原样抵达，Submit 返回缺失 result 成功、显式 null 失败，Watch 首项阻塞后端直到 UI 收到再继续。JS 检查发送的首实参是对象，Blazor 检查 JsonElement.GetRawText() 等价。逐一记录浏览器、SDK、裁剪参数及网络轨迹。
3. 流只构造不读取时打开 0 次；取得响应后在读首字节前取消，Body 释放一次；切换页面后观察读循环结束，订阅注销一次。伪造 403/security.unavailable、未知 404 或带前缀的 Hub 错误，均为 rpc.remote。首项后断网归 rpc.interrupted。M4 分别归档已发布客户端结果，未能在某 SDK 保留 null 存在性或流式首项则该组合不通过。

### R-Resource、R-Head、R-Terminal · F13

* R-Resource 在 M2/M3 读取生成及手写清单，改名后的 find 为 key，submit 为 null。资源策略与 key 同时存在时两端提取 "7"。移除绑定保留资源策略、保留绑定改无资源策略各跑一次，装配抛 InvalidOperationException，发布、选择器调用、服务构造均 0。删规则、给同一方法两条规则也在第一步失败，分发表比对次数为 0。恢复唯一规则，两个不同签名的读端共享同一描述符即可发布。仅移除 Hub 读端或换成同值的另一描述符，第一步通过，第二步抛 ArgumentException，候选两端均未发布，旧版仍能读取。
* R-Head（M3）对原版 `/rpc/v1/catalog/find?Id=7` 分别 GET 和 HEAD，资源均为 "7"，各准入一次、200、表示元信息一致。记录实际方法，只有 GET 写体。HEAD 被拒得 403、正文与服务构造均 0；HEAD 到 submit 路径得 405、提交 0。添加显式 HEAD 后 GET handler 不再执行。
* R-Terminal（M3/M4）在 Blazor 与 Browser 使用真实官方 SDK，分别记录实际调用 ID，例用 7。向 Watch 发同一有效首项，再发 `{"type":3,"invocationId":"7"}`、追加 result:null、追加 result:{}、仅追加 error:"streaming.expired" 或直接断线，独立重建五次。依次正常结束、rpc.payload、rpc.payload、streaming.expired、rpc.interrupted。每组首项交付 1、注销 1、重试 0。另将首项与非法完成合在同一次输入，仍保留首项。去掉协议检查使 SDK 吞掉 result 时必须判失败，分别归档线上字段存在位与应用回调。
* R-Terminal 另让 Watch 正常产出一项，枚举器正常关闭，只有 scoped 服务释放抛普通异常。HTTP 端保留首项、无 kx.end、Abort=1、Finish=0，客户端得 rpc.interrupted。Hub 仅在首项后给同 ID 一条 error=signalr.internal，客户端得 rpc.remote。两端分别断言枚举器、scope、调用 lease 按序各释放一次。再令首项写入先失败，scope 仍只关闭一次，保留写错。

### R-Field · F04 的独立双绑定夹具

M1 在组合测试程序集声明下列类型，选择两个 RpcGenerate 绑定，权限与 validate 均在应用中装配。保留 ICatalog、Change、59 字节样本及原 schema。给 Change 添加陌生字段会被跳过，不能覆盖本用例。

```csharp
[ValidateObject]
public sealed record Fields(
    [property: JsonPropertyName("a/b~c"), FieldName("a/b~c"), Each] string?[] Tags);
[RpcService("projection", 1)]
public interface IProjection
{
    [RpcOperation("check", "POST")]
    Task CheckAsync(Fields request, KxContext context);
}
```

M3 以 `{"a/b~c":["x","y",null]}` 请求 POST /rpc/v1/projection/check，Hub projection.v1.check 的 arguments 是只含该对象的数组。validate 转为 Fields 并调用 FieldsValidator.Validate，抛 RpcValidationException 前分别记录唯一 `("/a~1b~0c/2","required")`。HTTP 400 validation.invalid 的 errors 保留该项，Hub 同 ID 仅返回 error=validation.invalid，服务构造和调用均 0。将 null 换成 "z" 后各调一次，HTTP 204、Hub 无 result。再复用 Validation 的 VAL03 整数向量 [0,9,10]，独立 DTO 的同名属性加 Each、IntRange(0,9)，同路径且码为 range。

### R-Orders · 注入代理与既有 REST 消费

1. M1 冻结 Shop.Contracts、Shop.Server 与 Shop.Client 三个消费程序集的声明和预期。唯一接口 IOrderService 用 GET 查 7，POST 提交 [J-Orders](serialization.md) 的订单。服务器两次 RpcGenerate，客户端仅 HTTP。再用单独 ClientOnly 的 IShopApi 直接访问 H-Orders。缺模板字段、整 URL、POST 带占位符、ClientOnly 与对侧混用自定义路径各报 KXRPC007，删除错误后可再次生成。
2. M2 在 ContractReader 先检查选择模式，ClientEmitter 和 SchemaEmitter 消费同一字段位置。固定断言 `/rpc/v1/orders/find?Id=7` 与 `/orders/7?term=%E6%9C%88%2B%20x`。后者在 SDK 11.0.101 隔离运行 `"/orders/7?term=" + Uri.EscapeDataString("月+ x")` 得 31 个 ASCII 字节，此值只证明转义。比较 OpenAPI 和 TS 的 path、query、POST 单对象、204、字符串 Id、所选版本。ClientOnly 无服务代码，修改空白后产物字节不变。
3. M3 在真实桥注入计数 channel，F13 再走 web 切片，经真实 HttpRouter 与 HubSession 直达服务。正常 GET 200 JSON、POST 204，分别开域一次、授权及验证不重复。HTTP 和 Hub 服务器均经 App 工厂传入四参 ValidateRpc，按 operation 取同一链槽，逐次比较收到的 scope.Context、请求门面及服务注入值。同连接用四参 ReceiveAsync 交错两个有不同资源工厂的调用，反序结束，门面串用或回退 root 必须检出。两个 OrderDraft 操作交换源码后空白 Note 各只验一次，HTTP 给 /Note 与 blank，Hub 仅给 validation.invalid，服务未构造。另编译仅依赖时钟的旧三参委托，缺失外部验证器禁止回落到无委托构造。200 空体、null 或错误媒体不得返回默认对象，Body 释放一次。取消前后测 Send=0 或 1，已发送不重试，换租户后无前次凭据。复跑 R-Resource、R-Terminal。故意在两个装饰器各发一次，服务计数必须检出。
4. M4 导出器按版本并排保存并检查语义差异。将 term 从查询移到路径、把 long 改成 number 或将 204 改为 200 均拒绝原版本覆盖。删除新代理配置能切回已验证 channel。仅进程内通过不得替代 F13 真实宿主和客户端结果。

R-Resource 在 Shop.Contracts 单独编译 AccessRules.Export。消费侧注册 http 和 hub，find(7) 各读规范值 "7"，资源引用为同一对象。只给 Hub 改用等值新对象，再换成 lambda 包装的 Reader，AccessManifest.Check 两次均应在业务构造与实际读取前拒绝，旧表仍可用，恢复原引用与静态方法后发布一次。

### R-Product 订单提交失败时精确标记字段

1. M1 以 R-Orders 的 SubmitAsync 冻结接口调用与具体客户端三参调用的预期。把 `{"status":400,"code":"validation.invalid","errors":[{"path":"/Note","code":"blank"}]}` 编为 UTF-8，在每个字节边界分两片，配 400 和 application/problem+json。每轮记录 Send 一次、Body 关闭一次、通知一次、以 validation.invalid 失败。原双参保持相同请求和失败码，通知为零。
2. M2 先以公开 RpcHttpProblem.ReadAsync 桥签名桩编译。单改为 internal，应只报 KXRPC005、撤受影响接口全组，恢复后重发。M3 在 `src/Kx.Rpc.Http/RpcHttpProblem.cs` 做同一遍受限解析，在生成器 Rpc 的 HttpClient 角色发重载与按 DTO 字段生成的路径检查器。在 `tests/Kx.Rpc.Http.Tests/FormErrorsTests.cs` 改成 403、不配对 status、额外错误字段、转义重名、非法转义段、33 项、16385 字节分别报 rpc.remote。errors 缺失和未知合法路径保留 validation.invalid。上述全部不调用表单。保留 R-Field 的转义路径与数字索引正例。传解码后含末尾换行的短码，构造 RpcValidationException 抛 ArgumentException，远端为 rpc.remote 且不通知。两路 Body 的实际释放者均为客户端，计数一次。
3. M3 在同一 channel 上交错提交 A、B，先回 B 的 /Note，再回 A 的根错误。两个表单只见己方问题，切换完成次序结果相同。回调抛异常仍是原码；收到最后一片后本地取消不通知。换 Hub 同一验证失败只见错误码。M4 用发布的 N 客户端复验，F13 另跑独立浏览器客户端，归档顺序与关闭次数，禁止记录实际提交内容。

**编译反例。** 在仅登记本模块生成特性的独立夹具里，给合法记录增加一个类型为 `sealed class FormFailure : Exception` 的成员，再替换为 KxException 的外部派生类。两次分别断言 KXRPC004，定位该成员或其所属参数。还原原合同后诊断消失。测试附加引用不进入主包。

### R-Isolation · 协议选择与订阅分开验收

1. M1 冻结签名及期望，M2 以公开签名桩编译，M3 以真实桥重放。保留混合 ICatalog，另建无特性的同形 DTO 和只含 find、submit 的 ILookup 接口。契约项目只引用 Rpc 和 Core。Hub 只实现 IRpcHubUnaryChannel 的 Clock、InvokeAsync 即可编译。另写隐式和显式两种双形状实现，显式实现把前两项限定在基接口、StreamAsync 限定在派生接口，均能通过同一个普通客户端。加入 WatchAsync 时检查契约项目新增的直接引用仅为 Streaming。用真实元数据及源码分别做两轮。单独设置 ClientOnly=true 验 HTTP 单次客户端，无任何 Server 或 Hub 来源文件。
2. M2 在 `Features/Rpc/ContractReader.cs` 对选中接口计算所需桥并核对精确公开签名。将其中一个桥换成同名空程序集、只留流元素包、只加另一传输扩展，各报一次目标绑定的 KXRPC005。检查混合接口全部输出停发，同一编译的 ILookup 与其他合法接口仍可用。恢复桥复编，合同和编码角色各一份，选中两桥时另有四份消费代码。给纯 ILookup 的项目增删无关桥，快照、schema、生成源码与调用结果均不变。
3. M3 在 `src/Kx.Rpc.Http.Sse/RpcSse.cs` 与 `src/Kx.Rpc.SignalR.Streaming/RpcHubStreams.cs` 按各自 Design 签名独立实现。普通桥先独立完成 find 与 submit，再分别联测流。HTTP 不通过 Hub，Hub 不通过 SSE。对应的 `tests/<包名>.Tests/IsolationTests.cs` 捕获一次订阅和一次释放。未 Move 即取消的发送次数为 0，首项后取消的发送次数为 1，两个协议都复跑 R-Terminal。生成端禁止第二次 Guard 或第二次关闭 scope。
4. M4 在空目录、独立本地源和隔离包缓存运行下表。仅统计 Kx 运行依赖，排除业务程序集和显式安装的私有生成器。逐项核对 nuspec、project.assets.json、实际程序集引用、生成源及发布文件。蓄意注入禁用能力为包依赖或仅在发布阶段复制 DLL 均须失败，不能靠裁剪掩盖还原污染。

| 选择 | Kx 还原闭包 | 消费正反对照 |
| --- | --- | --- |
| Rpc | Rpc、Core | 只编契约，任一传输 channel 类型均不可见 |
| Rpc.Http | Core、Rpc、Http、Rpc.Http | 查 7 后提交 204。不得引用 Streaming、Http.Sse 或 SignalR |
| Rpc.SignalR | Core、Rpc、SignalR、Rpc.SignalR | 查 7 后收到无 result 的 Completion。不得引用 Streaming 或任何 HTTP 包 |
| Rpc.Http.Sse | HTTP 单次闭包加 Streaming、Http.Sse、Rpc.Http.Sse | 混合接口通过，任一 Hub 类型都不可见 |
| Rpc.SignalR.Streaming | Hub 单次闭包加 Streaming、Rpc.SignalR.Streaming | 混合接口通过，任一 HTTP 类型都不可见 |
| 两个流式包 | 上两行并集，共十个 | watch 两端均按 1、2、3 到达。移除一端扩展且保留同接口两个生成请求，必须阻断该接口 |

**依赖传播实验。** SDK 11.0.101、默认 apphost、本地 NuGet 源。按新旧图分两批打 16、2 个仅含独立类型的实验包，分别构建 11、8 组消费者。每组先编译运行，再引用一项未安装类型，19 组均报 CS0246。另逐个直接运行 19 个默认 apphost，退出码均为 0。旧 HTTP 闭包 6 个包，两个新单次闭包各 4 个，HTTP 流 7 个，Hub 流 6 个，双流 10 个。另用同形状接口分别实现隐式和显式成员，两者都能从单次调用端进入 InvokeAsync。把显式实现中的 Clock 和 InvokeAsync 错误限定在派生接口上，编译器分别给出 CS0539。验证范围仅为还原、编译与加载。F13 仍需真实生成、两种客户端和各目标发布验证。

## 上游行为与实施映射

主参照为 Spring Framework 的 HTTP Service Clients，锁定提交 `6774ccd8e29d35898ef2fa47073e86ade0fc0501` 的 [HttpServiceMethod 源码](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/main/java/org/springframework/web/service/invoker/HttpServiceMethod.java) 与 [HttpServiceMethodTests 测试](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/test/java/org/springframework/web/service/invoker/HttpServiceMethodTests.java)。采用声明、参数、请求和响应四个边界。静态生成、跨语言数字精度、Hub 绑定和双主版本并存由 Kx 补齐，Java 侧没有等价断言的部分必须使用本页额外语料验证。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [HttpServiceProxyFactory.createClient](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/main/java/org/springframework/web/service/invoker/HttpServiceProxyFactory.java#L82)、[createHttpServiceMethod](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/main/java/org/springframework/web/service/invoker/HttpServiceProxyFactory.java#L105) | [HttpServiceProxyFactoryTests.proxyFactoryCustomizer](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/test/java/org/springframework/web/service/invoker/HttpServiceProxyFactoryTests.java#L39) | ContractReader.cs 在编译期读取目标接口和绑定，禁运行时代理，按接口生成一个清单 | F07 仅修改空白时输出字节不变，两消费程序集均可编译 |
| 2 | [HttpServiceMethod.HttpRequestValuesInitializer.create](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/main/java/org/springframework/web/service/invoker/HttpServiceMethod.java#L183)、[initUrl](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/main/java/org/springframework/web/service/invoker/HttpServiceMethod.java#L229) | [HttpServiceMethodTests.typeAndMethodAnnotatedService](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/test/java/org/springframework/web/service/invoker/HttpServiceMethodTests.java#L189)、[multipleAnnotationsAtMethodLevel](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/test/java/org/springframework/web/service/invoker/HttpServiceMethodTests.java#L241) | ContractReader.cs 和 SchemaEmitter.cs 固定服务、major、操作名，按同一模型输出 HTTP 路径、Hub target、OpenAPI 与 TS | SnapshotTests.cs 中 find 仅有一个 catalog.v1.find，重复操作报 KXRPC003，旧 major 不得改必需字段 |
| 3 | [HttpServiceMethod.initMethodParameters](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/main/java/org/springframework/web/service/invoker/HttpServiceMethod.java#L99)、[applyArguments](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/main/java/org/springframework/web/service/invoker/HttpServiceMethod.java#L128) | [HttpServiceMethodTests.service](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/test/java/org/springframework/web/service/invoker/HttpServiceMethodTests.java#L71)、[httpRequestValuesProcessor](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/test/java/org/springframework/web/service/invoker/HttpServiceMethodTests.java#L215) | DtoGraph.cs 和 CodecEmitter.cs 生成封闭 DTO 的读取器和写入器，标记类型调用静态 JsonCodec，其他类型用独立 codec，禁止发送 context | R-Bytes 输出依次为 59、23、26 字节，Id=9007199254740993 精确往返，重复键零次服务调用 |
| 4 | [HttpServiceProxyFactory.Builder.exchangeAdapterDecorator](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/main/java/org/springframework/web/service/invoker/HttpServiceProxyFactory.java#L170)、[build](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/main/java/org/springframework/web/service/invoker/HttpServiceProxyFactory.java#L234) | [HttpServiceProxyFactoryTests.httpExchangeAdapterDecorator](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/test/java/org/springframework/web/service/invoker/HttpServiceProxyFactoryTests.java#L28)、[requestValuesProcessorAddedAfterBuildDoesNotAffectFactory](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/test/java/org/springframework/web/service/invoker/HttpServiceProxyFactoryTests.java#L51) | ClientEmitter.cs 固化对 IRpcHttpChannel 与 IRpcHubChannel 的直接调用，绑定后的请求元数据不随外部列表变动 | SnapshotTests.cs 中单桥编译无对侧依赖，F13 未知操作统一 rpc.unknown |
| 5 | [HttpServiceMethod.invoke](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/main/java/org/springframework/web/service/invoker/HttpServiceMethod.java#L121)、[ExchangeResponseFunction.create](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/main/java/org/springframework/web/service/invoker/HttpServiceMethod.java#L397) | [HttpServiceMethodTests.service](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/test/java/org/springframework/web/service/invoker/HttpServiceMethodTests.java#L71) | ServerEmitter.cs 生成 Routes 和 Methods，授权通过再验证并解析服务槽，分别保留 204 和无 result 的 Completion | F04、R-Field 失败路径同为 /a~1b~0c/2 且服务构造 0 次，F13 成功返回相同的 Item(7,"月") |
| 6 | [HttpServiceMethod.ReactorExchangeResponseFunction.create](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/main/java/org/springframework/web/service/invoker/HttpServiceMethod.java#L484)、[initBodyFunction](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/main/java/org/springframework/web/service/invoker/HttpServiceMethod.java#L568) | [HttpServiceMethodTests.reactorService](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/test/java/org/springframework/web/service/invoker/HttpServiceMethodTests.java#L96) | ClientEmitter.cs 的 WatchAsync 和 ServerEmitter.cs 一次只交付一个事件，区分正文流与 Hub StreamItem，释放覆盖整个枚举 | F13、R-Terminal 的 watch 对照中第 2 项阻塞时取消，仅交付第 1 项，枚举器与 scope 各释放 1 次 |
| 7 | [HttpServiceProxyFactory.build](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/main/java/org/springframework/web/service/invoker/HttpServiceProxyFactory.java#L234-L257) | [HttpServiceProxyFactoryTests.httpExchangeAdapterDecorator](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/test/java/org/springframework/web/service/invoker/HttpServiceProxyFactoryTests.java#L28-L36) | ClientEmitter 对 HTTP 单向接口冻结参数位置并借用显式 channel | R-Orders 既有路径只生成客户端，一次调用一次发送 |
| 8 | [DefaultRestClient.requiredBody](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/main/java/org/springframework/web/client/DefaultRestClient.java#L783-L792) | [DefaultRestClientTests.requiredBodyWithClassAndNullBody](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/test/java/org/springframework/web/client/DefaultRestClientTests.java#L79-L87) | Unary 读取器独立检查状态、媒体与值存在性 | R-Orders 空正文不能伪装为默认结果，释放一次 |
| 9 | [StatusHandler 的 createException](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/main/java/org/springframework/web/client/StatusHandler.java#L96-L118) | [RestClientIntegrationTests 的 retrieve404](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/test/java/org/springframework/web/client/RestClientIntegrationTests.java#L382-L394) | `RpcHttpProblem` 在状态白名单后解出可展示的字段错误，不公开响应正文。 | R-Product 已知字段的路径和规则可见，未知 404 仍归 rpc.remote。 |
| 10 | [HttpServiceMethod 的两种响应适配](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/main/java/org/springframework/web/service/invoker/HttpServiceMethod.java#L79-L97) | [service 与 reactorService](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/test/java/org/springframework/web/service/invoker/HttpServiceMethodTests.java#L70-L113) | 普通与流式客户端按能力选择，Kx 在生成期核验桥并在打包时隔离依赖。 | R-Isolation 单次两端不还原 Streaming，混合接口缺扩展则停发。 |

先做第 1 步，第 2、3 步并行产生操作表与 DTO 图。第 4、5 步可由不同执行者用同一份快照并行完成，两者合入后做第 6 步并复跑 E03、E07。编码、声明或 wire 变动破坏旧客户端时，将客户端、服务器及对应 schema 一并回退到最后通过的同一 major 产物。保留旧 target 和路径，未确认结果的写请求不重发。

第 7 至 8 步在基础合同冻结后并行准备夹具，集成后复跑本页业务切片，任何权限、兼容或释放断言失败均阻止该入口发布。

第 9 步在 HTTP 客户端可运行后接入，拒绝把字段错误传播到非目标请求。
