# SignalR · 协议、官方客户端与唤醒

在 Plan 用 `python3 eng/ci/schedule.py --module signalr` 查看调度依赖。以下是未来实现验收，文档检查不计入互操作证据。协议基准为 JSON v1，经 WebSockets Text。

## M1 合同与负例

1. `src/Kx.SignalR/Contracts.cs` 定义 HubCall、HubSession、HubMethod 和宿主端口。独立 `tests/Kx.SignalR.Tests/Fixtures/` 提供脚本时钟、目录、可阻塞输出、可撤销授权、双向调用驱动。建立 records.json 语料，每条同时记录原始 UTF-8 十六进制、输入分块、预期帧、状态及副作用次数。正常回复比较 JSON 结构、字段缺失与 null 差别、末尾单 RS。
2. `src/Kx.Generators/Features/SignalR/` 与 `tests/Kx.Generators.Tests/Features/SignalR/` 检查声明。输入 Echo/echo 报 KXSIGNALR001，未标记 HubController 的实例方法、非法签名、5 个上传流或目标过长报 KXSIGNALR002。未引用 RPC 时不得生成 RPC 引用。检查用户列表与生成列表的允许操作完全相同。
3. 先写 [HandshakeProtocolTests](https://github.com/dotnet/aspnetcore/blob/eaa350d1b3433cb72cdc1c80529274914e73374e/src/SignalR/common/SignalR.Common/test/Internal/Protocol/HandshakeProtocolTests.cs) 对照。ParsingHandshakeRequestNotCompleteReturnsFalse 对应无 RS 时不应答，ParsingHandshakeRequestMessageSuccessForValidMessageWithMultipleSegments 对应每个字节位置切分。MessagePack、version=2、首条为 Ping 都发握手错误并关闭，业务次数为 0。时钟 14999 毫秒未超时，15000 毫秒超时。

## M2 主实现与分派

按 `RecordReader.cs` → `JsonHubCodec.cs` → `CallRegistry.cs` → `HubSession.cs` 实施。发送队列和目录可独立开发。所有回放还须检查无悬空 task、零未释放 scope、每 ID 唯一终态。[微软 HubConnectionHandlerTests](https://github.com/dotnet/aspnetcore/blob/eaa350d1b3433cb72cdc1c80529274914e73374e/src/SignalR/server/SignalR/test/Microsoft.AspNetCore.SignalR.Tests/HubConnectionHandlerTests.cs) 和 [JS 功能测试](https://github.com/dotnet/aspnetcore/blob/eaa350d1b3433cb72cdc1c80529274914e73374e/src/SignalR/clients/ts/FunctionalTests/ts/HubConnectionTests.ts) 用于以下映射。

| 组 | 输入与上游对照 | 预期 |
| --- | --- | --- |
| H01 | SendingHandshakeRequestAndInvocationInSamePayloadParsesHandshakeAndInvocation，将握手、RS、Echo([7])、RS 合并 | 一次 {}，随后 type=3 同 ID，result=7。无 ID 的 type=1 只执行不回复 |
| H02 | ChunkedHubMessageOverTheMaxMessageSizeThrows，32768/32769 字节及部分 UTF-8，重复 type、大小写变体、空记录、无效字段、过深 JSON | 前者合法边界，超长 1009、非法 UTF-8 1007、协议错 1002，后续记录不执行 |
| H03 | HubsCanStreamResponses、NonErrorCompletionSentWhenStreamCanceledFromClient。type=4 后第 2 项阻塞，发 5 两次再放行 | 仅第 1 项与一次无错误 Completion，释放一次。未知取消无帧。流错先发已确认项再给 error |
| H04 | JS 的 invoke/stream 形态互换、can stream from client to server、can return result to server | 错形态为 signalr.shape，上传两个独立 streamIds 交错后各自收到有序值，反向结果区分无 result、null 与 error。重复或歧义 ID 不得串单 |
| H05 | AcceptsPingMessages、DoesNotWritePingMessagesIfSufficientOtherMessagesAreSent；常驻模式用固定时钟输入 | 14 秒发送业务消息，15 秒不补 Ping，29 秒允许 Ping，读空闲达 30 秒关闭。Close 后所有 pending 均被取消 |
| H06 | [Spring WebSocket 并发发送测试](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-websocket/src/test/java/org/springframework/web/socket/handler/ConcurrentWebSocketSessionDecoratorTests.java) sendAfterBlockedSend、sendBufferSizeExceeded | 阻塞写时单 writer，超 16 帧或 65536 字节即 1013，不无声丢消息。上传队列满仅终止所属调用 |
| H07 | 九个活动调用、超 4096 个历史 ID、同名组两个租户、加入后撤权、重复移除 | 第九个调用被拒，历史超限主动请求新连接。跨租户成员不可见，撤权后无消息发送，重复移除无副作用 |

H03 补两条带不同 ID 的非流调用，均在 type=5 后才解除屏障。已落单者正常返回 null，只有无 result、无 error 的 Completion。未提交者抛本次调用令牌的取消异常，只有一次 error=signalr.cancelled。取消帧各重发一次仍只终止一次。H17 同连接用四参 ReceiveAsync 同时受理两条独立调用，各提供不同资源工厂，反序放行，断言各开域一次、检查器和服务共享本次引用且两次不相同。准入拒绝零开域，错误工厂无 root 回退。两个同型操作交换声明后空白 Note 只触发对应链一次、零服务构造、仅回 validation.invalid。

## M3 适配桥与休眠

M3 在桥上做本地恢复与关闭。官方客户端实测和实际远端休眠归 F14，分列保留以下输入。

* `tests/Kx.SignalR.Tests/Clients/` 固定 Microsoft.AspNetCore.SignalR.Client 11.0.1、@microsoft/signalr 11.0.0 与依赖锁。对两种客户端分别跑默认协商和只开 WebSockets 的 SkipNegotiation。禁用 stateful reconnect，保留 JSON 协议。重放 H01、H03、H04、H05，记录真实握手、客户端完成/失败回调和服务端次数。另测握手版本拒绝、无效 token、不允许的 Origin、单次协商句柄二次使用与 30 秒到期。传输中断后重连 ID 改变，原组未自动恢复。不要求旧客户端自动发出单次调用取消帧，手工注入 type=5 验证接收侧。
* `src/Kx.Cloudflare.SignalR/` 与 `tests/Kx.Cloudflare.SignalR.Tests/` 实现 CF 桥。F14 将握手在 RS 前切开，回复仅一次，空闲保存附件。销毁实例，重建并复验连接归属，打开流后首项写出，再在第二项到达前取消。断言释放一次、没有第二项。分别注入附件缺失、版本不识别、过期、组权限撤销、旧宿主句柄复用、读取上传流期间崩溃。必须关闭或拒绝，无重放。F05 唤醒前撤销身份，服务调用=0。
* workerd 与真实 Cloudflare 独立记录实际 compatibility date、关闭握手、客端断开和 DO 唤醒。对照常驻定时器、按客户端 Ping 唤醒、独立 auto-response 探针三种配置，固定连接数与消息轨迹，记录收到的心跳、重建次数和计费时长。探针不参与生产权限判断。无法观察实际休眠时只记录重建模拟成功，禁止认定休眠通过。

## M4 发布证据

以单独的 Kx.SignalR nupkg 消费 H01–H07 和 H18，检查无 ASP.NET Core、Roslyn 和厂商程序集。客户端测试进程与 guest 分开。对托管、NativeAOT、NetWasm分别记录协议版本矩阵、首帧与完成延迟、发送队列峰值、最大在途调用、32/256 连接下每连接占用、慢客户端影响和跨宿主写次数。比较手写静态表与生成表。归档脱敏帧、测试版本、关闭码分布及能力限制；单次调用、双向结果、上传、休眠分别判定，任何缺证项不发兼容声明。

### H08 · 稳定客户端的帧语料

运行以下 Python 3.11+ 片段可生成握手后紧跟 RPC 请求的十六进制输入，合并共 114 字节，RS 分别位于从 0 起的 31 和 113。下行先是 3 字节成功握手，再是 66 字节的 Completion。第三方读端按对象值比较，原始中文与转义后的同一值长度不同。

```python
import json
rs = b'\x1e'
hello = bytes.fromhex('7b2270726f746f636f6c223a226a736f6e222c2276657273696f6e223a317d1e')
call = b'{"type":1,"invocationId":"7","target":"catalog.v1.find","arguments":[{"Id":"7"}]}' + rs
answer = br'{"type":3,"invocationId":"7","result":{"Id":"7","Name":"\u6708"}}' + rs
wire = hello + call
assert [i for i, b in enumerate(wire) if b == 30] == [31, 113]
assert len(answer) == 66 and json.loads(answer[:-1])['result']['Name'] == '月'
assert len(b'{}' + rs) == 3
print(wire.hex())
print((b'{}' + rs + answer).hex())
```

1. 将 wire 的 115 个切分位置依次作为两次 ReceiveAsync 的输入，特别验证第一段仅到偏移 30 的情况。重放时每次建立新会话。每个样例恰好一份握手、一条 Completion、一次授权后的服务调用，禁止在收到完整 RS 之前执行。
2. 把调用中的 Id 从字符串改成数值 7，接着用新 ID 发送合法调用。第一条 rpc.payload，下一条仍可完成。若将 arguments 整体改成字符串、加入重复 type 字段或把 type 改成 8，预期连接 1002，后续业务调用为零。把字节 1E 换成两个可打印字符反斜杠与 n，预期未完成记录，不当作合法换行分帧。
3. 在一条挂起的反向 RPC 回复中分别注入无 result、result:null、error 与 result:null 共存、同 ID 第二条完成。前两项保留差异，后两项关闭 1002。对没有 ID 的通知，不能生成伪造 ID 作为回包。
4. 上传包含 `\u001E` 的字符串必须解成一个带控制字符的值，记录数仍为一。改成原始 0x1E 时断为非法记录并关闭。连入两个连接障碍测试，一侧刻意卡住写入，另一侧握手和 Ping 仍可推进，证明没有跨连接共享写锁。

### H09–H11 · 连接全生命周期复验

1. H09 在 Clients 同时启动 .NET、Blazor WebAssembly 和 JS 的真实应用，以 [官方流客户端](https://learn.microsoft.com/en-us/aspnet/core/signalr/streaming?view=aspnetcore-11.0) 分别订阅两项、首项取消、上传两项和发送无结果通知。记录帧与完成回调。组件卸载后订阅归零，另一连接仍能调用。两次同时消费同一协商句柄，只有一次 101，另一次 404。29999 ms 与 30000 ms 用不同句柄分别得 101 与 404。直连端报告空 ID 时仍比对服务端目录。
2. H10 在 CallRegistryTests 先上传 s1，再反向请求，目标选号 s2。先让上传所属业务失败，再发迟到 s1 数据及终态，s2 仍只收到自己的结果。注入另一条 s1 Completion 则关闭 1002。用同步回送输出验证登记先于发送。撤销出站授权后通知发送数 0。
3. H11 在 CfHubBridgeTests 构造两个短生命周期出口 A/B。A 的流首项写出后挂起，B 在休眠配置接收 Ping 和取消，只有 B 发一次 Ping 回复并先退出。销毁 B 后放行 A，仅 A 发一次无错误终态，B 零次失效写。另在常驻配置阻塞 A 写，推进到上次确认写后的 15 秒并调用 TickAsync(B,context)，B 未完成且实际写入为零。放行 A 后 B 仅发已入队的 Ping，全局并发写峰值为 1，两路出口均无跨借用期访问。注入 A 写失败，B 的待发工作失败并退出，A 的帧不在 B 重试。累计 4095 个 ID 保存并恢复，再接一个成功，多一个只关闭并允许重连。连接创建后 3599999 ms 唤醒成功，重新保存后 3600000 ms 拒绝，期间握手应答累计恰好 1。目录丢失、计数不一致或零长度附件分别验证不执行业务。

### H12 · E03 连接占号和逐次入场

* M2 在 CallRegistryTests 注册连接 c1，路径 /hub，主体 A，租户 T，trace 为 32 个 1，取消令牌 ct，now=100、截止 150。入站 Echo 调用 ID 7，目录记录先收到 (c1,7,A,T)，再进入 HubAdmission，入参主体和租户均为 null，trace、ct 和 150 均保持。让验证器返回同租户主体 B，到期 140，权限明确 Permit。只允许在 A 的连接分区占号一次，B 分区零写入，短租约释放一次，返回 ID 7 的 security.forbidden，scope 和 handler 均为 0。重复 ID 7 在目录拒绝，关闭 1002，Gate 调用总数仍为 1。
* 新建独立会话让验证器返回 A/T，同样到期 140。等待 release 挂起时 scope 为 0，放行后 scope 只开一次，业务见 A/T 与截止 140。改成公开操作，验证器调用 0，业务见匿名。再分别注入已绑定的 Gate 入参、错误连接租户、准入尚未完成时收到取消，依次断言 security.forbidden、关闭 1008 且占号 0、业务调用 0。
* M3 在 CfHubBridgeTests 对照两个时间点。恢复时受控会话已变 B/T，拒绝恢复，零占号。唤醒时仍是 A/T，流首项写成功后变成 B/T，第二项写入 0 次，原 scope 释放一次，错误终态一次。重新认证为 A/T 并以已确认游标新订阅，序号重新从 1 开始，旧会话不再写入。

### H13–H16 · 双向消息及休眠边界

以下归 F14，M2 在 CallRegistryTests 和 SendQueueTests 注入屏障，M3 在 CfHubBridgeTests 重放保存与唤醒。

* H13 先正常完成上传 s1，保存、重建、恢复，首次反向调用须取 s2。注入 `{"type":3,"invocationId":"s1"}` 加 RS，关闭 1002、s2 等待失败、成功回调 0。反向 s1 完成后新上传声明 s1 同样 1002、上传 handler=0。查两份目录历史，反向号与试号不增加 reservedCount，Remove 后清空。负控仅保留活跃路由会误完成新等待者。
* H14 两种模式用相同三参 ReceiveAsync，握手后 1 ms 收 Ping，常驻回复 0、休眠 1。另令两个休眠会话上次确认写分别为 1000、1001 ms，保存 v2 并恢复，16000 ms 各收同一无 ID 通知，补 Ping 依次 1、0。改 v1、漏 lastWriteUnixMs 或写入未来时间，拒绝恢复，业务次数 0。重复 H11 核对两个短期出口。
* H15（兼 F05）挂起前帧 SendAsync，确认下一通知已入队，再撤权或移出组。放行前帧，通知失败且实际写 0，后续合法控制帧仍可发送。另在流首项写出后用其他帧占住 writer，等第二项入队再将 A/T 改为 B/T。仅第一项、一次 security.forbidden 终态，scope 与调用 lease 各释放一次，写峰值 1。负控仅入队前核验将多发一项。
* H16 入站 Target 与 Operation 均为 Echo，允许 A/T。六参构造时入站无 ID 通知执行一次，直接 NotifyAsync、InvokeClientAsync 同名均为 security.forbidden，额外准入、写、等待者与选号均为 0。新会话传 Resident 和 ["Echo"]，构造后清空源列表，Echo 通知无 ID，反向取 s1，回送一次仅完成一次。小写 echo 仍拒绝。

### H17 · 订单 Hub 的声明式收发

1. M1 冻结 KXSIGNALR001..004 的诊断金标和手工预期。M2 在 Features/SignalR 的 HandlerReader 和 HubMethodsEmitter 增加 Design 的 OrdersHub，混入一条静态 HubEndpoint。按 prefix 和本地 target 合成两条实例绑定。与静态条目只差大小写报 KXSIGNALR001。手填错误 streams 或 uploadCount 报 KXSIGNALR003。RequireAccess.ResourceMember 指定 nullable 字段报 KXSECURITY001，独立 DTO 线名不符报 KXSIGNALR004。修复后只生成一份表，ContractJson 列出 orders.submit 和 orders.follow 的精确输入与结果。
2. M2 在本地握手后发送下列字面 UTF-8 帧，末尾另加一个 0x1E，联合 web 切片重放。

```json
{"type":1,"invocationId":"7","target":"orders.submit","arguments":[{"Amount":"1.23","Id":"9007199254740993","Note":"\u6708\u002B"}]}
```

   帧不含 LF，133 字节含 RS，限额计 132。把两段转义改成原字符月+，解析业务值相同，125 字节含 RS，限额计 124。合法返回一次无 result 的 Completion。另起连接测无 ID 通知不发回帧，空白 Note 报 validation.invalid，Id 用数字报 signalr.arguments，后两者构造控制器 0 次。附加上传方法按两个 streamIds 交叉放入两个 DTO，验证委托收到同一调用的 scope，第二路坏值终止所属调用且不影响 Ping。换事件上传仍只在原调用的 scope 取检查器，关闭后重连须取新实例。
3. M3 让 A 事件启动 follow，B 事件取消，调用仅用 A 的门面和出口，源及 scope 释放一次，回一条正常 Completion。挂住写入且排队量从 65536 增至 65537，关闭 1013，零静默丢弃或二次分派。另在出队前撤权，复跑 H15。把门面改成连接字段应被并发事件测试检出。
4. M4 独立还原后复验调用与订阅。F14 用两种官方客户端各执行一次调用、订阅和 dispose，检查 H08、H13、H16，记录客户端实收和服务器实际写入。进程内切片不代表兼容结论。逐 target 替换静态 handler，回退恢复旧表并要求重连，不变更协商协议。

### H18 在用户的两个终端间复核通知

1. M1 在 `tests/Kx.SignalR.Tests/UserDeliveryTests.cs` 建常驻双桩。A/u1 的 c1、c2 均登记 orders.changed，B/u1 的 c3 另属一个租户。以已授权 A/u1 更新 Id=7 的订单，传入同一条 `[{"Id":"7"}]`。索引按 c2、c1、c1 返回，后两项完全相同。预期顺序 c1、c2，各一条 type=1、无 invocationId、target=orders.changed，结果 (2,0,0)，c3 无调用。
2. M2 在 `src/Kx.SignalR/HubUsers.cs` 实现只读快照预检与逐一等待。夹入 c3、同 ID 异会话、33 条、匿名 caller 分别验证整体零写。令 c2 在排队后撤权，c1 仍成功，结果 (1,1,0)。令 c1 写失败、c2 保持授权，结果 (1,0,1)。第一项成功后取消 caller，第二项不得进入，已发送项不重试。收集发送数、准入次数和活动链接归零。
3. M3 以桥夹具订阅，F14 再以 web 切片和两个官方客户端订阅 orders.changed，断开 c1 后重连取得 c4，下一次只给 c2 和 c4。所有连接断开返回 (0,0,0)。M4 单独验证 N 的常驻出口资格，不能常驻的宿主不得用首事件出口替代。去掉发送前复验的负例必须检出撤权后额外写入。目录故障只停用主动通知，不能影响已获准的独立请求。

**2026-12-24 上游实验。** 使用末表最后一行固定提交的原始文件，GraalVM JDK 25.0.5.1、Spring Framework 7.1.1 的 core、beans、web、messaging，JUnit Console 6.0.3、Mockito 5.23.0 和 AssertJ 3.27.7。以 `javac -parameters` 编译并将输出目录置于依赖之前，加载 mockito-core javaagent 后直接选择对应测试类。文件为 SimpMessagingTemplate.java、StubMessageChannel.java 与 SimpMessagingTemplateTests.java，原始测试 10/10 通过。对照只证明按用户选择目标、报头与参数处理。Kx 的租户校验、撤权、Hub 帧和真实客户端另验。无跳过或失败。此实验未加载产品程序集。

**编译反例。** 在仅登记本模块生成特性的独立夹具里，给合法记录增加一个类型为 `sealed class FormFailure : Exception` 的成员，再替换为 KxException 的外部派生类。两次分别断言 KXSIGNALR004，定位该成员或其所属参数。还原原合同后诊断消失。测试附加引用不进入主包。

### Hub-Isolation · 区分协议帧、业务事件与宿主

1. M1 在 `tests/Kx.SignalR.Tests/IsolationTests.cs` 冻结预期。M2 只装 SignalR 和 Core。用原始 HubMethod 跑 H01、H03 和双向上传，原生逐项发送与取消不要求 Streaming。对照 DefaultHubDispatcher 的调用模式检查，用 type=1 调用流、type=4 调用普通方法各拒绝一次，服务、上传和后续写入计数均为零，协议允许的错误终态独立计数。
2. M2 给 H17 单独保留 Task 提交方法，用无特性 DTO 和测试准入生成 HubMethods。加返回 IAsyncEnumerable 的实例方法，未装 Streaming 只报 KXGEN002，不得发布残表。补齐 Streaming 的 StreamEvent、Events 单参和 Guard 三参精确签名，只交换 Guard 后两个参数仍报 KXGEN002 并撤整表。恢复后单次 Guard、一次 Yield 和一次 Completion，删去流方法后再次移除 Streaming，普通 target 与契约不变。
3. M3 仅装 Cloudflare.SignalR、SignalR、Core 与 Runtime 复跑 H09–H12 的套接字替身，F14 再由宿主装 Runtime.SharpFlare 验真实休眠。用第二个同名 target 替代独立的 HubMethod，装配失败且旧表有效。恢复独立名称后只注册一次，不加载 Rpc 或 Http。客户端 SDK 只出现在独立客户端进程。
4. M4 保留模块还原图，F14 另存官方客户端上下行记录与重连后的授权次数。SDK 11.0.101 以本地空壳包装配单包、Worker 桥、事件映射，分别还原 2、4、3 个包，强引未选的 Streaming、Http、Rpc.SignalR.Streaming 均报 CS0246。包隔离不能替代浏览器和真实休眠证据。

## 上游行为与实施映射

主参照为 ASP.NET Core SignalR，锁定主线提交 `115002ae995bb61bf4e25b725a6be81e88355207` 的 [DefaultHubDispatcher 源码](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/Core/src/Internal/DefaultHubDispatcher.cs) 和 [HubConnectionHandlerTests 测试](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/SignalR/test/Microsoft.AspNetCore.SignalR.Tests/HubConnectionHandlerTests.cs)。按官方状态机核对 JSON v1。主线用来补充边界，实际兼容结果分别以锁定的 .NET 11.0.1 和 JS 11.0.0 客户端判定。DO 休眠、限额与重授权是额外约束。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [HttpConnectionDispatcher.ProcessNegotiate](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/common/Http.Connections/src/Internal/HttpConnectionDispatcher.cs#L526)、[HubConnectionContext.HandshakeAsync](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/Core/src/HubConnectionContext.cs#L638) | [HubConnectionHandlerTests.HandshakeTimesOut](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/SignalR/test/Microsoft.AspNetCore.SignalR.Tests/HubConnectionHandlerTests.cs#L190)、[HandshakeFailureFromIncompatibleProtocolVersionSendsResponseWithError](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/SignalR/test/Microsoft.AspNetCore.SignalR.Tests/HubConnectionHandlerTests.cs#L634) | HubSession.ReceiveAsync 仅接收授权后建立的连接，宿主只发布 WebSockets Text，支持选择直连；握手限制为 JSON v1 | H01 仅 1 次成功回复，HandshakeTimesOut 在 15000 毫秒触发，v2 零业务调用 |
| 2 | [HandshakeProtocol.TryParseRequestMessage](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/common/SignalR.Common/src/Protocol/HandshakeProtocol.cs#L170)、[JsonHubProtocol.TryParseMessage](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/common/Protocols.Json/src/Protocol/JsonHubProtocol.cs#L89) | [HubConnectionHandlerTests.SendingHandshakeRequestAndInvocationInSamePayloadParsesHandshakeAndInvocation](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/SignalR/test/Microsoft.AspNetCore.SignalR.Tests/HubConnectionHandlerTests.cs#L418)、[ChunkedHubMessageOverTheMaxMessageSizeThrows](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/SignalR/test/Microsoft.AspNetCore.SignalR.Tests/HubConnectionHandlerTests.cs#L506) | RecordReader.cs 保留未完成的 RS 分帧，JsonHubCodec.cs 拒绝重复控制字段，先验证再交给静态 DTO 读取器 | H08 的 115 种切分均得一次调用，H02 的 32769 字节记录关闭 1009 |
| 3 | [DefaultHubDispatcher.DispatchMessageAsync](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/Core/src/Internal/DefaultHubDispatcher.cs#L206)、[ProcessInvocation](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/Core/src/Internal/DefaultHubDispatcher.cs#L334)、[ValidateInvocationMode](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/Core/src/Internal/DefaultHubDispatcher.cs#L817) | [HubConnectionHandlerTests.HubMethodDoesNotSendResultWhenInvocationIsNonBlocking](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/SignalR/test/Microsoft.AspNetCore.SignalR.Tests/HubConnectionHandlerTests.cs#L1018)、[StreamMethodWithDuplicateIdFails](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/SignalR/test/Microsoft.AspNetCore.SignalR.Tests/HubConnectionHandlerTests.cs#L3375) | HubMethods.Create 与 CallRegistry.cs 用静态方法表替代动态 Hub 激活，每次调用重新授权并独占 scope | H01 无 ID 时无 Completion，H04 错形态返回 signalr.shape，H07 第九个并发调用拒绝 |
| 4 | [DefaultHubDispatcher.StreamAsync](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/Core/src/Internal/DefaultHubDispatcher.cs#L596)、[CleanupInvocation](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/Core/src/Internal/DefaultHubDispatcher.cs#L577) | [HubConnectionHandlerTests.NonErrorCompletionSentWhenStreamCanceledFromClient](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/SignalR/test/Microsoft.AspNetCore.SignalR.Tests/HubConnectionHandlerTests.cs#L2048)、[StreamMethodThatThrowsWillCleanup](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/SignalR/test/Microsoft.AspNetCore.SignalR.Tests/HubConnectionHandlerTests.cs#L3299) | IHubExchange.YieldAsync 在发送前复查取消，以一次终态门收尾，已交给宿主的第一项不撤回 | H03 重复 type=5 后恰好 1 项、1 次无错完成和 1 次释放 |
| 5 | [DefaultHubDispatcher.ProcessStreamItem](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/Core/src/Internal/DefaultHubDispatcher.cs#L322)、[JsonHubProtocol.WriteCompletionMessage](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/common/Protocols.Json/src/Protocol/JsonHubProtocol.cs#L632) | [HubConnectionHandlerTests.UploadMultipleStreamsWithUniqueIds](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/SignalR/test/Microsoft.AspNetCore.SignalR.Tests/HubConnectionHandlerTests.cs#L3798)、[StreamUploadBufferCapacityBlocksOtherInvocations](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/SignalR/test/Microsoft.AspNetCore.SignalR.Tests/HubConnectionHandlerTests.cs#L3682) | IHubExchange.Upload 和 HubSession.InvokeClientAsync 分开登记上传与反向结果。Kx 满队列只终止所属调用，避免耽误其他控制帧 | H04 两路上传各自有序，H06 满队列报 signalr.overflow，H08 缺字段和 null 仍可区分，H13 迟到终态关闭 1002 |
| 6 | [HubConnectionContext.WriteAsync](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/Core/src/HubConnectionContext.cs#L294)、[TryWritePingAsync](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/Core/src/HubConnectionContext.cs#L541) | [HubConnectionHandlerTests.AcceptsPingMessages](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/SignalR/test/Microsoft.AspNetCore.SignalR.Tests/HubConnectionHandlerTests.cs#L2759)、[DoesNotWritePingMessagesIfSufficientOtherMessagesAreSent](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/SignalR/test/Microsoft.AspNetCore.SignalR.Tests/HubConnectionHandlerTests.cs#L2786) | HubSession.TickAsync 沿用最近写时间抑制多余 Ping。IHubOutput.SendAsync 限单 writer，休眠时停用常驻定时器 | H05 第 14 秒写后第 15 秒无 Ping，H06 超 65536 字节关闭 1013，H14 唤醒不重置时钟 |
| 7 | [DefaultHubLifetimeManager.AddToGroupAsync](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/Core/src/DefaultHubLifetimeManager.cs#L34)、[RemoveFromGroupAsync](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/Core/src/DefaultHubLifetimeManager.cs#L67)、[SendGroupAsync](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/Core/src/DefaultHubLifetimeManager.cs#L202) | [HubConnectionHandlerTests.HubsCanAddAndSendToGroup](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/SignalR/test/Microsoft.AspNetCore.SignalR.Tests/HubConnectionHandlerTests.cs#L1696)、[RemoveFromGroupWhenNotInGroupDoesNotFail](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/SignalR/test/Microsoft.AspNetCore.SignalR.Tests/HubConnectionHandlerTests.cs#L1886) | IHubDirectory.SetMembershipAsync 将成员放入带租户的目录，组播前逐项重验，禁止重连继承原组 | H07 两租户之间 0 次误投，重复移除仍成功，H15、H16 撤权或出站未登记时 0 次新写入 |
| 8 | [HubConnectionHandler.HubOnDisconnectedAsync](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/Core/src/HubConnectionHandler.cs#L423)、[SendCloseAsync](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/Core/src/HubConnectionHandler.cs#L462) | [HubConnectionHandlerTests.ConnectionLifetimeNotificationClosesConnectionWithReconnectAllowed](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/SignalR/test/Microsoft.AspNetCore.SignalR.Tests/HubConnectionHandlerTests.cs#L2369) | CfHubBridge.Save 和 Restore 只对空闲连接恢复版本化引用，失连走新连接，不能恢复正在运行的调用 | F14 唤醒后取消只交付首项，F05 撤权后 0 次调用，损坏附件强制新握手 |
| 9 | [DefaultHubDispatcher.Invoke](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/Core/src/Internal/DefaultHubDispatcher.cs#L370-L421) | [HubConnectionHandlerTests.HubMethodCanReturnValueFromTask](https://github.com/dotnet/aspnetcore/blob/115002ae995bb61bf4e25b725a6be81e88355207/src/SignalR/server/SignalR/test/Microsoft.AspNetCore.SignalR.Tests/HubConnectionHandlerTests.cs#L802-L825) | HubMethodsEmitter 将业务方法降为 HubHandler，授权验证后才解析控制器 | H17 单次有 ID 的提交只有一次 Completion，坏 DTO 零构造 |
| 10 | [ConcurrentWebSocketSessionDecorator.tryFlushMessageBuffer](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-websocket/src/main/java/org/springframework/web/socket/handler/ConcurrentWebSocketSessionDecorator.java#L146-L213) | [ConcurrentWebSocketSessionDecoratorTests.sendBufferSizeExceeded](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-websocket/src/test/java/org/springframework/web/socket/handler/ConcurrentWebSocketSessionDecoratorTests.java#L96-L118) | HubSession 写泵串行发送，超出字节预算关闭连接，不开放丢旧消息模式 | H17 写挂起后等待队列 65537 字节触发 1013 |
| 11 | [SimpMessagingTemplate 的 convertAndSendToUser](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-messaging/src/main/java/org/springframework/messaging/simp/SimpMessagingTemplate.java#L208-L231) | [SimpMessagingTemplateTests 的 convertAndSendToUserWithEncoding](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-messaging/src/test/java/org/springframework/messaging/simp/SimpMessagingTemplateTests.java#L65-L77) | `HubUsers` 以租户内的精确主体定位当前连接，用逐连接授权代替拼路径。 | H18 同一主体的多连接分别裁定，异租户和离线连接零发送。 |

第 1、2 步并行核对升级与记录边界，合并后启动第 3 步。第 4、5、6、7 步共享一份受控时钟与目录双桩并行实施。第 8 步须重放 H01–H16 和 E03。附件兼容回退时停用休眠，现有连接要求重新握手，禁用故障快照。若是协议编码错误，回退整套 Hub 包及适配器，不增加私有帧或重发未确认调用。

第 9 至 10 步在基础合同冻结后并行准备夹具，集成后复跑本页业务切片，任何权限、兼容或释放断言失败均阻止该入口发布。

第 11 步依赖出站写泵及准入。优先以常驻连接验证，缺少唤醒出口时仅关闭主动推送。
