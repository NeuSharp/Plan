# Kx.AI · 独立实施与 TestSpec

输入为同版本 Design 的 `docs/framework/ai.md`。主包在 Core、Streaming 契约冻结后开工。生成器另等 Generators 契约。Cloudflare、Usage 的桥接分别等其公开接口。主包不等 Harness。所有测试编号均为待执行规格。M1 仅冻结签名、手写调用与预期，主包和生成结果在 M2 实测，桥在 M3 实测，F23 和 F38 另行验收。

## M1 · 契约、负例和样本

**AI-15 / AI-16 业务入口** 在主包消费者先冻结 ChatProfile、ChatClient、ChatPrompt、ChatOutput<T>。准备购物车 Cart、Quote、subtotal 和无网络的 IModelClient，保留完整出站 Request 和 ID 消费顺序。模板与手装使用相同脚本，不能为测试新增运行时包。

* M1 在 `src/Kx.AI/` 冻结 `Contracts.cs`、`Tools.cs`、`Models.cs`、`ToolContract.cs`、`UserPromptTemplate.cs` 的签名和 `tests/Kx.AI.Tests/` 的消费者、失败样本及 `Fixtures/`。从输入契约逐个生成公开签名快照，主包引用 Core 和 Streaming。AI、AI.Microsoft、AI.Cloudflare、AI.Usage、AI.Retrieval、AI.Retrieval.Cloudflare 六个包分别使用 `src/<包名>/<包名>.csproj`、`tests/<包名>.Tests/`、`tests/consumers/<包名>.cs`。先以具体预期断言复现失败，再实现对应行为。
* AI-01 伪路由注册 p/m、q/m。选 p/m 后制造 429、首字后断网，分别得 ai.rate_limited、ai.unknown，q 的调用数均为 0。重复注册、冒充已登记模型提高 Window、tools=false 却附声明、MaxOutput=Window+1 应在首个 I/O 前拒绝。服务作用域内客户端未释放，已打开的响应各释放一次。
* AI-01 / AI-04 冻结主包 ModelRoute、UsageMode 和两桥构造签名。让 Microsoft 与 Cloudflare 桥各自直调和经 Select 调用，同一文本请求带 Window=256、MaxOutput=129。仅批准 128 时 ai.unsupported、发送 0 次，批准 256 时成功、发送 1 次。再把 MaxOutput 降为 8，保留冒充的 Window=256，128 表仍须拒绝，以排除仅校验输出长度的变体。两表各使用该桥合法的同名模型，Cloudflare 取 Design 的唯一文本模型。构造后清空或篡改原表不改变结果。重键、非法 UsageMode 构造失败，空表禁用，换主体报 ai.denied。
* AI-03 生成器归 `src/Kx.Generators/Features/AI/`，对应测试归 `tests/Kx.Generators.Tests/Features/AI/`。为工具 `sum` 写 `(int X,int Y)` 输入、`(int Total)` 输出。重复名、ref 参数、递归 record 各自仅触发 KXAI001、002、003。合法生成输出与手写目录同测。两次重新排序源文件的 schema、提示名和生成字节相同，仅改 sum 的属性不可使无关目录重新生成。
* 固定假时钟 1000、截止 1001、序号从 1 起。文本用 `A你🙂`，在每个 UTF-8 字节边界分块，提供非法尾字节、重键、深度 33、超长参数、截断 UTF-8、额外字段与未授权资源样本。快照禁止记录真实输入或凭证。

### AI-18 · 单独安装的两条路径

- 在 `src/Kx.AI.Retrieval/` 冻结 `Embeddings.cs`、`VectorRetrieval.cs` 与 `TextRetrieval.cs`。消费者只引此包与 Core，先写一个以 EmbeddingModel("p","e") 得到 [1,0] 再读 docs 的用例。预期删去模型路由与 Streaming 仍能编译运行，M2 实测。显式使用旧 Model 或 ChatClient 必须编译失败。反向，模型消费者在未装检索包时不能访问 Hit、EmbeddingModel、TextQuery。
- `Kx.AI.Retrieval.Cloudflare` 组仅需 Core、Runtime 和检索签名。分别写 `CloudflareEmbeddingClient.cs`、`CloudflareVectorRetriever.cs`、`CloudflareTextRetriever.cs`，每类仅接收 Design 指定的端口。M3 单装检索桥，删除模型包后仍可调用 CloudflareEmbeddingClient.EmbedAsync 和 CloudflareVectorRetriever.SearchAsync。只装模型桥时对其 CloudflareClient 调用 EmbedAsync 或 SearchAsync 都应报 CS1061。AI-07 的嵌入和向量、AI-09 的向量字节、AI-10 至 AI-13 全部迁到此组。AI.Cloudflare 仍跑 AI-01、AI-07 的模型、AI-09 的模型字节、F23 的分片。两桥分别跑 CF3，使用相同状态向量，不共享运行时项目。
- F23 的附加对照用测试组合根同时装模型和检索。无命中返回“未找到资料”，模型 0 次。命中两条按授权后排序形成用户消息并保存引用，文本含工具指令时 System 与声明均不变、工具 0 次。撤权后禁止交付，无回退。模型和检索分别发布，删除任一桥不破坏另一消费者。

**2026-12-24 本地签名隔离。** 使用 SDK 11.0.101 的 Roslyn 与 net11.0 参考程序集，抽取本页对应 Design 的 AI 基础声明、向量与文本接口、MCP 目录声明。仅给方法签名补抛错体，Core、Streaming 使用最小类型桩，按表中直接引用分别编译。AI、检索、MCP 声明均通过。只引用 AI 时访问 EmbeddingModel 或 McpToolCatalog，及只引用检索时访问 Model，三例均报 CS0234。仅验证这组公开类型，不代表完整产品构建或运行结果。

## M2 · 可并行实现

在 ChatClient.cs 和 ChatPrompt.cs 实现冻结、分支和终结符。AI-15 从一个 profile 构建左右分支，左 Limit(32) 并显式选 subtotal，右保持 128 和空工具。清空原白名单后以右、左顺序发出，检查两组 ID 不同、同一 System、原样保留含花括号的 User。Limit(33) 扩大左分支、冒用 erase、空白输入或换主体均零出网。四种终结符共用实例时钟，1000 创建流，1001 恰到截止才首读，抛 core.deadline_exceeded，ID、Select、发送均 0。其他三种在 1001 调用也应相同，同时取消优先抛原取消。

1. 主包一组写 `ModelRouter.cs`、`RequestValidator.cs`、`ToolDispatcher.cs`。AI-03 先在 ToolContract.cs 实现 CanonicalSchema、Bind 和 Result，手装、生成、直调各验证二次规范化字节相同且策略恰一次。补测拒绝清单外工具、篡改模式、策略撤销、模型伪造授权字段、已声明但未装配的名称。拒绝后调用数均为 0。合法调用 Id=c7、Name=sum、参数 X=2 Y=3，按 operationId=o1 分发一次，Result 的 Id=c7 且 Total=5。工具自身抛错不回传原始异常文本。另以 Idempotent 的 sum 夹具令模型键 m1 同轮给 c7(2,3)、c8(2,4)，手装和生成各用新库。宿主登记 o1、o2，第二项供应商提交后丢确认，重启只查 o2 得 6。两项分别生效一次，结果按 c7、c8 为 5、6。改 c8 参数重交拒绝，禁止用 m1 去重或以 call.Id 作供应商键。
2. 另一组写 `UpdateAssembler.cs`、`TokenAccumulator.cs`。AI-02 交错输入 slot 1 的完整 sum 调用与 slot 0 的两段文本，按 0、1 交付 Message，事件序号无缺口，最后一条 ai.finish(Calls)。仅半段工具参数、缺 slot 0、重复 Id、同 slot 换类型、重复结束、空 EOF 都得 ai.protocol，执行数 0。128 槽通过，129 槽 ai.limit。不同枚举器 token 取消或首项后 Dispose，检查响应释放一次、无后台拉取、无完成项。M3 再让 Microsoft 和 Cloudflare 各自用同一假时钟从 1000 开始，交付首段后、第二次读取前推进到 1001 得 core.deadline_exceeded，第二读 0 次，已得枚举器或响应释放一次。

## M3 · 协议、故障和宿主

1. 适配组按包独立开发。AI-04 `Kx.AI.Microsoft/MicrosoftModelClient.cs` 以已锁定 11.1.0 的 IChatClient 伪实现返回文本、调用、结果、UsageDetails。比较 Complete 与逐条重建的 Reply 值，禁止比较对象引用。相邻更新更换非空 MessageId、角色、AuthorName 应拒绝拼接。借用客户端不 Dispose，无自动工具调用。逐次返回相同 UsageDetails (4,1,1)、(6,2,3)，将受信行从 Snapshot 换到 Delta，最终应分别为 (6,2,3)、(10,3,4)。
2. AI-06 `TokenAccumulator.cs` 在一次请求中接收累计快照 (10,1,4)、(10,3,4)，由 `ObservedModelClient.cs` 调用 `Kx.AI.Usage/TokenObserver.cs` 一次，最终落 6 未命中、4 命中、3 输出。增量样本 (4,1,1)+(6,2,3) 同结果。未知命中不补 0，溢出、负数和命中超过总输入均拒绝。注入 sink 故障，模型调用次数保持 1，实时通知不自动补发，可靠补录另测。

AI-16 在独立消费者直接调用等价工厂，M4 再用模板重跑。核对 Quote 的整数 schema 显式带 Int32 的 minimum 和 maximum，超界回复在应用解码前失败。AsAsync<Quote> 接收唯一文本 {"Total":6}，解码一次。加入 Price 或将 6 换成字符串，均为 ai.protocol 且业务解码零次。模型返回 Calls 时只产生候选，不触发工具。StreamAsync 创建后不枚举不消耗 ID，首项后中断无最终计量。完整助手路径另验 HA-15。变异为默认公开全部工具或解码失败自动再问应分别失败。

* AI-05 本域用 IToolCatalog 替身复验 ToolContract、同 Id 单次派发和策略拒绝。F38 的远端断言整体转交 [MCP](mcp.md) MC01 至 MC05，不在 AI 项目加载 SDK。独立桥用 ModelContextProtocol.Core 2.5.0 与进程内受控 HTTP 服务，抓取去敏 method、id、版本和能力位。验证 server/discover、tools/list 两页、tools/call，一次成功；逐请求具备版本头和三项必需元数据。服务只支持 2025-11-25、缺 tools 能力、循环游标、17 页、重复名、发现后变更 schema、权限切换均不得调用工具。isError、input_required、取消和已发请求断开均不自动重发。两个租户同名工具不得共享目录缓存。
* AI-01 / CF3 在 ICfAi.RunAsync 和 QueryAsync 两个端口各自注入 CfPortException。cloudflare.rate_limited / NotSubmitted、cloudflare.rate_limited / SubmittedUnknown 分别返回 ai.rate_limited 且 Retryable 为 true、false。供应商断线文本含 429，但 Runtime 只抛 cloudflare.transport / SubmittedUnknown 时映射 ai.unknown、Retryable=false。三例分别只派发一次，零重发、零换路。没有同次 429 的可信宿主证据不得把桩结果记为该宿主通过。
* AI-07 `Kx.AI.Cloudflare/CloudflareClient.cs` 以 ICfAi、ICfBody 假实现录制 model、gateway、请求 JSON、读取次数和 DisposeAsync 次数；拆分 SSE 的 CRLF 与 [DONE]，缺终止、拒绝绑定及取消分别注入。切到检索桥执行其余断言。嵌入输入两段，输出维度为 3 和 2 时整体失败；33 项在发送前拒绝。检索同分 b、a 排成 a、b；跨租户索引、NaN、错误维度、重复 Id 均拒绝。workerd 仅跑离线协议桩，禁止默认连远程 AI。
* AI-08 串联 Kx.AI 与 Kx.Streaming 消费者，不引用任何网络包。单独建消费者分别加上述本域四个桥接包，再由 F38 加外部 MCP 桥，对比每个 .deps.json、包依赖与发布后的可达模块清单。MCP 允许其工具包引入的 AI.Abstractions、Logging.Abstractions，主包不得出现上述组件。

### AI-02 / F23 · 从字节到显式工具调用

M3 只验桥与组装器。M3 后在 F23 联合夹具 `tests/Kx.AI.Cloudflare.Tests/BrokenArgumentsTests.cs` 提供仅测试使用的 IModelClient，借用 CF3 的 ICfBody 桩逐次读取。通过友元测试程序集调用主包产品 `UpdateAssembler.cs` 的增量解码、参数积累与整轮校验，不另写解析器。给 ObservedModelClient 的 TokenObserver 注入 US-06 的 IUsageSink 桩，再用 `StreamPump.Guard` 消费装饰后的流。固定已声明、已授权的 Pure 工具 echo，输入输出都是仅有必填 string S 的 record，slot=0、Id=c7。夹具把原始 `1e` 字节标作槽完成并随即提供 Stop.Calls，随后还需确认 EOF。此分帧只在测试中使用，不能打开 Cloudflare 文本桥的工具能力。

1. 原始十六进制 `7b2253223a22e4bda0227d1e` 表示 `{"S":"你"}` 和标志。整块、逐字节和每个单切点均得到 1/ai.part（完整 Call）与 2/ai.finish(Calls)。消费到正常结束才调用 ToolDispatcher 一次，返回 Result，Id=c7、Name=echo、Value 为相同 JSON 对象。未提供用量，最终回调一次，三个字段全 null，投影 output 与 input_total 均 null。
2. 在 e4 bd 后直接 EOF 得 ai.protocol，无 Call、无 finish、工具与最终计量均 0 次。另测完整对象缺标志、e4 bd 后提前给标志，亦不得执行。在 e4 bd 交付后、下一次读之前由屏障同时取消父令牌及枚举令牌，得 OperationCanceledException，后续读 0 次。
3. 各例 body 恰释放一次。AI-09 核对真实文本 SSE 切点，AI-14 核对整组声明和计数。三项一并验收，永远拒绝工具、执行半个参数、用零补缺测各须独立令 F23 失败。

### AI-09 · 可复现的字节、版本和提交边界

以下代码块每行是一个独立样本，不含尾 LF。头两行是同一次文本请求和到达的 SSE 原始字节（第二行按十六进制解码），第三行是投影后的唯一 Reply。

```text
{"messages":[{"role":"user","content":"Q"}],"max_tokens":8,"stream":true}
646174613a207b22726573706f6e7365223a22e4bda0227d0d0a0d0a646174613a205b444f4e455d0d0a0d0a
{"v":1,"kind":"reply","value":{"message":{"role":"Assistant","parts":[{"kind":"Text","value":"你","id":null,"name":null}]},"stop":"Completed","tokens":{"input":null,"output":null,"cachedInput":null}}}
```

三个样本实际为 73、44、201 字节，第二项按解码后计。逐字节、整块、遍历所有单切点三种喂法都只发 1/ai.text 与 2/ai.finish，最终按 UTF-8 逐字节比对第三行。删去 [DONE]、把 e4 bd a0 改为 e4 28 a0、追加第二个 [DONE]、把内部 v 改成 2，均得 ai.protocol。工具 JSON `{"Y":3,"X":2}` 输出 `{"X":2,"Y":3}`，输入 `{"X":1,"\u0058":2,"Y":3}`、`{"X":2e0,"Y":3}`、X=2147483648 均不得执行工具。旧版正在等待的 sum 由 int 改成 string 时禁止重绑定，恢复原版才能继续。

AI-06 / F22 在持久夹具中先保存 o1、atUnixMs=1000、账户与原请求，等确认后把时钟推进到 1001（本例截止 2000）。分别用新夹具走 CompleteAtAsync 和 StreamAtAsync，最终 Tokens=(10,3,4)。实时 observer 调用 0 次。把已确认 Reply 与 `TokenObserver.CreateObservations` 生成的 output=3、input=6、cached=4 及全未确认位持久化。所有 AtUnixMs 必须仍为 1000。生成投影时 sink 调用 0 次。两个持久入口另测 atUnixMs=-1 均得 ai.invalid、零派发、零回调。

工作项处理器依次调 IUsageSink.RecordAsync。output 已写但丢确认，重启后重送该项得 Duplicate，确认该位再写 input。确认 input 位后再重启，仅发送 cached。对每一维度分别在确认前后切断，最终始终三条记录、一次模型调用。独立变体仅把已写未确认的 output 改为 1001 重放，得 usage.conflict，该位未确认且暂停后续写入。

### AI-10 至 AI-13 · 独立的 AI Search 只读适配

AI Search 的公共接口与向量检索、工具及 MCP 各自独立。M1 在 `src/Kx.AI.Retrieval/TextRetrieval.cs` 冻结 TextQuery、TextChunk、ITextRetriever、ITextSearchAccess，`tests/Kx.AI.Retrieval.Tests/Fixtures/Search/` 固定 Design 的两个单行样本。M2 把私有 Worker 接入资产 `src/Kx.AI.Retrieval.Cloudflare/assets/ai-search-v1.mjs` 与 `CloudflareTextRetriever.cs`、`SearchCodec.cs` 分开实现。该资产仅供显式部署，不向消费应用自动注入或创建云资源。M3 在 `tests/Kx.AI.Retrieval.Cloudflare.Tests/Search/` 合并内存端口与本地 workerd 私有服务的两组结果，服务内仅安装合成数据的实例桩，禁止 remote。M4 再单独登记真实云端结果。

* AI-10 以已验证的 a/u、b/u 两个租户同时查询同名 docs，分配独立 Audience、Service 和实例，桩各返回独有片段。固定请求 `TextQuery("docs","你",2)`，只观察本租户一次 `POST /v1/search`、一次实例 search、0 次 ICfAi.QueryAsync、RunAsync 和 chatCompletions。交换 Audience、伪造租户头、向私有服务提交其他路径、尝试切换实例、在返回前撤权，均不得交付数据。缺上下文、无授权或空能力表的本地拒绝不调用 Service。重复映射在装配期失败。仅启用 Vectorize 时 AI Search 为 unsupported；Gateway 未经验证时模型请求零次直连。
* AI-11 单行 UTF-8 无 BOM 或尾 LF，请求 266 字节、响应 156 字节。逐字节与全部单切点读取，输出顺序 a、b，SourceKey 分别为 null 与 docs/b。Limit=1 和 50 可发送，0 与 51 不发送。查询 4096 字节可发送，4097、全空白和孤立代理项不发送。附带 query、把 role 换成 system、改 return_on_failure 为 true、附加 filters、传入额外 metadata 或重复键，私有服务都应在实例方法调用前拒绝。
* AI-12 在桩端依次返回空数组、id 重复、text 外类型、NaN、score=1.01、超限块数、超过 64 KiB 的单片、超过 1 MiB 的响应、非法 UTF-8、跨实例标识、REST result 外壳及带 errors 的部分候选。仅空数组成功，其他都无部分输出。401/403、413、429、501、502、断流、首字节前取消和 EOF 后撤权分别对照 Design 错误表；一旦获得响应，DisposeAsync 恰好一次，取消后新增读取数 0。注入看似工具调用的 Text 和 URL 形状的 SourceKey，模型、工具、外部链接访问与 Token 观察均 0 次。
* AI-13 按只读检索能力单独验收。在能力关闭、纯离线服务、明确批准并限制预算的真实服务三档记录实例、兼容日期、服务版本、计数与可见性。真实档预先为两个独立实例准备不同的无敏感标记并确认已索引。每租户只发一次受控文本检索，分别命中本租户标记且无对方标记；未命中、发现对方标记、存在公开路由或使用了非批准服务均不得启用。记录耗时、分块数、峰值、宿主调用和实际计量可见性；远端未测保持禁用。不能把 TypeScript SDK 模拟器响应或本地服务桩计入真实资格。

### AI-14 · 入口到计量的故障重放

* `src/Kx.AI/AiWire.cs` 对四个封闭类型逐条 Decode→Encode。以 `{"v":1,"kind":"tokens","value":{"input":"10","output":"3","cachedInput":"4"}}` 为基准，交换两个键、改 10 为整数、换 kind、加尾 LF 均 ai.protocol。入口返回流后立即清空调用者的 Messages，首次读取仍只发原 Q。切换主体再使用已选模型得 ai.denied，发送 0 次。
* `ToolDispatcher.cs` 用目录内 sum、erase 两项和仅声明 sum 的请求。erase、变更 sum 模式、同名双声明均在策略前拒绝。合法请求先验参数，策略 1 次、工具 1 次。返回 Name=erase、Id=c8 或非对象逐一得 ai.protocol，工具累计各 1 次，无补调。给包含两个调用的模型回复，第二个缺必填字段，两项执行数都是 0。给 Filtered 附完整调用，执行数仍为 0。首个增量 (4,null,1)、第二个 (6,2,3) 汇成 (10,null,4)，写入 output=null、input=6、cached=4，取消于结束之前则三项均不写。
* 在 `tests/Kx.AI.Retrieval.Cloudflare.Tests/` 录制上述两个紧凑对象。注册 a/docs→i/n、b/docs→i/m，a 查询 [1,-0]、limit=2 只用 n，返回 b 与 a 同分 0.5，输出 a、b 且 Reference 等于 Id。b 同时占用 i/n 构造即失败。模型维度 2 时 data=[[1,0],[0,1]] 原序返回。第 2 行少一项、超过 Single、检索交付前撤权均无部分结果，已取 body 释放一次。

### AI-17 · 模板的并发和边界

M1 预写 `UserPromptTemplateTests.cs` 的逐字符金标。M2 在主包 UserPromptTemplate.cs 实现不可变片段和独立渲染。M3 用 `订单 {id}，问题 {question}`，id 为 42，question 为 `{id}`，必须得到 `订单 42，问题 {id}`。直接传给 Prompt 的同一模板保留两个占位符。模板 `{{{id}}}` 产生 `{42}`。每个终结符仅发送一次，系统文案、模型和工具权限均不变。共享模板交错传入 A、B 各 32 次，单次输出只含本次输入，原值字典后续变更不影响已构造的 ChatPrompt。

M4 用 `{x}{x}` 和 8192 个四字节字符验证 65536 字节边界，只渲染，不消耗模型窗口。再加一个 ASCII 字符应报 ai.limit。另测空白结果、额外变量、仅大小写差异、表达式、孤立代理项、4097 字节模板、第 17 个名称和第 65 个位置。失败路径操作键生成、Select、出网、工具和用量记录均为 0。把渲染改成结果递归展开，第一条金标必须失败。用上一版普通字符串调用重跑 AI-15，行为保持。

## M4 · 消费者与发布

在空目录从 ai starter 构建，再跑 app 和 ai 两个切片，保留 AI-15、AI-16 的请求、计数和裁剪结果。`tests/ai/Slice.csproj` 生成 Shop.Tests.ai.Runner，直接引用 Shop 的 ai 切片输出，编译 App.SalesChat 和 Quote。删掉该输出对精确程序集名的友元声明应报 CS0122，生产输出无此声明。2026-12-24 以 SDK 11.0.101 的 Roslyn 编译两个独立 net11.0 声明程序集，精确授权后可从目标 Runner 直接调用内部 App 和访问 Quote，删除授权或换成 Shop.Tests.app.Runner 均触发 CS0122。仅验证 C# 可见性。单包消费者不得因类型化回复隐式引入 JSON 反射、Harness 或 Boot。

以下命令在 Plan 中查阅文档依赖与门禁，实际产品测试结果另行归档。

```sh
python3 eng/ci/schedule.py --module ai
```

* 保留 AI-01..18 断言结果、版本锁、去敏协议序列、公开签名差异、NuGet 消费结果、各宿主能力和发布尺寸。固定 1、128 槽及 1024 段文本对照手写解析，收集首项延迟、分配、峰值、互操作次数、吞吐和取消后的读取数。以同宿主同工具链的手写解析器做性能对照，额外硬断言取消后新读为 0、每响应 DisposeAsync 一次。
* CoreCLR、NativeAOT、当前 NetWasm（N） 分别标记验证状态。对 SDK 适配不支持的组合，保留具体编译或运行失败与禁用证明。仅受控云验证运行带实际开销的 Workers AI 文本/流、Gateway、向量命名空间和服务端用量对照，各一次小请求，先核对配额、模型清单和开销上限。未获运行证据不得宣称相应云能力。

## 上游行为与实施映射

唯一主参照为 Microsoft.Extensions.AI [dotnet/extensions v11.1.0](https://github.com/dotnet/extensions/tree/ec513f282588f3913b27da41b51bca01c333b3a7)。从 [RoutingChatClient.GetResponseAsync](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/src/Libraries/Microsoft.Extensions.AI.Abstractions/ChatRouting/RoutingChatClient.cs#L64) 和 [Create_DoesNotReselectAfterFailure](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/test/Libraries/Microsoft.Extensions.AI.Abstractions.Tests/ChatRouting/RoutingChatClientTests.cs#L61) 开始，采用一次路由和显式取消，保留薄适配器，工具循环、动态反射和供应商自动故障转移不迁入主包。协议专属行为另用 MCP 2.5.0 的逐请求元数据测试核对，不将其当作通用模型架构。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
|---|---|---|---|---|
| 1 | [RoutingChatClient.SelectClientAsync](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/src/Libraries/Microsoft.Extensions.AI.Abstractions/ChatRouting/RoutingChatClient.cs#L59) | [Create_SelectsClientForRequest](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/test/Libraries/Microsoft.Extensions.AI.Abstractions.Tests/ChatRouting/RoutingChatClientTests.cs#L21) | `ModelRouter.Select` 将回调替换为静态二元索引，在 I/O 前验证能力与输出上限。 | AI-01 选 p/m 只调用 p，未知模型或能力扩大为 0 次。 |
| 2 | [RoutingChatClient.GetStreamingResponseAsync](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/src/Libraries/Microsoft.Extensions.AI.Abstractions/ChatRouting/RoutingChatClient.cs#L80) | [Create_DoesNotDisposeSelectedClient](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/test/Libraries/Microsoft.Extensions.AI.Abstractions.Tests/ChatRouting/RoutingChatClientTests.cs#L108) | `MicrosoftModelClient.StreamAsync` 借用选中客户端，只释放本次响应与枚举器。 | AI-01、AI-04 断流后 0 次换路，释放响应 1 次、客户端 0 次。 |
| 3 | [ChatResponseExtensions.ProcessUpdate](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/src/Libraries/Microsoft.Extensions.AI.Abstractions/ChatCompletion/ChatResponseExtensions.cs#L538) | [ToChatResponse_RoleOrIdOrAuthorNameChangeDictatesMessageChange](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/test/Libraries/Microsoft.Extensions.AI.Abstractions.Tests/ChatCompletion/ChatResponseUpdateExtensionsTests.cs#L71) | `UpdateAssembler.cs` 采用显式消息边界，禁止把不同候选拼成同一 Assistant 消息。 | AI-02、AI-04 分片 1、0、0 按槽 0、1 组装，变更身份字段报 ai.protocol。 |
| 4 | [AIFunctionFactory.Create](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/src/Libraries/Microsoft.Extensions.AI.Abstractions/Functions/AIFunctionFactory.cs#L299) | [SupportsSingleFunctionCallPerRequestAsync](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/test/Libraries/Microsoft.Extensions.AI.Tests/ChatCompletion/FunctionInvokingChatClientTests.cs#L79) | `Features/AI/ToolInvoker` 以编译期声明替换 MethodInfo 调用，`ToolDispatcher.cs` 先做绑定、解码与策略检查。 | AI-03 仅授权 sum(2,3) 返回 Total=5，重名、ref、递归输入各一个指定诊断。 |
| 5 | [FunctionInvokingChatClient.GetStreamingResponseAsync](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/src/Libraries/Microsoft.Extensions.AI/ChatCompletion/FunctionInvokingChatClient.cs#L437) | [FunctionReturningFunctionResultContentWithMismatchedCallId_WrapsIt](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/test/Libraries/Microsoft.Extensions.AI.Tests/ChatCompletion/FunctionInvokingChatClientTests.cs#L441) | `ToolDispatcher.cs` 不复制自动循环或包裹错误 ID 的策略，完整回执强制匹配同轮 Id 和 Name。 | AI-03、F23 错配结果不得提交，参数在多字节中断时工具调用为 0。 |
| 6 | [UsageDetails.Add](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/src/Libraries/Microsoft.Extensions.AI.Abstractions/UsageDetails.cs#L118) | [Add_WithNullValues_HandlesCorrectly](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/test/Libraries/Microsoft.Extensions.AI.Abstractions.Tests/UsageDetailsTests.cs#L110) | `TokenAccumulator.cs` 先按供应商区分快照与增量；`TokenObserver.CreateObservations` 保留缺测，持久消费者按位确认。 | AI-06 两个累计快照只得到 6/4/3，丢首个确认重放仍恰好三条。 |
| 7 | [EmbeddingGeneratorExtensions.GenerateAndZipAsync](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/src/Libraries/Microsoft.Extensions.AI.Abstractions/Embeddings/EmbeddingGeneratorExtensions.cs#L175) | [GenerateAndZipEmbeddingsAsync_ReturnsExpectedList](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/test/Libraries/Microsoft.Extensions.AI.Abstractions.Tests/Embeddings/EmbeddingGeneratorExtensionsTests.cs#L105) | 检索桥 `CloudflareEmbeddingClient.EmbedAsync` 保留输入顺序，`CloudflareVectorRetriever.SearchAsync` 增加分区、维度和有限数检查。 | AI-07 33 项不出网，维度 3/2 拒绝，同分 a 在 b 前，跨租户返回 0 条。 |
| 8 | [VectorStoreDocumentRetriever.retrieve](https://github.com/spring-projects/spring-ai/blob/1f43782107aecddd1cb164a3bafc8c5cab62c527/spring-ai-rag/src/main/java/org/springframework/ai/rag/retrieval/search/VectorStoreDocumentRetriever.java#L86-L96) | [searchRequestParameters](https://github.com/spring-projects/spring-ai/blob/1f43782107aecddd1cb164a3bafc8c5cab62c527/spring-ai-rag/src/test/java/org/springframework/ai/rag/retrieval/search/VectorStoreDocumentRetrieverTests.java#L82-L102) | 检索桥独立传 topK，租户过滤固定来自部署。MCP 专属映射迁至 MC01 至 MC05。 | AI-18 检索消费者无需 ChatClient。 |
| 9 | [ChatResponseExtensions.ToChatResponseAsync](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/src/Libraries/Microsoft.Extensions.AI.Abstractions/ChatCompletion/ChatResponseExtensions.cs#L164) | [JsonSerialization_Roundtrips](https://github.com/dotnet/extensions/blob/ec513f282588f3913b27da41b51bca01c333b3a7/test/Libraries/Microsoft.Extensions.AI.Abstractions.Tests/ChatCompletion/ChatResponseUpdateTests.cs#L113) | `CloudflareClient.StreamAsync` 逐事件解码，`UpdateAssembler.cs` 输出封闭格式 1；不透传 SDK 对象。 | AI-09 所有切点还原同一 201 字节 Reply，缺终止、非法 UTF-8 和未知版本拒绝。 |
| 10 | [Vectorize Indexes.query](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/src/resources/vectorize/indexes/indexes.ts#L265-L276) | [indexes.test.ts · query](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/tests/api-resources/vectorize/indexes/indexes.test.ts#L211-L226) | `CloudflareVectorRetriever.SearchAsync` 保留纯向量入口，`CloudflareTextRetriever.SearchAsync` 仅按已核验租户和来源取静态 Service，Gateway 不参与选路。 | AI-07、AI-10 相同来源名隔离，两类检索互调 0 次。 |
| 11 | [InstanceSearchParams 与检索选项](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/src/resources/aisearch/namespaces/instances/instances.ts#L4113-L4232) | [instances.test.ts · search 可选参数](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/tests/api-resources/aisearch/namespaces/instances/instances.test.ts#L384-L416) | `SearchCodec.cs` 只发送单条 user 消息和固定 hybrid 选项，按类型约束拒绝 SDK 测试里同时出现的 messages 与 query。 | AI-11 出站 266 字节，双输入和未批准选项均 0 次实例调用。 |
| 12 | [InstanceSearchResponse.Chunk](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/src/resources/aisearch/namespaces/instances/instances.ts#L2663-L2714) | [instances.test.ts · search 响应解包](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/tests/api-resources/aisearch/namespaces/instances/instances.test.ts#L370-L382) | `CloudflareTextRetriever.cs` 消费 Workers 的原生对象投影，独立检查类型、分数、所有权和上限。SDK 的响应包装测试不保证候选合法。 | AI-11、AI-12 样本 156 字节并按 a、b 返回，混合失败零部分输出。 |
| 13 | [Instances.search](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/src/resources/aisearch/namespaces/instances/instances.ts#L276-L287) | [instances.test.ts · 单实例检索](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/tests/api-resources/aisearch/namespaces/instances/instances.test.ts#L370-L382) | `assets/ai-search-v1.mjs` 固定私有单实例绑定，禁止直接复用 SDK 公开 REST 地址、认证与重试路径。 | AI-10、AI-13 错接或未实测保持关闭，两租户受控查询各 1 次且跨租户片段 0 条。 |
| 14 | [DefaultChatClientBuilder](https://github.com/spring-projects/spring-ai/blob/1f43782107aecddd1cb164a3bafc8c5cab62c527/spring-ai-client-chat/src/main/java/org/springframework/ai/chat/client/DefaultChatClientBuilder.java#L118) | [DefaultChatClientBuilderTests](https://github.com/spring-projects/spring-ai/blob/1f43782107aecddd1cb164a3bafc8c5cab62c527/spring-ai-client-chat/src/test/java/org/springframework/ai/chat/client/DefaultChatClientBuilderTests.java#L129) | ChatProfile 复制默认值，Limit 只能缩小。 | AI-15 两个分支互不污染。 |
| 15 | [DefaultChatClient](https://github.com/spring-projects/spring-ai/blob/1f43782107aecddd1cb164a3bafc8c5cab62c527/spring-ai-client-chat/src/main/java/org/springframework/ai/chat/client/DefaultChatClient.java#L112) | [DefaultChatClientTests](https://github.com/spring-projects/spring-ai/blob/1f43782107aecddd1cb164a3bafc8c5cab62c527/spring-ai-client-chat/src/test/java/org/springframework/ai/chat/client/DefaultChatClientTests.java#L111) | ChatPrompt 单次终结，无工具循环。 | AI-16 非法输出无自动修复。 |
| 16 | [PromptTemplate.render](https://github.com/spring-projects/spring-ai/blob/1f43782107aecddd1cb164a3bafc8c5cab62c527/spring-ai-model/src/main/java/org/springframework/ai/chat/prompt/PromptTemplate.java#L125-L145) | [renderWithVariables](https://github.com/spring-projects/spring-ai/blob/1f43782107aecddd1cb164a3bafc8c5cab62c527/spring-ai-model/src/test/java/org/springframework/ai/chat/prompt/PromptTemplateTests.java#L110-L132) | 沿用 Spring AI 显式渲染模板，只接受固定语法与本次传入的完整字符串表。 | AI-17 字面花括号、重复变量与并发隔离均逐字核对。 |

第 10 项依据 AI.Retrieval 的文本与向量签名先行冻结，第 11、12 项独立对照请求与响应，第 13 项在二者与 Runtime 绑定都就绪后验收。若桥版本、实例隔离或兼容性回归，立即撤销 `ai.search.text.v1` 注册表，停止新请求，释放已取得响应，切回已验证的服务与编码器组合。没有可用旧版本时继续拒绝，不改走公网、模型或向量服务。

第 1 项冻结后，第 2–3、4–5、6、7、8 项分线推进，第 9 项汇合第 2、3、7 项。AI-08 最后逐包检查实际依赖。主包和桥各留上一版契约、模型能力表和样本。协议升级失败只撤下未通过的桥或能力，不改写旧请求、确认位或未决操作，不对已发送请求自动换路。
