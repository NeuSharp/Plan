# Kx.AI.Mcp · 独立实施与 TestSpec

输入为同版本 Design 的 `docs/framework/mcp.md`，以及 AI 的 ToolContract、IToolCatalog、ToolDispatchException、ToolDispatcher 和 Core 的 KxContext、IClock。只等这两份公开契约。M1 到 M3 不等模型、审批或持久执行。F38 再装入 HA-18 的审批桥。AI-05 的 SDK、版本与错误向量全部在这里执行，原编号保留为 AI 侧对照。以下均为实施要求。

## M1 · 只装工具目录的消费者

- `src/Kx.AI.Mcp/Kx.AI.Mcp.csproj` 直接引用 AI、Core，精确锁 ModelContextProtocol.Core 2.5.0。`tests/Kx.AI.Mcp.Tests/` 建 `Fixtures/`、`CatalogTests.cs`、`WireTests.cs`，另建 `tests/consumers/Kx.AI.Mcp.cs` 验证无模型独立调用。本阶段只固定签名和手写输入输出。MCP 不参与默认安装或生产服务注册。
- MC01 抄入 Design 的 sum 样本，原始记录固定 `o1/c7/X=2/Y=3`。受控 HttpMessageHandler 仅接收 fixture.invalid 的 POST，不出网。把请求 id 原样写入 JSON-RPC 2.0 回复。发现返回 `{"supportedVersions":["2026-07-28"],"capabilities":{"tools":{}},"ttlMs":0}`。首列返回 sum 与 nextCursor=p2，次列返回 extras 且无下一页。终态 `{"resultType":"complete","content":[],"structuredContent":{"Total":5}}`。检查 discover/list/call/policy 为 1/2/1/1，结果 Id、Name 和值精确相同。将 Y 改为 string 或次页重名，call、policy 均为 0。改变 schema 对象键顺序仍通过，互换 required 数组次序拒绝。清空构造时的 allowed 后结果不变。只把 extras 提交给目录即 ai.denied 且网络为 0。
- 负例先行。直接 InvokeAsync 与经 Dispatcher 两种路径都验证伪造声明、错误调用类型、同名异模式、参数溢出、未授权身份和已取消。禁止策略执行两次，禁止以 operationId 代替 call.Id。改用未受约束的 McpClient 构造必须编译失败。

## M2 · 分别实现协议与目录

1. `McpToolCatalog.cs` 按公开契约实现冻结、身份、ToolContract.Bind、一次策略与 ToolContract.Result。`ToolDiscovery.cs` 只做显式选版和逐页比对。MC03 手动构造 16 页各 16 项恰好通过，次页重名、空游标、p1→p2→p1、缺目标、未知约束、257 项、第 16 页仍有下一页分别拒绝，最后一例第 17 次 list 为零。首列后撤权不得调用。两个租户同名工具的 URI 和响应分别记录，切换身份重用同一实例时零发现。
2. `SingleSendHandler.cs` 在 SDK 外发门上按 Design 逐次授权。`RpcEnvelope.cs` 做长度、UTF-8、SSE、重复键、版本、id 与 resultType 检查及有限缓冲。MC02 把首个 call 回复改为 `{"resultType":"input_required","requestState":"step2"}`，仅第二次才返回成功。断言记录 ai.input_required，call 恰一次，未发送 step2。再换成仅含 inputRequests、两项都有、仅声明 input_required 三例均无续问。isError 为 true 拒绝，唯一文本“好”得到 `{"text":"好"}`，混合 structuredContent 和文本、空内容、多块、非对象、未知 resultType、重复对象键各报 ai.protocol，零重试。
3. `McpExchange.cs` 负责每次独立创建和逆序释放，禁用 SDK 回调、重连、自动探测和独立 GET。MC04 在 discover 前取消、list 后截止、策略通过但发送前撤销、call 已发送后断开、call 已发送后截止分别验证未发和未知的界线。取消前 0 次 call，已发时 1 次，绝无换端点或隐式恢复。去掉首个 input_required 拦截仍须由单发许可阻止第二次下发。再直接让处理器模拟越序、重入、重定向与请求方法变化，不得触及宿主 invoker。失败后新建独立请求，只有另一个已批准的操作可以重新发现。核对原操作只读外部凭据，不能通过重发探测。

4. MC04 用同一 Uncertain 定义、两组独立批准运行，次页重名与 call 后混合内容都应抛 ToolDispatchException(ai.protocol)，CallStarted 依次 false、true，工具调用 0、1，后者进入核对。只按码判断应被检出。再并发领取同一 o1，仅一次发现。call 后断线，重建目录和进程再交 o1，新增发现、列页和调用全 0。领取后未登记回执即崩溃同样不重入。只在独立证明核清并另批 o2 后新增一次发现。

### 已复现实验及反向对照

2026-12-24 本地 macOS，SDK 11.0.101、net11.0、ModelContextProtocol.Core 2.5.0、Microsoft.Extensions.AI.Abstractions 11.1.0。以 HttpClientTransport 和受控 HttpMessageHandler 做进程内隔离实验。固定 StreamableHttp、2026-07-28、MaxReconnectionAttempts=0、EnableStandaloneGetStream=false，依次 discover、单页 list、使用 CallToolRequestParams 调 sum。首次返回 MC02 的 requestState，第二次只回 complete 和单文本。裸 SDK 记录 2 次 tools/call，第二次携带 step2 并返回成功。处理器在把首个 input_required 交给 SDK 前置拒绝标志并抛 HttpRequestException 后，仅见 1 次调用。此结果验证截断位置和原始 SDK 行为，未运行拟议 Kx 桥、真实网络、NetWasm 或 AOT。将裸 SDK 对照独立放入 `SdkContinuationTests.cs`，升级依赖时如行为改变须重审并保留单发断言。

同日追加双页对照。相同 SDK 及处理器，按 MC01 输入 sum(2,3)，测试端手工检查次页重名与混合回复，均判 ai.protocol。实际 discover/list/call 依次为 1/2/0 与 1/2/1。call 处理器抛 HttpRequestException 时为 1/2/1，完整对照为 1/2/1 且 Total=5。由处理器记录发送边界，SDK 不替宿主维护跨进程状态。

## M3 · 联调、协议降级与恢复

- MC05 覆盖 2025-11-25 单版本、无 tools、发现超时、错误版本头、重复响应 id、额外帧、客户端能力缺失、HTTP 302，各自断言无 initialize、GET 或 tools/call。逐条检查三项元数据与版本头。application/json、单事件 SSE 各走一次，逐字节切开 UTF-8，多事件、缺终止、带 retry、1 MiB+1 字节响应、累计发现与分页超过 4 MiB 拒绝。用计数器确认每响应释放恰一次且宿主 invoker 释放零次。只留 method、去敏 id、版本、能力位、数量和最终码。

## 独立联合门 · F38 与 E20

F38 在本域、AI 与 Harness 的 M3 全部通过后执行。E20 须等 F38、F21 均完成。只给本域 M3 依赖时 MC05 应可独立通过，两个联合门均保持待验。

- E20 另接 F21 的记录导出器，在 X、调用键和远端异常中分别埋入不同哨兵，核对三种 E20 失败分支。只保留 operation、outcome 和已登记错误码，不得将协议正文、调用键、参数、审批决定或 requestState 写入诊断。恢复旧回执并重新授权后，新的操作只成功一次。
- F38 先以 AI-03 的静态定义和 AI-05 的替身测同一分派门，再换 MC01 真 SDK。HA-18 用持久桥 RunGrant、IRunGrants、IntentGuard 和主包冻结的 IntentValidator 实例，装配审批桥、同版作业状态、对象与受信分区。审批人在重启后从 ListPendingAsync 获取键和版本，以 DecideAsync 批准。沿用 MC01 参数，Mode 改成 Uncertain，宿主将单发登记接在目录外。禁止恒真 Guard。批准后撤回权限或远端 schema 改变，调用为零。已发送后丢回执重启，原操作进入核对，工具只收到一次。反向变异为见首页同名即执行，次页重名仍执行须检出。AI-08 同步验证未装目录时模型、检索和普通助手发布产物不含 MCP。

## M4 · 发布条件

在 ai starter 上显式增加该包并运行 app 和 ai 切片，使用 Scoped 工厂和同一脚本。M 和 A 分别跑 net10.0、net11.0 的托管消费者与 linux-x64 NativeAOT 的实际 SDK 程序，保存依赖锁、警告、许可、去敏协议、计数、取消后读取和释放次数。A 必须从发布物启动。不开外网，不能用模拟 SDK 代替。当前 NetWasm 组合单独检验同一行为、受控传输与裁剪能力，缺证只关闭该组合。用 `python3 eng/ci/schedule.py --module mcp` 检查文档路由，与上述产品证据分别归档。

## 上游行为与实施映射

主参照为 [MCP C# SDK v2.5.0](https://github.com/modelcontextprotocol/csharp-sdk/tree/4e4544d127659e0966aeaa404c12932cc0e1572f)。按以下行号核对实际依赖版本，再写独立消费者和反例。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
|---|---|---|---|---|
| 1 | [探测和固定版本](https://github.com/modelcontextprotocol/csharp-sdk/blob/4e4544d127659e0966aeaa404c12932cc0e1572f/src/ModelContextProtocol.Core/Client/McpClientImpl.cs#L299-L359) | [显式固定版本拒绝降级](https://github.com/modelcontextprotocol/csharp-sdk/blob/4e4544d127659e0966aeaa404c12932cc0e1572f/tests/ModelContextProtocol.Tests/Client/July2026ProtocolFallbackTests.cs#L81-L97) | McpExchange 显式 pin 并检查能力。 | MC05 旧版无 initialize。 |
| 2 | [逐请求元数据](https://github.com/modelcontextprotocol/csharp-sdk/blob/4e4544d127659e0966aeaa404c12932cc0e1572f/src/ModelContextProtocol.Core/Client/McpClientImpl.cs#L779-L798) | [三项必需字段](https://github.com/modelcontextprotocol/csharp-sdk/blob/4e4544d127659e0966aeaa404c12932cc0e1572f/tests/ModelContextProtocol.Tests/Client/July2026ProtocolListMetaEmissionTests.cs#L166-L176) | SingleSendHandler 核验每笔 POST。 | MC05 缺一项即拒绝下发。 |
| 3 | [原始分页重载](https://github.com/modelcontextprotocol/csharp-sdk/blob/4e4544d127659e0966aeaa404c12932cc0e1572f/src/ModelContextProtocol.Core/Client/McpClient.Methods.cs#L248-L265) | [显式 ListToolsRequestParams](https://github.com/modelcontextprotocol/csharp-sdk/blob/4e4544d127659e0966aeaa404c12932cc0e1572f/tests/ModelContextProtocol.Tests/Client/McpClientTests.cs#L717-L726) | ToolDiscovery 遍历完整目录并计数。 | MC03 仅首页命中仍核对余页。 |
| 4 | [原始调用](https://github.com/modelcontextprotocol/csharp-sdk/blob/4e4544d127659e0966aeaa404c12932cc0e1572f/src/ModelContextProtocol.Core/Client/McpClient.Methods.cs#L1040-L1051) | [显式 CallToolRequestParams](https://github.com/modelcontextprotocol/csharp-sdk/blob/4e4544d127659e0966aeaa404c12932cc0e1572f/tests/ModelContextProtocol.Tests/Client/McpClientTests.cs#L738-L755) | McpToolCatalog 只提交规范参数。 | MC01 一次调用且 Id 不改变。 |
| 5 | [input_required 续问循环](https://github.com/modelcontextprotocol/csharp-sdk/blob/4e4544d127659e0966aeaa404c12932cc0e1572f/src/ModelContextProtocol.Core/Client/McpClientImpl.cs#L704-L771) | [requestState 重试](https://github.com/modelcontextprotocol/csharp-sdk/blob/4e4544d127659e0966aeaa404c12932cc0e1572f/tests/ModelContextProtocol.Tests/Client/MrtrIntegrationTests.cs#L402-L420) | RpcEnvelope 在送回 SDK 前停止，禁止自动补充输入。 | MC02 只出现一次调用，MC04 复查单发许可。 |
