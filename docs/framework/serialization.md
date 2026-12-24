# Serialization · 独立 DTO 线格式与验收

在 Plan 执行 `python3 eng/ci/schedule.py --module serialization` 查看冻结版本和依赖。`src/Kx.Serialization/`、`tests/Kx.Serialization.Tests/`、`tests/consumers/Kx.Serialization.cs` 由本模块独占。生成部分限定在 `src/Kx.Generators/Features/Serialization/` 和 `tests/Kx.Generators.Tests/Features/Serialization/`。以下以命名空间 Fixtures.V1 的 Change 为共用样例，与生成器独立示例的 catalog.change 分开。

## M1 固定契约、基准字节与负例

1. J01 在 Contracts.cs 和 CodecException.cs 锁定公共面。消费者手写 IJsonCodec，编译时只引用主包。另一份消费者标记 `[KxJson("change", 1)] public sealed partial record class Change(decimal Amount, long Id, string?[] Tags)`，只通过 Change.JsonCodec 调用。M1 只冻结签名、手写样本和预期，不需要生成器。空包缓存下只编译主包与手写用例，标记例缺生成器时对静态属性的访问应编译失败。以下运行断言、生成正例与诊断验收到 M2 执行。检查公开元数据和空依赖集合。
2. 在 ContractTests.cs 冻结输入 Change(1.2300m,9007199254740993L,["x",null])，输出必须严格为以下 59 字节，无末尾换行。将字段顺序反转并加未知对象后应读回相同值，重写后只含三个声明字段。把 Id 改为裸 JSON 数字报 serialization.type，不能先读为 double。

```json
{"Amount":"1.23","Id":"9007199254740993","Tags":["x",null]}
```

3. J02 在 PresenceTests.cs 删除 Tags 报 missing，路径 /Tags。用 null 代替 Tags 报 type，数组元素 null 合法。名字重复包含 `"Id"` 与 `"I\u0064"`，必须在第二个键报 duplicate，路径 /Id。未知的 `"extra":{"a":1,"a":2}` 也拒绝，Path 为空。把线名改成 `a/b~c`，令第 2 个元素类型错误，路径须为 `/a~1b~0c/1`。多根、BOM、尾逗号、无效转义和空输入报 syntax。枚举所有样本，不能记录用户值。
4. 先冻结编译反例和预期位置，用同一输入库每次只改一个因素。非法 TypeId、缺 partial、线名重复、递归、手写占用 JsonCodec 依次要求 KXSERIALIZATION001 到 005，检查位置、稳定排序以及合法的第二个 DTO 仍生成。引用库版本为 2 与缺必需方法分别要求 KXGEN001 和 KXGEN002。

## M2 并行编解码与生成

先安装私有 Generators，真实编译 J01 两路，逐一执行 M1 全部正反例，缺 Change.JsonCodec 或波及合法邻根即失败。生成特性的前置输入是 [Generators](generators.md) 的 G09、领域注册接口与 Change 示例。按驱动提供的同一份内部签名夹具直接编译 JsonModel、Register 和 OutputClaim，禁止在 Features/Serialization 自建同名桩。JsonModel 在语义回调内调用 `DtoShapeReader.Read(type, cancellation)`，注册使用 `OutputClaim(UnitKey Key,string Role,string Hint,ImmutableArray<OutputName> Names)`。负控只改变共享读取器的一个参数类型，须在真实调用处编译失败，恢复后用两个不同命名空间的 Change 核对标识和字段，不能用 catalog.change 代替 change。

* A 组拥有 JsonModel.cs、JsonDiagnostics.cs、JsonEmitter.cs，按 Generators 的 Read、Bind、Emit 追踪字段图，手写和生成共用格式约定。增加 J03 LimitsTests.cs，以未知字段承载多层容器，根计为 1；16/17 层、256/257 键、1024/1025 项、65536/65537 个 UTF-16 单元分别通过/limit。用合法尾空白填满 1048576 字节，额外 1 字节失败。逐个字段注入错误并校验 Pointer，过长未知键也生效。
* B 组拥有 ReaderTests.cs、WriterTests.cs 和手写对照。J04 `你🙂` 的原始字节为 `e4bda0f09f9982`，转义为 `\u4F60\uD83D\uDE42`。逐字节切开再由帧层合并，所有切分与连续输入等价。去掉最后一字节、加入孤立高低代理项、用非法字节 0xff 替代中文、在字符串内插入裸 LF，均为 syntax。只能在完整输入后交付 DTO。检查与未转义字段重复的错误位置。
* J05 NumericTests 依次送 Int32 两端、±1 越界、Int64 两端、±(2^53±1)、decimal 最大系数和 1e−28 的完整小数文本。文本 "00"、"+7"、"-0"、"1.2300"、"1e3"、29 位有效小数、超最大系数和超 Int64 各失败 number。double 的正负零同输出，1e400、1e-400、内存 NaN/Infinity 拒绝。多区域重复。写入缓冲最后一段 Advance 溢出必须返回零可见字节。两组共用生产者独立编写的固定预期，禁止用待测输出刷新期望。
* J06 编译两组文件，先重排，再改无关空白，最后只改被一个根引用的子类型。检查前两次发射结果字节完全相同，第三次只重发受影响根。跨程序集访问公开 JsonCodec。移除生成器却继续调用静态 JsonCodec、混入反射式自定义转换器、丢弃被要求的元数据均须失败，不能悄悄采用其他序列化方案。

J11 `RequiredMemberTests.cs` 与合法邻根 Change 一同编译以下记录。即使构造体已赋值，也只报一次 KXSERIALIZATION003 于属性 Id，Item 不发射，Change 不变，最终编译无 CS9035。另去掉 Item 上的标记，改为从标记根 Box 的 Value 属性引用该子记录，得到 004，路径 Value.Id。给 Item 构造器加 `[System.Diagnostics.CodeAnalysis.SetsRequiredMembers]` 后恢复。直接读 `{"Id":7}` 只构造一次且回写原字节，`{}` 仍报 serialization.missing、/Id、偏移 1，零构造。F07 复跑同编译的依赖抑制与恢复。

```csharp
[KxJson("item", 1)]
public sealed partial record class Item {
    public required int Id { get; init; }
    public Item(int Id) => this.Id = Id;
}
```

J12 `WriterBudgetTests.cs` 以 `Payload(string[] A, string B, string C)` 为线形状，A 含 15 个各 65536 个 ASCII 字母 a 的串，B 为重复 b，C 为空串。使用两种遵守 sizeHint 的私有缓冲，一种每次按最小请求给段，一种预留足够空间容纳整次输出。写完 B 的属性名应有 983096 字节。对两组缓冲及手写、生成路径逐一运行下表。失败均为 serialization.limit、ByteOffset=null、零可见前缀，先前成功返回的数组不变。F28 在桥接前单独重跑，不将大正文交给传输层。

| B 长度 | 首个边界与期望 |
| --- | --- |
| 65470 | 最终 1048576 字节，成功 |
| 65471 | C 值结束恰为 1048576，根结束符超限，Path 为空 |
| 65480 | 写完 B 值为 1048578，Path 为 /B。换成会抛错的 C getter，其调用次数仍为 0 |

### J08 错误定位与构造时机

`OffsetTests.cs` 将每行第 4 列按字面 UTF-8 入栈，无末尾换行，不先交给另一个解析器重写。期望 Error 为 serialization. 加首列，第二列的 `-` 表示空路径，第三列为 ByteOffset。对第二行的中文分别用原文和 `\u4F60` 输入，偏移由 37 变为 40。每个失败输入都使根构造计数为零。

```tsv
code	path	offset	input
duplicate	/Id	26	{"Amount":"1.23","Id":"1","I\u0064":"2","Tags":[]}
type	/Tags/1	37	{"Amount":"1","Id":"2","Tags":["你",false]}
missing	/Tags	22	{"Amount":"1","Id":"2"}
duplicate	-	47	{"Amount":"1","Id":"2","Tags":[],"more":{"a":1,"a":2}}
syntax	-	40	{"Amount":"1","Id":"2","Tags":[],"more":"\uD800"}
```

把第三行开头加 CRLF、两空格，缺失偏移 26。另以 `{"Amount":"1","Id":"2","Tags":[],"more":1e400}` 验证未知数值不投影，声明同字段 double 时改为 number。替换为 `0e-400` 合法且回写 0。再用末尾附加第二根、未知子树内非法 UTF-8 和缺失前置字段对照，检查第一个错误和禁止构造。手写带计数 getter 与抛敏感文本异常的 getter、构造器各一次，检查调用一次、construction、ByteOffset=null、无嵌套异常且旧结果不变。

### J09 类型图、所有权和并发

`ShapeTests.cs` 的根从两个属性同时引用同一子记录，另一个用例在子记录下加可空回边。第一种生成一个子类型读写方法对，反序列化两处数组互不别名，第二种报 004。根至叶分别含 16 和 17 层容器，结果为成功和 004。只在根标记 partial，未标记子类型无需 partial。分别引入 public 字段、索引器、属性私有 init、参数可空性相反、JsonIgnore，逐个得到 003。未开启可空注解的外部字符串属性报 004。跨两程序集同一二元组绑定两个 DTO，拒绝装配；重复传同一实例只注册一次。旧 Reader 与新 Writer 错配不得在接收后才发现映射缺失。

`OwnershipTests.cs` 从两侧带哨兵的 ReadOnlyMemory 切片读取，返回后覆写全部原始字节，已解码结果不变。32 个并发托管调用交错编解码不同 Id，各 1000 次；单线程 WASM 对同一实例交错调用，在外层 getter 内再对另一个实例值重入一次，内外输出不能混淆。让第二次写入失败，第一次返回的数组保持原值。

## M3 F28 · 同一 DTO 的三个消费者

M3 用本模块拥有的签名与固定样本重放，真实跨包调用在 F28。由 `tests/framework/F28/SharedBytesTests.cs` 驱动 CA08 的 `tests/Kx.Cache.JsonConsumer/`，另用 BT08 与 T10 对照原样和替换后的 web 切片。H17、S-Orders 也在这一独立消费者收取相同业务字节。在独立组合消费者把 J01 的 codec 传给 RPC、缓存、消息。按 [RPC 已核验十六进制](rpc.md) 校对正文。RPC 只使用 59 字节。消息 Id=A、Kind=change、v1、无关联和因果、时间 0，帧头是 `4b584d010141066368616e67650001000000000000000000000000003b`，总长 88。缓存 Schema=1、TypeId=change，写入 1000、TTL 60，帧头是 `4b58433100000000000003e8000000000000ee48`，总长 79。剥去各自外层后逐字节比较。三个消费者共用原始重复字段负例，分别为 rpc.payload、隔离且零 handler 调用、cache.corrupt。不得把任何协议外层塞进 codec。M3 以实际 codec 与受控协议替身跑字节和恢复状态。F28 单独编译 Design 的 Consumer，接真实双桥、MessageBus、MessageDispatch 与 CacheWire。删 b.Input 但保持正确的 88 字节发送向量，必须在输入表及处理计数断言失败。M3 的手拼向量不能代替联合证据。

2026-12-24 使用 SDK 11.0.101 的 csc，以公开签名桩编译 Design 的 Consumer 通过，移除 IMessageBindings.Input 后得 CS1061。另用大端整数独立拼出两份帧头，正文 59 字节，消息 88 字节，缓存 79 字节。此对照只验证签名与字节，不替代生成器、真实消息或缓存执行。

J07 `VersionRecoveryTests.cs` 在 F28 复跑。v2 为同 TypeId 且新增必填 string Region。先部署 v1/v2 双读，对 J01 原正文按 v1 读取并纯转换为 Region="global" 的 v2 对象，再读新写。直接用 v2 读 J01 则报 serialization.missing、/Region、偏移 58。分别运行两个故障向量。

1. 保留 v1 绑定只撤下 v1 codec，或以 v2 实例替换。启动被拒绝，接收与 handler 均为 0。
2. 测试中同时撤下 v1 绑定和读者，只声明 v2，保留帧接收和隔离端口。两次投递同来源同 receiptId 的 J01 历史帧，得到 messaging.unsupported_version，仅一条隔离记录，原键及 88 字节完整保留，v2 解码和 handler 各 0 次。旧缓存键不能命中 Schema=2。恢复双绑定且重新授权后，显式重放同一隔离条目两次。首次经 v1 解码、纯转换、成功处理并登记完成，第二次无新增交付。总计 v1 解码和成功处理各一次，幂等比较仍使用原帧。保留显式迁移和版本冲突审计。

### J10 字节临界点和桥的错误归属

在 `tests/framework/F28/FrameBudgetTests.cs` 创建 Change(1m,1L,[一段 ASCII])，固定 Kind、Schema、Id 和时间与 J01 一致。空串基准为 `{"Amount":"1","Id":"1","Tags":[""]}`，先断言 35 字节。字符串长度 65481 和 65482 时正文分别 65516 和 65517 字节。缓存加 20 字节后恰好通过与 cache.limit；两份正文的消息帧均可通过 120000 字节限制。以两段 ASCII（第一段 60000、第二段 59933）和同一消息头得到 119971 字节正文、120000 字节整帧，再加一字节应 messaging.limit，供应商派发 0 次。无宿主更小限制时做上述对照；真实绑定上限更低则另按绑定阈值做上下界。HTTP 正文仍可用，Hub 按完整记录上限拒绝，同一 codec 不会把值拆成两个调用。

## M4 独立发布与成本

同一数据分别走手写直接读写、显式生成 codec、显式官方元数据对照。官方对照遇类型表示或重名规则差异时按预先记录的语义差异归类，不把宽松输出当通过。独立 NuGet 消费者在托管、NativeAOT、NetWasm分别跑 J01–J12、J-Orders、J-Product 适用向量，拒绝回退反射、保留旧程序集或夹带编译器依赖。`tests/consumers/Kx.Serialization.cs` 不引用 RPC、缓存或消息包。仅在组合消费者启用 F28。

收集 59 B、4 KiB、64 KiB、上限附近的分配、峰值、吞吐、p95、压缩增量及 1/32/128 个 DTO 的编译增量。比较同目标手写参考，按 [Testing](testing.md) 的固定判据决定回归。结果随锁、目标、签名、诊断、实际读取字节、最小失败输入存入 `artifacts/framework/<sha>/serialization/M4/`。不支持的目标记阻塞，禁止降级为通用反射。

### J-Orders · 订单同值跨入口

M1 建立无标记、同编译 KxJson、引用已编译 DTO 三个消费项目。M2 在 JsonModel 和领域发射器逐一核对字段顺序、可空性、强类型调用和 schema。标记时只允许一份 OrderDraft.JsonCodec，引用预编译 DTO 时去掉公开属性报 KXGEN002，不能退回另一套编码。未标记项目无 Serialization 包仍需同字节。把 `"Note":" "` 交给解码器成功，后续验证才报 blank。把 Id 写为数值、Note 缺失或插入转义重名键，均零业务调用。

**已做的 BCL 对照。** 隔离 net11.0 控制台，SDK 11.0.101，无外部包。用以下顶层语句复现。输出 63 字节，第二个键偏移 10。此处只运行 UTF-8 原语，未运行 Kx 生成代码或 WASM。

```csharp
using System.Buffers;
using System.Globalization;
using System.Text;
using System.Text.Json;
var b = new ArrayBufferWriter<byte>();
using (var w = new Utf8JsonWriter(b)) {
    w.WriteStartObject();
    w.WriteString("Amount", 1.2300m.ToString("0.############################", CultureInfo.InvariantCulture));
    w.WriteString("Id", 9007199254740993L.ToString(CultureInfo.InvariantCulture));
    w.WriteString("Note", "月+");
    w.WriteEndObject();
}
Console.WriteLine(Encoding.UTF8.GetString(b.WrittenSpan));
Console.WriteLine(b.WrittenCount);
var r = new Utf8JsonReader("""{"Id":"7","\u0049d":"8"}"""u8);
var seen = new HashSet<string>(StringComparer.Ordinal);
while (r.Read())
    if (r.TokenType == JsonTokenType.PropertyName && !seen.Add(r.GetString()!))
        Console.WriteLine(r.TokenStartIndex);
```

M3 用独立 codec 确认字节。F28 在 web 切片把 `{"Amount":"1.23","Id":"9007199254740993","Note":"\u6708\u002B"}` 原样交给 H-Orders、H17、S-Orders、R-Orders。分别比较外壳剥离前后的字节，若再次作为字符串编码必须失败。M4 独立复跑 J01 的 59 字节夹具，新订单样本独立。为 v2 新增必填字段，F28 先演练双读和旧帧重放，旧 major 原地加入 Region 必须在兼容检查失败。缺少 v1 读者阻止切换，先停新写，再回退到同时保留 v1 和已写 v2 读者的合格资产。

### J-Product 以两个消费者核对输出视图

1. M1 在 `tests/Kx.Serialization.Tests/ReceiptProjectionTests.cs` 写死客户允许字段 Amount、Id 和 J-Product 期望字节。输入 Id=9007199254740993、Amount=1.2300m，内部 Note 使用可计数 getter，第一次配置为读取即抛。投影 Receipt 后应能编码、解码且 Note 读取 0 次。内部请求独立授权并使用正常 getter，读取一次，AuditReceipt 的字节与 J-Orders 相同，线身份不同。
2. M2 用显式和生成 codec 各完成 100 轮客户、内部、客户序列，再做两次交错调用，输出严格稳定。新增 Note 到公开 DTO 并重新生成全部 codec，独立字段与字节断言必须失败。移除字段后重建，改动内部 Note 不得影响客户。把 AuditReceipt codec 接入 Receipt 键，启动前拒绝且请求读取 0 次。
3. M3 以受控消费边界检验回执字节，F28 在 web 切片声明独立回执端点。对照 HTTP 的成功字节与导出 schema 的 properties、required 集合，二者均恰为 Amount、Id。以 Hub 返回同一对象，剥除协议后核对客户字段。显式复用内部缓存键的负例必须能在同租户同订单下检出错误，加入用途后复跑。领域实现未就绪则仅记录独立 codec 结果。M4 全量清洁重建与增量重建比对，保留两套用途的版本与消费契约。

**编译反例。** 在仅登记本模块生成特性的独立夹具里，给合法记录增加一个类型为 `sealed class FormFailure : Exception` 的成员，再替换为 KxException 的外部派生类。两次分别断言 KXSERIALIZATION004，定位该成员或其所属参数。还原原合同后诊断消失。测试附加引用不进入主包。

### J-Isolation · 核对编译和运行两张依赖表

1. M1 对 `tests/consumers/Kx.Serialization.cs` 保留手写分支，独立输入 Change 契约和 59 字节向量。标记分支分别用源 DTO、预编译 DTO 包消费。缺编译器时访问未生成成员应失败，预编译 DTO 在 M2 才生成，移除下游生成器后对其访问仍须通过。
2. M2 只让 Serialization 的 JsonModel 和 JsonEmitter 使用 G09 提供的 DtoShape。移除 Rpc、Http 和 SignalR 的注册仍能生成直接标记根，继续跑 J08、J09 和 J12。反向关闭 Serialization 生成特性后，不带 KxJson 的普通控制器和 RPC 项目照常编译，标记根的直接依赖者因 Requires 找不到已登记单元各报一次 KXGEN002，独立根仍通过。重新启用后用 J11 的 Item 去掉构造承诺，仅见 KXSERIALIZATION003，已登记的无效单元及所有依赖输出一起撤销，无级联 002。修复后原输出恢复。M2 采用驱动的请求者夹具，F28 用真实领域注册复测。不得通过引用其他领域的 Features 文件消除错误。
3. M3 使用受控替身，F28 使用真实桥，分别观察手写 codec、生成后跨程序集消费、无标记的私有读写、显式标记的多协议适配。逐字节比较 Change，验证无未知字段透传和无隐式信封。插入 name 与转义等值键，未知对象同样必须拒绝。SDK 11.0.101 对照 JsonDocument 直接取属性返回最后一项，Utf8JsonReader 逐对象登记解码键能在构造前检出，故禁止字典覆盖后再检查。组合时只统计该协议的映射错误。
4. M4 比较编译分析器列表、nuspec、还原闭包和运行 DLL。纯手写仅有 Serialization，预编译 DTO 的运行引用增加 DTO 自身，未标记私有分支没有 Serialization。显式生成器只允许在对应编译项目出现。用本地同图空壳包检查单包还原，强引 Core 类型报 CS0246。向 DTO 包泄露 Roslyn、向领域运行包增加 Serialization 硬引用各作一次发布负控。

## 上游行为与实施映射

主参照为 dotnet/runtime v11.0.1 的 System.Text.Json，按固定提交核对 [Utf8JsonReader.cs](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/src/System/Text/Json/Reader/Utf8JsonReader.cs)、[读取器测试](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/tests/System.Text.Json.Tests/Utf8JsonReaderTests.cs)和[生成测试](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/tests/System.Text.Json.SourceGeneration.Tests/JsonSerializerContextTests.cs)。主线改动按 Design 的 Reader/Writer 对照复验。只采用 UTF-8 原语与显式元数据模式，Kx 独自定义重复键、数值和历史版本行为。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [`JsonSerializerContext.GetTypeInfo`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/src/System/Text/Json/Serialization/JsonSerializerContext.cs#L108) | [`JsonSerializerContextTests.VariousNestingAndVisibilityLevelsAreSupported`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/tests/System.Text.Json.SourceGeneration.Tests/JsonSerializerContextTests.cs#L20) | JsonModel.cs 从声明构造可见类型图，拒绝超出指定 DTO 子集的嵌套或不可见声明 | J01、J06、J11，拒绝无法直接构造的 required 成员，生成静态属性可跨程序集调用，合法邻根仍有输出 |
| 2 | [`Utf8JsonReader.Read`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/src/System/Text/Json/Reader/Utf8JsonReader.cs#L278)、[`Utf8JsonReader.GetString`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/src/System/Text/Json/Reader/Utf8JsonReader.TryGet.cs#L27) | [`RequiredKeywordTests.RequiredPropertyOccuringTwiceInThePayloadWorksAsExpected`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/tests/Common/RequiredKeywordTests.cs#L65) | JsonEmitter.cs 按解码后名字记录 seen，已知和未知对象都检查。上游允许的重复在此拒绝 | J02，转义别名重复定位第二键，缺字段独立报错 |
| 3 | [`Utf8JsonReader.Read`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/src/System/Text/Json/Reader/Utf8JsonReader.cs#L278)、[`Utf8JsonReader.CurrentDepth`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/src/System/Text/Json/Reader/Utf8JsonReader.cs#L105) | [`Utf8JsonReaderTests.TestDepthBeyondLimit`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/tests/System.Text.Json.Tests/Utf8JsonReaderTests.cs#L1856)、[`Utf8JsonReaderTests.CommentsAreInvalidByDefault`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/tests/System.Text.Json.Tests/Utf8JsonReaderTests.cs#L2696) | ReaderTests.cs 从根深度 1 验证生成读取逻辑，跳过字段也计入共享上限 | J03，16 层通过、17 层失败，注释不得被当成空白 |
| 4 | [`Utf8JsonReader.BytesConsumed`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/src/System/Text/Json/Reader/Utf8JsonReader.cs#L77)、[`Utf8JsonWriter.WriteStringValue`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/src/System/Text/Json/Writer/Utf8JsonWriter.WriteValues.String.cs#L47) | [`Utf8JsonReaderTests.InvalidJsonSplitRemainsInvalid`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/tests/System.Text.Json.Tests/Utf8JsonReaderTests.cs#L2034)、[`Utf8JsonWriterTests.EscapingTestWhileWritingSurrogate`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/tests/System.Text.Json.Tests/Utf8JsonWriterTests.cs#L517) | ReaderTests.cs 与 WriterTests.cs 比较全部切分点，先拒绝孤立代理项，完整帧才创建对象 | J04，七字节样本逐点复原，截断不产生 DTO |
| 5 | [`Utf8JsonWriter.Grow`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/src/System/Text/Json/Writer/Utf8JsonWriter.cs#L1206)、[`Utf8JsonWriter.Flush`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/src/System/Text/Json/Writer/Utf8JsonWriter.cs#L448) | [`Utf8JsonWriterTests.InvalidBufferWriter`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/tests/System.Text.Json.Tests/Utf8JsonWriterTests.cs#L1680)、[`Utf8JsonWriterTests.GrowBeyondBufferSize`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/tests/System.Text.Json.Tests/Utf8JsonWriterTests.cs#L1705) | JsonEmitter.cs 先在有界私有缓冲写规范数值文本，失败丢弃整个缓冲 | J05、J12，跨分段首错路径一致，溢出无可见前缀，2^53+1 原样往返 |
| 6 | [`JsonSerializerContext.GetTypeInfo`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/src/System/Text/Json/Serialization/JsonSerializerContext.cs#L108) | [`JsonSerializerContextTests.Converters_AndTypeInfoCreator_NotRooted_WhenMetadataNotPresent`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/tests/System.Text.Json.SourceGeneration.Tests/JsonSerializerContextTests.cs#L150) | JsonDiagnostics.cs 对未登记的类型关闭隐式回退，组合消费者按版本绑定读者 | J06、J07、F28，主包无反射补救，三处正文均为 59 字节，旧消息只由 v1 读者复原 |
| 7 | [GetString](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/src/System/Text/Json/Reader/Utf8JsonReader.TryGet.cs#L27) | [TestingGetStringInvalidUTF16](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/tests/System.Text.Json.Tests/Utf8JsonReaderTests.TryGet.cs#L1085) 与 [TestingGetStringInvalidUTF8](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/tests/System.Text.Json.Tests/Utf8JsonReaderTests.TryGet.cs#L1105) | JsonEmitter.cs 在已确定字符串类型之后隔离解码错误，未知字段同样校验 | J08，未知孤立高代理项偏移 40，路径为空，构造 0 次 |
| 8 | [TryGetDouble](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/src/System/Text/Json/Reader/Utf8JsonReader.TryGet.cs#L1169) | [TestingTooLargeDoubleConversionToInfinity](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/tests/System.Text.Json.Tests/Utf8JsonReaderTests.TryGet.cs#L649) | NumericTests.cs 将上游可表示的非有限结果拒绝在 DTO 外 | J08，已声明 double 的 1e400 失败，零系数下溢保留零 |
| 9 | [AbstractJacksonHttpMessageConverter.readJavaType](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/main/java/org/springframework/http/converter/AbstractJacksonHttpMessageConverter.java#L325-L359) | [JacksonJsonHttpMessageConverterTests.readValidJsonWithUnknownProperty](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/test/java/org/springframework/http/converter/json/JacksonJsonHttpMessageConverterTests.java#L251-L266) | JsonModel 在编译期选闭合 DTO，未知子树检查后跳过，语法失败不泄露原文 | J-Orders 三种注册路径同一正文，数字 Id 零业务调用 |
| 10 | [AbstractJacksonHttpMessageConverter 的 writerWithView](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/main/java/org/springframework/http/converter/AbstractJacksonHttpMessageConverter.java#L395-L412) | [JacksonJsonHttpMessageConverterTests 的 fieldLevelJsonView](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/test/java/org/springframework/http/converter/json/JacksonJsonHttpMessageConverterTests.java#L434-L451) | 用声明的闭合输出记录选择对外字段。每个用途有明确的线身份，不更改原有订单 codec。 | J-Product 两个视图隔离，私有字段 getter 读取次数为零。 |

1 先冻结声明，2–3 与 4–5 各由读写测试方独立造样，6 在两路通过后接入领域。升级失败先停 v2 写入，恢复双读者与原字节，排查首个差异位置。已写 v2 的分区不能直接切为只读 v1。

第 9 步在基础合同冻结后并行准备夹具，集成后复跑本页业务切片，任何权限、兼容或释放断言失败均阻止该入口发布。

第 10 步从值模型稳定时准备，手工对照先独立通过，再接生成器、HTTP 和 Hub。
