# Http · 从端点表到首字节

下列验收均为未来实现目标，文档校验仅检查规格与调度。

## M1 合同与负例

* `src/Kx.Http/{Contracts,HttpEndpointAttribute,HttpRouter}.cs`、`tests/Kx.Http.Tests/` 锁定无 ASP.NET Core 的公开签名。先用手写路由和捕获输出双桩，记录 Status、Headers、Write、Abort、Finish、Dispose 和调用顺序。路由矩阵保存为 `Cases/routes.json`。
* `src/Kx.Generators/Features/Http/` 与 `tests/Kx.Generators.Tests/Features/Http/` 负责增量图和生成快照。输入 GET /a/{id} 与 GET /a/{name} 得 KXHTTP001，/a/{x}/{x} 或非法 method 得 KXHTTP002，未标记控制器的实例方法或原始静态 handler 缺上下文得 KXHTTP003。校验诊断位置、零可用冲突路由、手写等价异常。改变一份非端点文件，生成文本及相应追踪节点结果不变。生成器缺席时手写路由仍能跑。
* 明确两条可独立开发的路径，M2 的路由、响应无需等待 Streaming，M3 的 SSE 与宿主适配分别消费已冻结契约，不改变 Http 依赖图。

## M2 主实现

1. `TargetParser.cs` 与 `RouteTable.cs` 先解析再整段匹配。对照 [WebFlux 映射测试](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-webflux/src/test/java/org/springframework/web/reactive/result/method/RequestMappingInfoHandlerMappingTests.java) 及 [MVC 同组行为](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-webmvc/src/test/java/org/springframework/web/servlet/mvc/method/RequestMappingInfoHandlerMappingTests.java)。getHandlerBestMatch 对应 /a/me 优先 /a/{id}，尾斜杠额外段 404。handleMatchUriTemplateVariablesDecode 的 a%2Fb 在 Kx 特化为 400，a%252Fb 仅解码到 a%2Fb。测试 %00、%ZZ、%2e%2e、反斜杠、非法 UTF-8、8192/8193 字节、本字面段走不通而完整参数路径可匹配。
2. `Negotiation.cs` 对照 getHandlerRequestMethodNotAllowed、getHandlerMediaTypeNotSupported、getHandlerTestMediaTypeNotAcceptable、getHandlerHttpOptions。仅 GET 时 DELETE→405，Allow=GET, HEAD, OPTIONS，OPTIONS→204。显式 HEAD 优先，无显式 HEAD 回退但无正文。POST 缺 JSON 媒体类型→415，Accept 为 application/json;q=0,*/*;q=1 拒绝 JSON→406。重复查询 a=1&a=2 保序，标量绑定拒绝，+ 与 %20 区别保留。对照 [SharpFlare 请求测试](https://github.com/sebastienros/SharpFlare/blob/1563d5dfddf7e2db95367013ff80c7eaae3db9f2/tests/SharpFlare.Tests/CfHttpAndRouterTests.cs) 的 HeadFallback 和 QueryAll。
3. `ResponseState.cs`、`Problems.cs` 实现状态转换。未提交抛错产生一次 500，只含固定字段。已写一次后抛错只 Abort，零次 Finish，体释放一次。双 Start、204 写体必须失败。认证失败 401 带挑战，越权 403，鉴权源离线 503，校验失败 400。分别断言服务调用为零。断开正在读取的请求并发出取消，不能改写成 500。
4. `EndpointCases.cs` 通过样例 handler 验证同一 ETag 两个 If-Match 竞争时一个成功一个 412，弱 If-None-Match 命中 304，切换用户重新鉴权。Webhook 在验签前不得解析或改写原始字节，使用已验证与失效双桩。批处理 0、1、32、33 项及中途越权，32 项的第 17 项失败不吞掉第 18 项。累计正文限制减一、等于和加一按块模式及 Content-Length 各跑一遍，原始上传超限删除临时对象。

## M3 集成与故障

* `src/Kx.Http.Sse/`、`tests/Kx.Http.Sse.Tests/`。逐字节切分汉字与四字节字符，覆盖 CRLF 跨块、BOM、注释、多行 data、空行、id 延续、空 id、多个事件并块、残帧、64 KiB±1。对照 [ReaderTests](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/test/java/org/springframework/http/codec/ServerSentEventHttpMessageReaderTests.java) 的 readServerSentEventsWithMultipleChunks、maxInMemoryLimit 与 [WriterTests](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/test/java/org/springframework/http/codec/ServerSentEventHttpMessageWriterTests.java) 的 writeMultiLineString。对照标准 EventSource，换行数据必须作为 JSON 内容还原，不出现伪造的第二个事件。尾帧只出现一次，断流无尾帧。过期游标首项前 410，后续异常只能断流。挂起写时源不能提前 Move。F12 在第一项已提交后断线，源 Dispose 同时抛错。仅一次 Abort 与源释放，零次第二响应，主因保留取消，清理失败写入脱敏诊断。
* `src/Kx.Cloudflare.Http/`、`tests/Kx.Cloudflare.Http.Tests/`。在 workerd 对接 Runtime.ICfBody。以 producer 在首帧后等待外部信号为因果测试，客户端收到首帧后才允许提交末帧，证明未整流缓存。另以读端取消、写端错误、并发两租户请求、宿主标准化路径和重复 Set-Cookie 测试 I/O 归属。记录 guest 见到的目标与发送值，已被宿主归一化的输入不得宣称逐字节验证。云端小流量复验首帧、断线释放及资源计量，禁止用 workerd 代替。

## M4 独立发布

按 Http 单包、Http.Sse、Cloudflare.Http 分别离线消费 nupkg。普通 HTTP 包不能出现 Streaming、Security 或宿主依赖。手写与生成路由相同输入逐项比对。托管、NativeAOT、NetWasm分别跑请求和分块语料，归档实际加载程序集、路由表、首字节时延、流中断前后保留量、每帧跨宿主次数和压缩体积。对照直接宿主 handler，固定 1/100/1000 条路由，分别测字面命中、参数命中、404、1000 帧流。发布报告将通用字节流和 SSE 能力分列，任一未验证不得标为通过。

在 Plan 用 `python3 eng/ci/schedule.py --module http` 查看调度依赖。

### H-Bytes · 独立生成可复现 SSE 输入

在 Python 3.11+ 运行。第一项应为 64 字节，尾帧 24 字节，共 88 字节。下面切分得到 89 种边界；每种都应只解析一项，s 中是一个真实 LF。保存 stdout 的十六进制作为测试输入，不向 Worker 发请求。

```python
import json
frame = b'event: item\nid: c7\ndata: {"sequence":"1","value":{"s":"A\\nB"}}\n\n'
tail = b'event: kx.end\ndata: {}\n\n'
wire = frame + tail
assert (len(frame), len(tail), len(wire)) == (64, 24, 88)
assert wire.count(b'\n\n') == 2
assert json.loads(frame.split(b'data: ')[1])['value']['s'] == 'A\nB'
assert sum(wire[:i] + wire[i:] == wire for i in range(len(wire)+1)) == 89
print(wire.hex())
```

| 以该 wire 为起点的改动 | 送给目标实现后的预期 |
| --- | --- |
| 把全部 LF 换为 CRLF，再拆在每个 CR 之后；给起始位置加 EF BB BF | 1 项，Kind=item，Cursor=c7，正常关闭 |
| 将 A 替换为月的 E6 9C 88，分别拆在 E6、9C 后 | 一次解析，s 的首字符为月。把 9C 改为 FF 后零项并报 http.sse |
| 在 `"value"` 之前加 LF 和 `data: ` | 两行 data 以 LF 拼接，JSON 有效，结果不变 |
| 将 A 替换为 65473 个 A，或再多一个 A | 前者 65536 字节，成功。后者 65537，拒绝且不交付。单独测试 65537 字节无 LF 的输入同样立即拒绝 |
| 去掉末尾 24 字节，或只去掉尾帧最后的 LF | 第 1 项已提交，随后报 http.sse，禁止当作成功完成 |
| 首项的 sequence 改成数值 1，尾帧 data 改为 null，分别执行 | 前者零项，后者一项，均异常结束。传输层不自动重连 |

### H-Boundary · 同一请求的所有者

* M2 在 RouteTableTests 登记 POST /p/x、GET /p/{id}。GET /p/x 得 405、Allow=OPTIONS, POST，参数 handler 零次。HEAD 回退 GET SSE，准入一次，200、Write=0、源 Get=0、Finish=1。拒绝的跨站预检没有 Access-Control-Allow-Origin。
* M2 在 EndpointCases 分别令 32 项中第 17 项预检拒绝与执行前撤权。前者 403、服务调用 0 次。后者 200、索引 16 为 403 security.forbidden、索引 17 成功，调用 31 次。32 条长度 2048 的错误路径令 problem 超限，只保留装得下的最长完整前缀，严格 UTF-8，大小 ≤16384。普通异常不带 errors。
下列四组并入 F12，每例 Body.Dispose=1，业务均不重试。除专门的无响应例以外，计数取原始宿主输出，区分包装器校验与宿主实际接收。

* H-Upload（M2）令 L=67108864。声明 L+1 直接 413、admit=Read=0。无声明且被拒绝时 403、Read=0。授权后未知长度分块给 L 并 EOF，发布一次；追加 1 字节则读至 L+1 停止、413。声明 L 实给 L−1 得 400。只读一块就 Start 即使 handler 捕获并返回也得到 500。后三例撤销各一次，发布和成功响应均为 0。
* H-Deadline（M2/M3）Router 与 CfHttpBridge 均在 handler 调用后将时钟推到业务截止 100。独立写截止 120 且连接有效，只有 503、Finish=1、Abort=0。改传 null、写截止 100、断线同时到达或仅见来源不明的取消，均 Start=Finish=0、Abort=1。另在 503 的 Start 后推进至 120，Write=Finish=0、Abort=1。
* H-Commit（M2/M3）首项 format 抛错仅 Start [500]、Finish=1。宿主记录 200 后抛错且 Started=false，仅 Start [200]、Write=Finish=0、Abort=1。未确认的 Finish 抛错时 Finish=Abort=1，确认后清理抛错仅诊断且 Abort=0。反例按 Started=false 补发 500 必须被 Start 序列检出。
* H-Commit 另对空流和一项流挂起六参 WriteAsync 的 beforeEnd，观察源已释放一次，尾帧和 Finish 均为 0。放行后回调、尾帧和 Finish 各一次。改为回调抛错，保留同一异常，尾帧和 Finish 均 0，Abort=1，读端报 http.sse。改为源释放先抛错，回调次数为 0，调用方清理一次。五参重载复跑原字节样本。
* H-Head（M3）仅注册 GET /events。每例重置准入桩，第 1 次通过、第 2 次拒绝。HEAD 只入场一次，200、handler=Get=Write=0、Finish=1。GET 首项合法时提交前拒绝，admit=2，仅一次 403 problem，零 SSE 帧、源释放一次。改为首帧成功后撤权，仅首帧、无 kx.end，Abort=1、Finish=0。

### H-Orders · 空白 Web 项目的第一对端点

1. M1 冻结声明及手工预期，M2 以本地签名夹具编译。H-Orders 联合应用在 `tests/web/Slice.csproj` 从 `dotnet kx new Shop --starter web` 生成的单独消费项目运行 `dotnet kx test-slice web`。按 Design 放入 OrdersController、OrderDraft 与 IOrders 桩。保留 App.StartAsync、真实策略表、Router 和生成器，替换业务存储及宿主输出。先仅 GET，再加入 POST，业务方法里手写绑定、服务解析、编码和 Start 均为 0 处。新加静态同形 GET 必须 KXHTTP001，漏占位符、错媒体、重复 operation 分别 KXHTTP004/005/006。只编译旧静态样例仍可无参 Create。
2. M2 在 Features/Http 的 ControllerReader、ArgumentBinder、ResultEmitter 共享现有 Routes 单元。请求 `GET /orders/7?term=%E6%9C%88%2B%20x` 得 long 7 与字符串“月+ x”。缺 term 为 null，空 term 为 ""，再加第二个 term 返回 400。另用 FromHeader 和 FromQuery 映射单头、重复数组，缺省值、重复头、大小写和路径 ID 不可被正文覆盖分别断言。POST 缺 Content-Type、Accept 拒绝、空 JSON、J-Orders 的空白 Note 依次 415、406、400、400，只有最后一个带 /Note 和 blank，服务构造始终 0。有效正文提交一次，204、零 Write。HttpResult 201 仅交付有效 Location，注入换行改为安全 500。
3. M3 在 ControllerSliceTests 按序记录准入、Enter A/B、开域、绑定、验证、解析、调用、编码、关域、写、Leave B/A 和 Finish。B 抛 http.throttled 仅退出 A，429、零开域。撤权时零 Enter。并发租户分别种入请求门面，用 App 工厂的 ValidateHttp_N 回调核对检查器和业务构造器取得同一门面，scope 与门面不可串用，取消一次只影响一个请求。加入同键 Scoped 检查后，旧无委托 HttpRoutes.Create 调用须编译失败，切回 App.CreateHttpRoutes 自动传三参回调后恢复。断流、HEAD 复跑 H-Head、H-Commit，隐式 SSE HEAD 零过滤器。强行让过滤器两次触发业务必须被调用计数检出。
4. M4 对比 HttpRoutes.OpenApiJson 的路径、默认值、参数位置、必需性、204 和错误媒体。旧 handler 与新控制器用同一请求分两次建表比较，逐操作切换。发布门槛是结果、权限、清理和文档均相符，失败恢复旧表，禁止双挂和写请求双跑。独立执行 F04、F07、F12 的原有断言。

H-Orders 单包装配 `public sealed record Echo(long Id);` 的 POST 回显。输入与输出字面金标均为 `{"Id":"9007199254740993"}`，25 字节，无 LF。改成 JSON 数字、前导零字符串、转义重名或未知子树重名，均 400、零调用。驱动金标登记到 KXHTTP006，保留 003 旧上限须使错媒体诊断清单校验失败。另给两个声明次序相反的 OrderDraft 操作各接不同的计数检查器，交换声明后 App 工厂仍按实际 Operation 命中一次，空白 Note 得 /Note、blank，零控制器实例。

### H-Product 回执下载的产品验收

1. M1 在 `tests/Kx.Http.Tests/FileResponseTests.cs` 构造 `GET /orders/42/receipt` 和相同路径的 HEAD 回退。源固定 [0,1,2,3]、标签 v1，以计数器分别记录准入、查元数据、打开区间、Start、Write、关闭。先用字面预期，不能用被测解析器生成期望。未授权时除了准入其余业务次数均为 0。
2. M2 在 `src/Kx.Http/HttpFiles.cs` 实现条件顺序、范围裁剪、单读和末片保留。`Range: bytes=1-2` 加 `If-Range: "v1"` 返回 206、bytes 1-2/4、长度 2、[1,2]，只开 (1,2)。改为 `bytes=3-` 或 `bytes=-1` 都返回 [3]。`bytes=4-` 返回 416、bytes */4。`If-None-Match: W/"v1"` 返回 304，未命中的 If-Match 为 412，HEAD 带 Range 为 200 和长度 4。后四组打开次数 0。过期 If-Range 与越界 Range 同时出现必须返回 200 和完整四字节，交换判断次序的反例将误得 416。补测带逗号的标签、空对象、多段及超大数字，确保没有溢出或重复开源。
3. M3 用先返回一字节再短读的源验证已提交时仅 Abort 一次。一次交齐四字节后再多给一字节，首片已是末片，未提交，返回 500。查元数据后立即覆盖，open 返回 null，Router 只 Start(409) 和 Finish 各一次，严格解析完整 application/problem+json，status=409、code=http.conflict、title=Conflict，文件字节 0，旧版头 0。空体、混入任一文件字节或补发第二响应都失败。M4 单包用静态映射消费。E16 另做浏览器真实 GET、HEAD、304、206 和客户端取消；选装对象存储的独立应用才连 [P10](providers.md)。N 的传输适配器若不能保证原始长度、禁止变换和版本条件，则停用此路由，普通查询保持可用。

**2026-12-24 上游实验。** 使用末表最后一行固定提交的原始文件，GraalVM JDK 25.0.5.1、Spring Framework 7.1.1 的 core、beans、web、messaging，JUnit Console 6.0.3、Mockito 5.23.0 和 AssertJ 3.27.7。以 `javac -parameters` 编译并将输出目录置于依赖之前，加载 mockito-core javaagent 后直接选择对应测试类。文件为 HttpRange.java 与 HttpRangeTests.java，原始测试 25/25 通过。对照包含旧 If-Range 先于非法范围的分支。Spring 另支持日期与多段，Kx 选择忽略这些条件下的分段读取。无跳过或失败。此实验未加载产品程序集。

**编译反例。** 在仅登记本模块生成特性的独立夹具里，给合法记录增加一个类型为 `sealed class FormFailure : Exception` 的成员，再替换为 KxException 的外部派生类。两次分别断言 KXHTTP005，定位该成员或其所属参数。还原原合同后诊断消失。测试附加引用不进入主包。

### H-Isolation · 普通端点、下载、SSE 与 Worker 四种消费

1. M1 在 `tests/Kx.Http.Tests/IsolationTests.cs` 冻结预期，M2 以主包注册 GET /orders/{id} 和手写准入。允许 id=7，拒绝 8，分别断言一次处理与零次处理。按上游 getHandlerBestMatch 核对字面路由优先级。额外用只读内存提供同版本文件，Range=bytes=1-2 得 206 与两个字节，源释放一次。全程无 Providers、Streaming、Security、ASP.NET 和 Cloudflare 引用。
2. M2 在 `Features/Http/` 增量夹具只放普通控制器与无标记 DTO。把单值改为 BCL 的 IAsyncEnumerable，在缺 Http.Sse 时只报 KXGEN002。再以精确桥签名补齐 Http.Sse 和 Streaming，Routes 恢复。只删 Events 单参重载，普通序列报 KXGEN002 并撤表，独立的 StreamEvent 序列不受影响。M3 实装桥复跑 H-Bytes 与 H-Commit。把流声明为非 GET 单独验 KXHTTP005。恢复普通方法后移除 SSE 包，原始路由与 schema 快照相同。
3. M3 分开组装 Cloudflare.Http 和 Http.Sse。仅 Worker 桥时验证普通响应与取消，不要求原生 SSE 资格。仅 SSE 时只用进程内捕获输出。两者同时装入后复跑首帧阻塞实验，观察一次格式化、一次 Start、一次终止、零重复前缀。转发授权由测试入口显式提供。
4. M4 对 F12 比较还原与加载。SDK 11.0.101 的本地空壳包实测 Http 还原 Core、Http，另装 Http.Sse 增两项，单独改装 Cloudflare.Http 增 Cloudflare.Http 与 Cloudflare.Runtime，双选共六项。依次强引未装的 Streaming、SignalR、Http.Sse、Rpc 均编译失败。真实包仍须在无开发依赖的消费项目复验，故意增加隐式包或多余导出时阻止发布。

## 上游行为与实施映射

主参照为 Spring Framework 的 WebFlux，锁定提交 `6774ccd8e29d35898ef2fa47073e86ade0fc0501` 的 [请求映射源码](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-webflux/src/main/java/org/springframework/web/reactive/result/method/RequestMappingInfoHandlerMapping.java) 与 [请求映射测试](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-webflux/src/test/java/org/springframework/web/reactive/result/method/RequestMappingInfoHandlerMappingTests.java)。沿用分层匹配与单事件写出，将反射调用与 Reactor 调度改为静态路由和显式 await。缓存写条件、Webhooks、批次、Worker 和流式终态作为 Kx 附加场景逐项验证。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [RequestMappingInfoHandlerMapping.getMappingComparator](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-webflux/src/main/java/org/springframework/web/reactive/result/method/RequestMappingInfoHandlerMapping.java#L91) | [RequestMappingInfoHandlerMappingTests.getHandlerBestMatch](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-webflux/src/test/java/org/springframework/web/reactive/result/method/RequestMappingInfoHandlerMappingTests.java#L116) | RouteTable.cs 和 HttpRoutes.Create 固化字面段优先和静态冲突检测，不执行运行时扫描 | KXHTTP001 拒绝重复形状，getHandlerBestMatch 只命中 /a/me 一条 |
| 2 | [RequestMappingInfoHandlerMapping.handleMatch](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-webflux/src/main/java/org/springframework/web/reactive/result/method/RequestMappingInfoHandlerMapping.java#L110) | [RequestMappingInfoHandlerMappingTests.handleMatchUriTemplateVariablesDecode](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-webflux/src/test/java/org/springframework/web/reactive/result/method/RequestMappingInfoHandlerMappingTests.java#L226) | TargetParser.cs 仅解码一次，收紧编码斜杠，禁止越过路由段边界 | handleMatchUriTemplateVariablesDecode 的 a%2Fb 返回 400，a%252Fb 解出 a%2Fb |
| 3 | [RequestMappingInfoHandlerMapping.handleNoMatch](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-webflux/src/main/java/org/springframework/web/reactive/result/method/RequestMappingInfoHandlerMapping.java#L166)、[PartialMatchHelper.hasConsumesMismatch](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-webflux/src/main/java/org/springframework/web/reactive/result/method/RequestMappingInfoHandlerMapping.java#L258) | [RequestMappingInfoHandlerMappingTests.getHandlerRequestMethodNotAllowed](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-webflux/src/test/java/org/springframework/web/reactive/result/method/RequestMappingInfoHandlerMappingTests.java#L125)、[getHandlerMediaTypeNotSupported](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-webflux/src/test/java/org/springframework/web/reactive/result/method/RequestMappingInfoHandlerMappingTests.java#L145)、[getHandlerTestMediaTypeNotAcceptable](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-webflux/src/test/java/org/springframework/web/reactive/result/method/RequestMappingInfoHandlerMappingTests.java#L162) | Negotiation.cs 依次检查方法、输入类型、输出类型，使用固定的 q 与通配符规则 | getHandlerRequestMethodNotAllowed 返回 405 并含三种 Allow 方法，后两项依次 415 和 406 |
| 4 | [WebFlux InvocableHandlerMethod.invoke](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-webflux/src/main/java/org/springframework/web/reactive/result/method/InvocableHandlerMethod.java#L170) | [InvocableHandlerMethodTests.exceptionInResolvingArg](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-webflux/src/test/java/org/springframework/web/reactive/result/method/InvocableHandlerMethodTests.java#L131)、[checkNotModified](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-webflux/src/test/java/org/springframework/web/reactive/result/method/InvocableHandlerMethodTests.java#L217) | HttpRouter.DispatchAsync 在调用前校验身份和 DTO，ResponseState.cs 将已提交与未提交分开，EndpointCases.cs 增加原子版本竞争 | EndpointCases.cs 同版本两写恰有一次 412，条件读取命中 304。H-Commit、H-Deadline（F12）提交后零次第二响应 |
| 5 | [WebFlux InvocableHandlerMethod.invoke](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-webflux/src/main/java/org/springframework/web/reactive/result/method/InvocableHandlerMethod.java#L170) | [InvocableHandlerMethodTests.cannotResolveArg](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-webflux/src/test/java/org/springframework/web/reactive/result/method/InvocableHandlerMethodTests.java#L104)、[invocationTargetException](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-webflux/src/test/java/org/springframework/web/reactive/result/method/InvocableHandlerMethodTests.java#L156) | HttpAdmission 和 EndpointCases.cs 将原始 Webhook 验证放在业务解析前，批量操作分开记录外层与单项错误 | EndpointCases.cs 校验失败时业务调用 0，32 项中第 17 项失败而第 18 项仍执行，33 项整批拒绝 |
| 6 | [ServerSentEventHttpMessageReader.buildEvent](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/main/java/org/springframework/http/codec/ServerSentEventHttpMessageReader.java#L128)、[LimitTracker.afterLineParsed](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/main/java/org/springframework/http/codec/ServerSentEventHttpMessageReader.java#L244) | [ServerSentEventHttpMessageReaderTests.readServerSentEventsWithMultipleChunks](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/test/java/org/springframework/http/codec/ServerSentEventHttpMessageReaderTests.java#L80)、[maxInMemoryLimit](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/test/java/org/springframework/http/codec/ServerSentEventHttpMessageReaderTests.java#L238) | SseReader.ReadAsync 先按字节设限再按行聚合，增加 kx.end 检查与业务游标验证 | H-Bytes 的 89 种切分均交付 1 项，65537 字节零交付，缺尾帧报 http.sse |
| 7 | [ServerSentEventHttpMessageWriter.write](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/main/java/org/springframework/http/codec/ServerSentEventHttpMessageWriter.java#L92)、[encodeEvent](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/main/java/org/springframework/http/codec/ServerSentEventHttpMessageWriter.java#L139) | [ServerSentEventHttpMessageWriterTests.writeMultiLineString](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/test/java/org/springframework/http/codec/ServerSentEventHttpMessageWriterTests.java#L98)、[writePojo](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/test/java/org/springframework/http/codec/ServerSentEventHttpMessageWriterTests.java#L135) | SseWriter.WriteAsync 和 CfHttpBridge.DispatchAsync 每帧一次等待，JSON 内嵌 LF 使用转义，宿主先交还 readable | H-Bytes 首项 64 字节、尾帧 24 字节。H-Head 不枚举。F12 首帧后断开只 Abort 一次且源释放一次 |
| 8 | [RequestResponseBodyMethodProcessor.resolveArgument](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-webmvc/src/main/java/org/springframework/web/servlet/mvc/method/annotation/RequestResponseBodyMethodProcessor.java#L140-L175) | [RequestResponseBodyMethodProcessorTests.resolveArgumentRequiredNoContent](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-webmvc/src/test/java/org/springframework/web/servlet/mvc/method/annotation/RequestResponseBodyMethodProcessorTests.java#L174-L181) | ArgumentBinder 按声明读取唯一请求体，验证后解析控制器 | H-Orders 缺体 400，空白 Note 仅验证失败 |
| 9 | [ResponseEntityResultHandler.handleResult](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-webflux/src/main/java/org/springframework/web/reactive/result/method/annotation/ResponseEntityResultHandler.java#L116-L189) | [ResponseEntityResultHandlerTests.responseEntityHeaders](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-webflux/src/test/java/org/springframework/web/reactive/result/method/annotation/ResponseEntityResultHandlerTests.java#L179-L191) | ResultEmitter 从强类型结果选择状态、Location 与正文，统一受 Router 提交门约束 | H-Orders 201 仅暴露通过检查的 Location |
| 10 | [HandlerExecutionChain.triggerAfterCompletion](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-webmvc/src/main/java/org/springframework/web/servlet/HandlerExecutionChain.java#L131-L169) | [HandlerExecutionChainTests.earlyExitInPreHandle](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-webmvc/src/test/java/org/springframework/web/servlet/HandlerExecutionChainTests.java#L78-L85) | Router 只逆序退出已成功进入的过滤器，拒绝绕过准入 | H-Orders B 拒绝后只退出 A，开域 0 次 |
| 11 | [HttpRange 的 resolveRanges](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/main/java/org/springframework/http/HttpRange.java#L152-L168) | [HttpRangeTests 的 resolveRangesIgnoresInvalidRangeWhenIfRangeDoesNotMatch](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/test/java/org/springframework/http/HttpRangeTests.java#L146-L156) | `HttpFiles` 先判表示版本，再选一个字节区间。日期和多段不进入部分读取。 | H-Product 过期 If-Range 搭配错误 Range 仍读完整表示，匹配时只读两字节。 |

第 1 步和第 6、7 步的参考语料并行准备。第 2、3 步基于同一份路由表并行，第 4 步通过后接第 5 步。第 6、7 步在 Streaming 契约冻结后独立实现，合流时运行 F12 和 E03。SSE 或 Worker 桥回归时回退该桥与对应宿主清单，已开始的流只关闭，客户端持已确认游标重连。若为授权、路由或响应状态错误，回退整组 Http 与生成器产物，并重放全部 7 步。

第 8 至 10 步在基础合同冻结后并行准备夹具，集成后复跑本页业务切片，任何权限、兼容或释放断言失败均阻止该入口发布。

第 11 步依赖第 1 步的路由匹配和响应提交门。用独立四字节源验收，真实对象存储由应用另行组装。
