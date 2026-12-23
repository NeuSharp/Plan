# Serialization · 独立 DTO 线格式与验收

在 Plan 执行 `python3 eng/ci/schedule.py --module serialization` 查看冻结版本和依赖。`src/Kx.Serialization/`、`tests/Kx.Serialization.Tests/`、`tests/consumers/Kx.Serialization.cs` 由本模块独占。生成部分限定在 `src/Kx.Generators/Features/Serialization/` 和 `tests/Kx.Generators.Tests/Features/Serialization/`。以下以命名空间 Fixtures.V1 的 Change 为共用样例，与生成器独立示例的 catalog.change 分开。

## M1 固定契约、基准字节与负例

1. J01 在 Contracts.cs 和 CodecException.cs 锁定公共面。消费者手写 IJsonCodec，编译时只引用主包。另一份消费者标记 `[KxJson("change", 1)] public sealed partial record class Change(decimal Amount, long Id, string?[] Tags)`，只通过 Change.JsonCodec 调用。断言无生成器的手写例通过，标记例缺生成器时对静态属性的访问编译失败，安装生成器后通过。检查公开元数据和空依赖集合。
2. 在 ContractTests.cs 冻结输入 Change(1.2300m,9007199254740993L,["x",null])，输出必须严格为以下 59 字节，无末尾换行。将字段顺序反转并加未知对象后应读回相同值，重写后只含三个声明字段。把 Id 改为裸 JSON 数字报 serialization.type，不能先读为 double。

```json
{"Amount":"1.23","Id":"9007199254740993","Tags":["x",null]}
```

3. J02 在 PresenceTests.cs 删除 Tags 报 missing，路径 /Tags。用 null 代替 Tags 报 type，数组元素 null 合法。名字重复包含 `"Id"` 与 `"I\u0064"`，必须在第二个键报 duplicate，路径 /Id。未知的 `"extra":{"a":1,"a":2}` 也拒绝，Path 为空。把线名改成 `a/b~c`，令第 2 个元素类型错误，路径须为 `/a~1b~0c/1`。多根、BOM、尾逗号、无效转义和空输入报 syntax。枚举所有样本，不能记录用户值。
4. 编译反例用同一输入库每次只改一个因素。非法 TypeId、缺 partial、线名重复、递归、手写占用 JsonCodec 依次要求 KXSERIALIZATION001 到 005，检查位置、稳定排序以及合法的第二个 DTO 仍生成。引用库版本为 2 与缺必需方法分别要求 KXGEN001 和 KXGEN002。

## M2 并行编解码与生成

* A 组拥有 JsonModel.cs、JsonDiagnostics.cs、JsonEmitter.cs，按 Generators 的 Read、Bind、Emit 追踪字段图，手写和生成共用格式约定。增加 J03 LimitsTests.cs，以未知字段承载多层容器，根计为 1；16/17 层、256/257 键、1024/1025 项、65536/65537 个 UTF-16 单元分别通过/limit。用合法尾空白填满 1048576 字节，额外 1 字节失败。逐个字段注入错误并校验 Pointer，过长未知键也生效。
* B 组拥有 ReaderTests.cs、WriterTests.cs 和手写对照。J04 `你🙂` 的原始字节为 `e4bda0f09f9982`，转义为 `\u4F60\uD83D\uDE42`。逐字节切开再由帧层合并，所有切分与连续输入等价。去掉最后一字节、加入孤立高低代理项、用非法字节 0xff 替代中文、在字符串内插入裸 LF，均为 syntax。只能在完整输入后交付 DTO。检查与未转义字段重复的错误位置。
* J05 NumericTests 依次送 Int32 两端、±1 越界、Int64 两端、±(2^53±1)、decimal 最大系数和 1e−28 的完整小数文本。文本 "00"、"+7"、"-0"、"1.2300"、"1e3"、29 位有效小数、超最大系数和超 Int64 各失败 number。double 的正负零同输出，1e400、1e-400、内存 NaN/Infinity 拒绝。多区域重复。写入缓冲最后一段 Advance 溢出必须返回零可见字节。两组共用生产者独立编写的固定预期，禁止用待测输出刷新期望。
* J06 编译两组文件，先重排，再改无关空白，最后只改被一个根引用的子类型。检查前两次发射结果字节完全相同，第三次只重发受影响根。跨程序集访问公开 JsonCodec。移除分析器、混入反射式自定义转换器、丢弃被要求的元数据均须失败，不能悄悄采用其他序列化方案。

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

在独立组合消费者把 J01 的 codec 传给 RPC、缓存、消息。按 [RPC 已核验十六进制](rpc.md) 校对正文。RPC 只使用 59 字节。消息 Id=A、Kind=change、v1、无关联和因果、时间 0，帧头是 `4b584d010141066368616e67650001000000000000000000000000003b`，总长 88。缓存 Schema=1、TypeId=change，写入 1000、TTL 60，帧头是 `4b58433100000000000003e8000000000000ee48`，总长 79。剥去各自外层后逐字节比较。三个消费者共用原始重复字段负例，分别为 rpc.payload、隔离且零 handler 调用、cache.corrupt。不得把任何协议外层塞进 codec。域模块尚未就绪时先以各自接口替身完成本模块 M3，真实组合归 F28。

J07 先部署 v1/v2 两个 codec，v2 增加必填 Region。先按旧版本读 v1 记录，通过固定纯转换为 Region="global" 的 v2 对象，再读新写。v2 codec 直接读旧字节必须 missing。删 v1 读者时旧消息进入隔离、旧缓存键不跨 schema 命中。恢复旧读者后原消息按同键恢复一次；原始请求不重写。显式迁移与版本冲突须保留审计结果。

### J10 字节临界点和桥的错误归属

在 `tests/framework/F28/FrameBudgetTests.cs` 创建 Change(1m,1L,[一段 ASCII])，固定 Kind、Schema、Id 和时间与 J01 一致。空串基准为 `{"Amount":"1","Id":"1","Tags":[""]}`，先断言 35 字节。字符串长度 65481 和 65482 时正文分别 65516 和 65517 字节。缓存加 20 字节后恰好通过与 cache.limit；两份正文的消息帧均可通过 120000 字节限制。以两段 ASCII（第一段 60000、第二段 59933）和同一消息头得到 119971 字节正文、120000 字节整帧，再加一字节应 messaging.limit，供应商派发 0 次。无宿主更小限制时做上述对照；真实绑定上限更低则另按绑定阈值做上下界。HTTP 正文仍可用，Hub 按完整记录上限拒绝，同一 codec 不会把值拆成两个调用。

## M4 独立发布与成本

同一数据分别走手写直接读写、显式生成 codec、显式官方元数据对照。官方对照遇类型表示或重名规则差异时按预先记录的语义差异归类，不把宽松输出当通过。独立 NuGet 消费者在托管、NativeAOT、NetWasm 和 WASI 候选分别跑 J01–07 适用向量，拒绝回退反射、保留旧程序集或夹带编译器依赖。`tests/consumers/Kx.Serialization.cs` 不引用 RPC、缓存或消息包。仅在组合消费者启用 F28。

收集 59 B、4 KiB、64 KiB、上限附近的分配、峰值、吞吐、p95、压缩增量及 1/32/128 个 DTO 的编译增量。比较同目标手写参考，按 [Testing](testing.md) 的固定判据决定回归。结果随锁、目标、签名、诊断、实际读取字节、最小失败输入存入 `artifacts/framework/<sha>/serialization/M4/`。不支持的目标记阻塞，禁止降级为通用反射。

## 上游行为与实施映射

主参照为 dotnet/runtime v11.0.1 的 System.Text.Json，按固定提交核对 [Utf8JsonReader.cs](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/src/System/Text/Json/Reader/Utf8JsonReader.cs)、[读取器测试](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/tests/System.Text.Json.Tests/Utf8JsonReaderTests.cs)和[生成测试](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/tests/System.Text.Json.SourceGeneration.Tests/JsonSerializerContextTests.cs)。主线改动按 Design 的 Reader/Writer 对照复验。只采用 UTF-8 原语与显式元数据模式，Kx 独自定义重复键、数值和历史版本行为。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [`JsonSerializerContext.GetTypeInfo`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/src/System/Text/Json/Serialization/JsonSerializerContext.cs#L108) | [`JsonSerializerContextTests.VariousNestingAndVisibilityLevelsAreSupported`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/tests/System.Text.Json.SourceGeneration.Tests/JsonSerializerContextTests.cs#L20) | JsonModel.cs 从声明构造可见类型图，拒绝超出指定 DTO 子集的嵌套或不可见声明 | J01、J06，生成静态属性可跨程序集调用，合法邻根仍有输出 |
| 2 | [`Utf8JsonReader.Read`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/src/System/Text/Json/Reader/Utf8JsonReader.cs#L278)、[`Utf8JsonReader.GetString`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/src/System/Text/Json/Reader/Utf8JsonReader.TryGet.cs#L27) | [`RequiredKeywordTests.RequiredPropertyOccuringTwiceInThePayloadWorksAsExpected`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/tests/Common/RequiredKeywordTests.cs#L65) | JsonEmitter.cs 按解码后名字记录 seen，已知和未知对象都检查。上游允许的重复在此拒绝 | J02，转义别名重复定位第二键，缺字段独立报错 |
| 3 | [`Utf8JsonReader.Read`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/src/System/Text/Json/Reader/Utf8JsonReader.cs#L278)、[`Utf8JsonReader.CurrentDepth`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/src/System/Text/Json/Reader/Utf8JsonReader.cs#L105) | [`Utf8JsonReaderTests.TestDepthBeyondLimit`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/tests/System.Text.Json.Tests/Utf8JsonReaderTests.cs#L1856)、[`Utf8JsonReaderTests.CommentsAreInvalidByDefault`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/tests/System.Text.Json.Tests/Utf8JsonReaderTests.cs#L2696) | ReaderTests.cs 从根深度 1 验证生成读取逻辑，跳过字段也计入共享上限 | J03，16 层通过、17 层失败，注释不得被当成空白 |
| 4 | [`Utf8JsonReader.BytesConsumed`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/src/System/Text/Json/Reader/Utf8JsonReader.cs#L77)、[`Utf8JsonWriter.WriteStringValue`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/src/System/Text/Json/Writer/Utf8JsonWriter.WriteValues.String.cs#L47) | [`Utf8JsonReaderTests.InvalidJsonSplitRemainsInvalid`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/tests/System.Text.Json.Tests/Utf8JsonReaderTests.cs#L2034)、[`Utf8JsonWriterTests.EscapingTestWhileWritingSurrogate`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/tests/System.Text.Json.Tests/Utf8JsonWriterTests.cs#L517) | ReaderTests.cs 与 WriterTests.cs 比较全部切分点，先拒绝孤立代理项，完整帧才创建对象 | J04，七字节样本逐点复原，截断不产生 DTO |
| 5 | [`Utf8JsonWriter.Grow`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/src/System/Text/Json/Writer/Utf8JsonWriter.cs#L1206)、[`Utf8JsonWriter.Flush`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/src/System/Text/Json/Writer/Utf8JsonWriter.cs#L448) | [`Utf8JsonWriterTests.InvalidBufferWriter`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/tests/System.Text.Json.Tests/Utf8JsonWriterTests.cs#L1680)、[`Utf8JsonWriterTests.GrowBeyondBufferSize`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/tests/System.Text.Json.Tests/Utf8JsonWriterTests.cs#L1705) | JsonEmitter.cs 先在有界私有缓冲写规范数值文本，失败丢弃整个缓冲 | J05，溢出无可见前缀，2^53+1 原样往返 |
| 6 | [`JsonSerializerContext.GetTypeInfo`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/src/System/Text/Json/Serialization/JsonSerializerContext.cs#L108) | [`JsonSerializerContextTests.Converters_AndTypeInfoCreator_NotRooted_WhenMetadataNotPresent`](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/tests/System.Text.Json.SourceGeneration.Tests/JsonSerializerContextTests.cs#L150) | JsonDiagnostics.cs 对未登记的类型关闭隐式回退，组合消费者按版本绑定读者 | J06、J07、F28，主包无反射补救，三处正文均为 59 字节，旧消息只由 v1 读者复原 |
| 7 | [GetString](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/src/System/Text/Json/Reader/Utf8JsonReader.TryGet.cs#L27) | [TestingGetStringInvalidUTF16](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/tests/System.Text.Json.Tests/Utf8JsonReaderTests.TryGet.cs#L1085) 与 [TestingGetStringInvalidUTF8](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/tests/System.Text.Json.Tests/Utf8JsonReaderTests.TryGet.cs#L1105) | JsonEmitter.cs 在已确定字符串类型之后隔离解码错误，未知字段同样校验 | J08，未知孤立高代理项偏移 40，路径为空，构造 0 次 |
| 8 | [TryGetDouble](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/src/System/Text/Json/Reader/Utf8JsonReader.TryGet.cs#L1169) | [TestingTooLargeDoubleConversionToInfinity](https://github.com/dotnet/runtime/blob/ee358105ac01d75539f3b08a5afd8230664af4ff/src/libraries/System.Text.Json/tests/System.Text.Json.Tests/Utf8JsonReaderTests.TryGet.cs#L649) | NumericTests.cs 将上游可表示的非有限结果拒绝在 DTO 外 | J08，已声明 double 的 1e400 失败，零系数下溢保留零 |

1 先冻结声明，2–3 与 4–5 各由读写测试方独立造样，6 在两路通过后接入领域。升级失败先停 v2 写入，恢复双读者与原字节，排查首个差异位置。已写 v2 的分区不能直接切为只读 v1。
