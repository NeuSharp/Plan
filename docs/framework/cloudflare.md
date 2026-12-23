# Cloudflare · 平台实施和 TestSpec

在 Plan 用 `python3 eng/ci/schedule.py --module cloudflare` 查阅调度。以下为后续实施边界。SQLite 的 SQ-PORTS 和 SQ-BRIDGE 仍有唯一所有者，数据库变更回到原合同和夹具。

## M1 · 独立冻结

固定 Design 的 `cloudflare.md` 公开声明，向依赖方交付完整的可移植签名、能力键和失败通道。CF6 仅引用 Runtime 及 Abstractions，分别编译全部对象端口替身和独立调用者，检查七个 Supports 键及未知键 false。删除 ICfR2Create 或引入 Providers 的反向边必须失败。分 `src/Kx.Cloudflare.Runtime/`、`src/Kx.Cloudflare.Runtime.SharpFlare/`、`src/Kx.Cloudflare.Management/` 与各自 `tests/<包名>.Tests/`。Runtime 下按 Bodies、Environment、Kv、Queue、Trigger、Workflow、Sockets、Ai、Service、R2 分文件。对照 `SQ-PORTS` 固定规范先写两种独立夹具，一种完整回放调用序列，一种严格执行租约和读取状态。缺少任一能力、对象已过期或传入错误类型时，要求零次宿主调用。不得等待具体 SDK 才冻结规范。

## M2 · 三条并行工作

* 端口组按 Runtime 合同和 ICfR2 实现签名测试，收口检查 [SQ-PORTS](../sqlite/tasks/SQ-PORTS.md) 的真实通过记录。CF1 使用同名变量与 secret 的部署清单应拒绝，配置缺失返回 null，读取 secret 不写入日志。KV 空字节命中，TTL 59 拒绝，60 传 60。服务路径 //example 与含换行的头在发送前失败。
* 适配组先使用受控替身。CF2 用数组 [8,0,255,9] 的中间两字节，提交后立刻清零原数组，接收仍为 [0,255]。批 A、B 只一次发送，A Ack，B Retry(5)，重复 Ack 或把另一批项传入时拒绝。发出后丢回执为 SubmittedUnknown。CF3 对同一 DO 连续 Set(100)、Set(200)、Delete，预期 Get 依次为 100、200、null。Cron 重复触发同一时间，调度键相同。未知 workflow 状态原样返回，未绑定时 Start 不得调用公网接口。ICfAi 分别只注入模型、只注入索引、两者都注入，缺失路径、别名大小写不符、Gateway 参数未受支持均零派发。合法检索只命中指定索引，不调用模型。
* 管理组 CF5 用受控响应重放空页后有游标、特殊字符 cursor、无 name、重复游标、错误 success、401、429、503 及返回前取消。仅可推进合法下一页，禁止泄露原始响应或令牌。header 为 Retry-After: 3 时返回 ManagementException 且 RetryAfterMs=3000，客户端不自动再次发送。外接 ReadOnly 策略余量 2500ms 时也不重发，HTTP-date 已过期取 0，非法值返回 null 并关闭重试。确认管理包单独消费无需 SDK。

### 运行时归属与拒绝

* CF1 在 CapabilityTests.cs 为 K 仅开 kv.get，为 Writable 开 get 和 put。登记与工厂各跑 K/Writable、Writable/K 两序，K.Get 命中空数组，K.Put(60) 为 cloudflare.unsupported / NotSubmitted，Writable.Put(60) 仅 Writable 派发一次。撤回 Writable 写资格后旧包装写入零派发且 K.Get 仍成功。未登记对象报 denied，同对象映射两槽在注册前失败。
* CF2 / F16 在 DeliveryTests.cs 对 A.X 执行 Retry(5)，重投 B.X 时 Id 不变、Attempts=2。B.Ack(A.X) 与 B.Ack(B.X with {}) 都报 cloudflare.invalid / NotSubmitted，底层 Ack=0，B.X 仍 Open。B.Ack(B.X) 成功一次，重取包装再决定失败。另测批内同 ID 或末条缺 BodyBytes，首条也零确认。
* CF3 / F23 在 AiTests.cs 经 ICfAi 分别注入同次 429 且明确未受理、同次 429 但受理不明、仅异常文本含 429 的已发断线。前两项报 cloudflare.rate_limited，观察依次为 NotSubmitted、SubmittedUnknown，末项 cloudflare.transport / SubmittedUnknown。各只派发一次，无备用路由。组合消费对照 [AI-01](ai.md)，仅首项可标 Retryable。宿主缺乏可信状态时记录未验证。

### CF5 管理协议具体向量

在 `tests/Kx.Cloudflare.Management.Tests/Fixtures/v1/` 固定请求路径、响应原始 UTF-8 和预期。账户输入 32 个大写 A，limit=2，cursor 为 `a+/%你`。传输端应只收到一次 `/accounts/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/r2/buckets?per_page=2&cursor=a%2B%2F%25%E4%BD%A0`。首个成功响应如下。

```json
{"success":true,"result":{"buckets":[{"name":"a","storage_class":"Future","extra":{"v":2}},{"name":"b","location":null}]},"result_info":{"cursor":"x","is_truncated":true},"errors":[]}
```

1. 预期 (a,null,Future)、(b,null,null) 及游标 x。未知结构 extra 完整跳过。将 storage_class 换为 storageClass 预期 null。将 success 换成字符串 true、在 name 后加重复转义键 `n\u0061me`、在 JSON 尾附加对象、添加非法 UTF-8、注释或未配对代理项时拒绝整页。每次仅改一个变量。
2. 用空白填充到 1,048,576 字节仍通过，再加一个字节必须提前关闭响应。深度 32/33、每对象 128/129 字段、游标 4096/4097 字节分别通过/拒绝。输入 x→y→x 在第三页交付前终止。is_truncated=true 且无 token 为错误。第二次读取前取消时不派发，已打开响应只释放一次。
3. 相同 body 改 HTTP 为 403、429、503，按状态分类。200 且 errors 非空不交付 buckets。429 的 Retry-After 分别输入十进制 3、等于当前时刻的 HTTP-date、超出 Int32 毫秒范围的秒数、负数，等待值分别 3000、0、2147483647、null。断言外部错误不含供应商错误原文。

## M3 · 真实绑定与故障

1. 待 [SQ-BRIDGE](../sqlite/tasks/SQ-BRIDGE.md) 后用同一入口并装数据库与 Runtime，检查 ABI 清单中无重复符号、旧 shim 或漏导出。CF4 / F10 建表后写入 7，保留旧调用的包装对象，入口分别关闭数据库租约与 RuntimeBindings。下次事件用旧包装读写均拒绝且零派发。旧 Exec 在 Validate 报 InvalidLease。用新包装在 TransactionSync 的子租约写 8 后让异常逃出闭包，子租约失效，重建实例只见 7。模拟替身和真实 workerd 各保留一份证据。
2. CF6 WebSocket 保存长度 1024 的附件并清空内存，新事件读出完全相同内容。1025 字节在调用前拒绝，旧代令牌不可复用，真实休眠后必须重新授权。服务绑定中断响应，读者释放一次。AI 的 SSE 分片和 R2 的上传中止分别复用 [AI](ai.md) 和 [Providers](providers.md) 向量。CF7 通过真实 Workflow 外部定义发送 0、255 的二进制负载，验证 base64 往返、状态、事件和终止。仅绑定可用时才列为已验证。
3. 各调用保留能力键、序号、输入长度、是否提交、是否确认、释放计数。重叠读、释放时异常、重复 Promise 回调和迟到的成功不能改变第一结论。真实远端能力单列，默认离线任务不连接计费端点。

4. CF8 在 `tests/Kx.Cloudflare.Runtime.SharpFlare.Tests/BridgeStatsTests.cs` 注入 2 项各 3 字节的 sendBatch，桥各自复制一次，首次回应丢失再晚到成功回调。预期 Dispatches=1、Completions=1、Unknown=1、BytesOut=6、BytesIn=0、Copies=2，关闭后 LiveHandles=0。再测调用前取消、能力缺失，均零增量。将计数夹具设为 long.MaxValue−1 后加 6 必须饱和并置 Overflow。对照独立账单记录，在没有供应方计量时不得因 1 次提交或 2 项消息自动记费。
5. CF9 按入口分别建立两个 RuntimeBindings，同一流分片长度为 0、3、1，目标缓冲长度为 2。预期返回长度 2、1、1、0，不能在处理中途把空块当 EOF。关闭首个实例后其旧包装拒绝，第二实例仍可使用。注入缺失 BodyBytes、重复消息 ID 和清单冲突时不允许任何 Ack。相同的工作流二进制 [0,255] 只接受 v=1、base64=AP8=，未知版本和非法填充不推进。

CF6 / E06 在 `tests/Kx.Cloudflare.Runtime.SharpFlare.Tests/R2UploadTests.cs` 预置已有键，分别用不匹配的 ifMatch 和仅创建条件。上传 65537 字节，在首片 65536 字节的 WriteAsync 内受控触发 writer 关闭和同一次宿主 put 返回条件失败。交换两个通知次序，各应抛 `CfPortException("cloudflare.precondition_failed", Submission.NotSubmitted)`，宿主 put=1，Complete=0。调用方 Abort 和 Dispose 各一次后底层 writer 只关闭一次，LiveHandles=0。仅保留 writer 错误并丢失 put 结论，必须得到 cloudflare.transport 与 SubmittedUnknown。另把拒绝推迟到 CompleteAsync，结果应为 null。替身验证时序，真实宿主若无法触发提前拒绝则该路径单列未验证。

### CF10–CF15 管理端独立验收

M1 先冻结 ResourceAdmin、WorkerAnalytics 的 DTO 与两类 transport，在 `tests/Kx.Cloudflare.Management.Tests/Fixtures/` 按 CF 编号分别存放原始请求、响应及预期。M2 复用 CF5 的 UTF-8、状态和限流规则，按以下文件并行实现。M3 合并只读消费者，分别用缺权限、拒绝、空数据、格式漂移和正常响应验收。每项先用离线夹具，远端仅在有授权的专用账号单独验证。

1. CF10 `ResourceAdmin.Dns.cs`。zone 传 32 个大写 A，精确断言 GET 小写路径和 page=1、per_page=50。返回 50 项，第二页 1 项，首条 TXT 的 ttl=1 保持原值，敏感 content 不进 DTO。第二页复制首项 ID、count 不符或 total_pages 缩水须拒绝完整快照。重复页不得发第三次请求。
2. CF11 `ResourceAdmin.Routes.cs`。同 zone 下分别返回带脚本和无 script 的两条记录，两条都保留，第二条 Script=null。只发 1 次 GET，不附 page；出现未知后页标记拒绝。修改 scope 到另一 zone，拒绝且零 I/O。
3. CF12 `ResourceAdmin.Access.cs`。只允许账户路径，拒绝非清单账号；类型 future 和缺 domain 保留原始类型及 null。注入 policies 和 canary 凭据，响应对象、日志与诊断均不包含此内容。403 返回 cloudflare.denied，禁止请求更高权限或切换 zone 重试。
4. CF13 `ResourceAdmin.Rulesets.cs`。根 result_info.cursors.after 给出 `x+/`，下一请求必须含 `cursor=x%2B%2F`。三条 phase 分别为自定义、托管、future，原始元数据三项，WAF 视图两项。未知 kind 不推断启用，重复 token 不交付快照。另测 HTTP 200 但 result 不是数组，拒绝而不转换成空清单。
5. CF14 `WorkerAnalytics.cs`。固定账号、脚本及 [1000,2000) 毫秒，断言 POST /graphql、四个独立变量、上界为 1999。第一次 100 条触顶，拆成 [1000,1500)、[1500,2000)，各返一项，预期 3 次查询、按时间顺序 2 项。未知状态保留。错误数组与部分 data 同时出现时交付 0 项。单毫秒仍饱和时停止，不把样本写入 Usage。
6. CF15 `ResourceAdmin.Usage.cs`。授权夹具请求 2025-05-01 到 2025-05-31，额外一天零 I/O。相同单位分别传入 0、缺失、0.125 和 9007199254740993，预期保留精确数字文本或 null。另给出同一维度、数量均为 9007199254740993 的三行，(ChargeCategory,ChargeClass) 依次为 (Usage,null)、(Future,null)、(Usage,Correction)。UsageReport.Importable 仅第一行，Review 后两行按序保留原类别和数量文本，不覆盖旧项。删除末条类别应整份失败。未启用 Alpha 的配置在派发前拒绝，远端 403 单次拒绝，不返回部分报告。不得发起 POST 成本查询或拼造账单。

CF10–CF15 使用不同的凭据句柄，混入 Worker env、执行未注册的 Hyperdrive 或专业处理、将 AI Search 请求误送 Vectorize、经管理 HTTP 代理工作流时要求零派发。每个向量记录路径模板、操作、授权范围、页数和拒绝码，日志不得包含真实路径参数、脚本名、账户用量与凭据。任一资源资格失效只关闭对应操作。

### 组合入口故障复测

1. CF1/2/3/9 在 `tests/Kx.Cloudflare.Runtime.SharpFlare.Tests/CapabilityTests.cs` 输入同槽同版本但不同签名的两项，必须在注册前失败。仅为槽 K 开放 kv.get，读取成功，PUT 报 cloudflare.unsupported 且 Observation=NotSubmitted。换未授权别名报 cloudflare.denied。只给 queue.send 时调用 send_batch，单发和批发计数均为 0。移除 retry 后禁止注册消费入口，平台留存原消息。只给 r2.put 不给 create_only 时不触发条件创建。仅授权 management 平面的 r2.buckets.list 不产生任一 R2 运行时能力。每次检查 CF8 计数未增加。
2. CF10/12 在 `ResourceAdmin.ScanTests.cs` 对 AllDnsAsync 和 AllAccessAsync 分别返回两页。首 50 条 ID 为 d01..d50，末页为 d51，page 为 1、2，per_page=50，total_count=51、total_pages=2，预期按顺序交付 51 条且仅两次 GET。第二页 total_pages 改 1 或删 d51 且仍声明 count=1，分别得到 cloudflare.malformed。仅改 d51 为 d50 得 cloudflare.cursor。去掉两页 total_pages，改为首 49 条、末 2 条，仍读满 51。两次并发扫描不得共用已见 ID 表。累积解压 8 MiB 加 1 字节时拒绝全表，禁止交付前缀。
3. CF14 使用可控时钟的离线数据验证二分，首次正好 100 行是触顶信号，不加入结果。改为每次都返回 100 行且窗口足够长，最多 63 次调用，达到限制即 cloudflare.cursor。真实授权查询使用实际保留期内的一小时，账号和脚本来自测试部署，不能用离线的 1970 年窗口证明服务支持。缺适用数据时空响应只验证协议，非空样本与分页能力保留未验证。

## M4 · 独立消费与证据

用仅 KV、仅管理清单、仅消息、数据库加 Runtime 四个消费者验证依赖闭包和可达的 JS 导出。按 [WASM](wasm.md) 分列记录每种能力的 BCL、workerd、真实宿主、资源和许可结果。对照手写绑定，记录同样数据的跨桥次数、复制字节、峰值、冷启动、p95 和终止后未释放句柄数。最后一项必须为零。归档 `artifacts/framework/<sha>/cloudflare/M4/` 下的 CF1–CF17、F10、SQ 交接摘要和各入口的独立结论。能力掉级时禁用对应入口并回退先前合格的适配版本，不影响纯管理调用或可移植端口。

### CF16 · 新建 Shop 后的首个 Worker 事件

模板先按空替换清单运行。仅在取消和过期夹具启用 eventClock，并按 Design 同步登记 worker 的 clock → eventClock。额外保留源码但撤回登记，要求退出 3 且无 Worker 启动。恢复清单后复跑，再同时撤销源码和登记，原模板须重新通过。

1. M1 在空白目录运行 `dotnet kx new Shop --starter worker`，进入 Shop 后执行 `dotnet tool restore`、`dotnet kx build`、`dotnet kx test-slice app`、`dotnet kx test-slice worker`。保留真实 App.StartAsync、App.RequestSlot 和 App.Receipts。检查 explain 的对象客户端依赖 request、clock，业务类只见 ObjectClient 和验证过的 KxContext。无绑定打开空 scope 后首次解析必须 core.input_missing。测试切片以外无测试实现。
2. M2 在 `tests/worker/Slice.csproj` 用 SliceCase.Create("worker","receipts",1) 固定时钟，给两个事件各一个独立 Runtime 端口，使用真实 ProviderMap、R2Store 和业务入口。槽 receipts 只准 r2.head。预置 A/orders/o1 为 [0,1,2]。A 查 o1 为 3，B 查 o1 为 null。A 和 B 交错，挂住 A 再取消，B 仍能完成。验证一次启动、每个已准入事件一个 scope、每次只取一次 bucket。新事件访问旧包装报 cloudflare.expired，旧端口新增调用数 0。替换 IClock 为同键 Singleton，核实标准时钟退让。最后 Complete，等待释放。
3. M3 在宿主适配测试依次删去 OBJECTS、改成 KV、给相同对象登记两个槽、仅有读取权却调用创建。分别验证缺绑定、类型或身份不符、权限越界在实际派发前拒绝。改以另一已登记的测试 bucket 实例覆盖资源映射，业务源码及 logical key 不变。让单例保存上一事件门面作为负例，应被错代测试捕获。按 P9、W7 再走真实产物，记录桥调用、退回和清理次数。
4. M4 先部署只读入口，按完整资格另开创建权限。重建 Worker 后只从已持久化对象重读，缺失的绑定不可降级到本地。回退时先停对应操作，等待活动事件清理，再恢复上一个已核验的绑定表及包。宿主集成与部署分别归档，模板切片不能授予真实环境资格。

### CF17 版本内读取与能力降级

1. M1 在 `tests/Kx.Cloudflare.Runtime.Tests/SectionTests.cs` 准备两个槽，只有 A 提供 ICfR2Section。即使 A 通过 section 也不能推得 range。B 缺接口、A 撤回 conditional_read、旧事件句柄、起点等于全长、空标签逐个拒绝，底层 Get 计数保持 0。新开合法 A 请求验证能力只绑定本次事件。
2. M2 在 `src/Kx.Cloudflare.Runtime/ICfR2Section.cs` 和 `src/Kx.Cloudflare.Runtime.SharpFlare/R2Section.cs` 接线。记录同一 get 同时具有正确标签、偏移与长度。伪响应分别改起点、长度、标签、全长，或删除 range。均须 cloudflare.malformed、关闭一次、交给消费方的字节数 0。普通 Error 即使含 range 字样也只报 transport，错误后补查次数 0。
3. M3、M4 用发布的 N 消费者和获准云列分别重放下列夹具。每个阶段独立归档能力快照、传入选项、响应区间、有效字节、调用和关闭次数。若桥丢任一字段，移除 section 后重跑 CF16，必须仍能查询大小。不将独立 JS 结果标为 C# 桥资格。

**2026-12-24 本地实测。** Wrangler 4.176.0、workerd 1.20261216.1、compatibility_date 2026-12-01，独立本地桶两轮。每轮先写 A/receipt=[0,1,2,3] 并保留返回的原始标签 e。用 `get(key,{range:{offset,length:2},onlyIf:{etagMatches:e}})` 做原生边界探针。offset=1 返回全长 4、区间 (1,2)、[1,2]。offset=3 返回区间 (3,1)、[3]。offset=4 仅抛普通 Error，自有字段只有 stack、message，没有结构化越界码，故该本地组合关闭通用 range。三种偏移换成 B/receipt 均为 null，换错误标签均给元数据且无 body。覆盖为 [9,8,7,6] 后，偏移 1 以旧标签仍无 body，以新标签读 [8,7]。产品 `GetSectionAsync` 对尾片只传裁剪后的长度 1，偏移 4 不派发。

## 上游行为与实施映射

唯一主参照为 SharpFlare 0.2.1 的 [CfEnv](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare/CfEnv.cs) 和 [DesktopTestingFakesTests](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/DesktopTestingFakesTests.cs)。保留公开绑定与入口约定，单独施加租约、精确字节及权限检查。仅对 SDK 缺口使用 workerd 的协议用例和 Cloudflare 官方客户端的 REST 形状做补充对照。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [CfEnv.TryGetVar 与 TryGetSecret](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare/CfEnv.cs#L89-L116) | [FakeCfEnv_And_FakeCfExecutionContext_CaptureVarsWaitUntilAndKv](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/DesktopTestingFakesTests.cs#L34) | `RuntimeBindings.Environment` 和 `Kv` 区分命名清单和空值。变量、秘密不能共享允许列表。 | CF1 清单交集拒绝，TTL 59 零派发，60 原样传入。 |
| 2 | [CfQueue.SendBytesAsync 与 SendBatchAsync](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare/Bindings/CfQueue.cs#L136-L178) | [FakeCfQueue_TracksSentMessagesAndIncomingAckRetry](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/DesktopTestingFakesTests.cs#L131) | `ICfQueue.SendBatchAsync` 仅在 bytes 语义成立时启用。Delivery 独立跟踪每条决定。 | CF2 切片读出 [0,255]，发送一次，Ack(A) 与 Retry(B,5) 不互相覆盖。 |
| 3 | [CfDurableObjectStorage.GetAlarmAsync](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare/Bindings/CfDurableObject.cs#L823-L859) | [FakeCfDurableObjectNamespace_RunsRealDoClassKvSqlAndAlarm](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/DesktopTestingFakesTests.cs#L180) | `RuntimeBindings.Alarm` 使用同对象单闹钟，`Scheduled` 保留原始事件调度时间。 | CF3 依次读取 100、200、null，同一 Cron 时间重复到达产生相同调度键。 |
| 4 | [CfAi.RunStreamAsync](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare/Bindings/CfAi.cs#L150) | [FakeCfVectorizeIndex_RanksMatchesByCosineSimilarity](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/DesktopTestingFakesTests.cs#L155) | `RuntimeBindings.Ai` 分离模型和检索路径。相似度替身只测路由，Gateway 必须有独立实测能力。 | CF3 缺模型仅允许合法检索，缺 Gateway 参数支持时模型调用 0 次。 |
| 5 | [CfDurableObjectSqlStorage.Exec](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare/Bindings/CfDurableObject.cs#L549) | [testDurableObjectWorker](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/run-integration-tests.mjs#L290) | `RuntimeBindings.DisposeAsync` 终止请求，入口另关数据库租约，数据库事务借用 SQ-BRIDGE 已验证的同步入口，补充跨代访问反例。 | CF4 / F10 旧对象零调用，写入 8 后抛错，重建只读到 7。 |
| 6 | [BaseBuckets.list](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/src/resources/r2/buckets/buckets.ts#L134-L149) | [buckets.test.ts 的 list 用例](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/tests/api-resources/r2/buckets/buckets.test.ts#L54-L79) | `BucketAdmin.ListAsync` 保留完整响应分页信息。上游 list 标为 skip，必须运行本页独立协议向量。 | CF5 未知 storage_class 保留 Future，重复 name 键拒绝，429 等待值 3000 毫秒。 |
| 7 | [CfServiceFetcher.FetchAsync](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare/Bindings/CfServiceFetcher.cs#L95) | [testServiceBindingsAndWebSocket](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/run-integration-tests.mjs#L355) | `RuntimeBindings.Service` 只允许固定 origin，`Socket` 增加附件与重新授权。原生 echo 不证明可休眠。 | CF6 1024 字节附件可往返，1025 零调用，中断响应只释放一次。 |
| 8 | [WorkflowImpl.create、InstanceImpl.sendEvent](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/cloudflare/internal/workflows-api.ts#L52-L123) | [workflowsApi](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/cloudflare/internal/test/workflows/workflows-api-test.js#L36-L158) | `ICfWorkflow.StartAsync` 和 `SendEventAsync` 只桥接显式部署的 v1 负载，状态与终止独立观察。 | CF7 / CF9 字节 0、255 对应 AP8=，未知版本不推进，未知状态不得当作成功。 |
| 9 | [CfQueue.SendBatchAsync](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare/Bindings/CfQueue.cs#L151) | [bytesBodies、bufferDetachment](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/tests/queue/calls.js#L937-L1020) | `RuntimeBindings.Snapshot` 单列复制、字节、提交和首次完成，拒绝以派发数推算账单。 | CF8 两条共六字节，Dispatches=1、Completions=1、Copies=2、Unknown=1，最终无存活句柄。 |
| 10 | [CfBodyStream.ReadChunksAsync](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare/Http/CfBodyStream.cs#L72) | [testHelloWorker](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/run-integration-tests.mjs#L99) | `ICfBody.ReadAsync` 在原生 SSE 消费路径增加单读者、空片跳过和片内偏移。 | CF9 输入块 0、3、1 且缓冲长度 2，读出 2、1、1、0；旧包装复用失败。 |
| 11 | [BaseRecords.list](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/src/resources/dns/records.ts#L109) | [records.test.ts list（skip）](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/tests/api-resources/dns/records.test.ts#L99) | `DnsAsync` 按页读取，增加重复与 TTL 边界，省略记录内容。 | CF10 两页得到 51 项，重复 ID 阻断。 |
| 12 | [BaseRoutes.list](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/src/resources/workers/routes.ts#L76) | [routes.test.ts list](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/tests/api-resources/workers/routes.test.ts#L74) | `RoutesAsync` 沿用 SinglePage，保留无脚本的路由。 | CF11 单次请求得到两条，缺脚本返回 null。 |
| 13 | [BaseApplications.list](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/src/resources/zero-trust/access/applications/applications.ts#L200) | [applications.test.ts list（skip）](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/tests/api-resources/zero-trust/access/applications/applications.test.ts#L127) | `AccessAsync` 固定 account 范围，授权和应用枚举分离。 | CF12 新类型原样保留，403 无跨范围重试。 |
| 14 | [BaseRulesets.list](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/src/resources/rulesets/rulesets.ts#L151) | [rulesets.test.ts list（skip）](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/tests/api-resources/rulesets/rulesets.test.ts#L49) | `RulesetsAsync` 仅查 zone，使用原始响应 after，拒绝 SDK 未约束的任意结果形状。 | CF13 WAF 视图两条，未知 phase 保留，循环游标报错。 |
| 15 | [fetchGraphqlResult](https://github.com/cloudflare/workers-sdk/blob/ba7384c8d0f4706e5e7ef8543994bd258884ee2f/packages/wrangler/src/cfetch/index.ts#L51) | [默认 graphql 端点](https://github.com/cloudflare/workers-sdk/blob/ba7384c8d0f4706e5e7ef8543994bd258884ee2f/packages/wrangler/src/__tests__/fetch-graphql-result.test.ts#L12) | `WorkerAnalytics.ReadAsync` 只允许固定只读查询，补充分窗和部分错误拒绝。 | CF14 三次请求返回两个样本，含 errors 时零交付。 |
| 16 | [BaseUsage.getAccountUsageV2](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/src/resources/billing/usage.ts#L110) | [usage.test.ts getAccountUsageV2](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/tests/api-resources/billing/usage.test.ts#L101) | `UsageAsync` 保留原数字文本，限定获准账户，不映射成本。 | CF15 31 天通过，32 天零派发，大整数文本不变。 |
| 17 | [CfEnv.GetBucket 与 GetRequiredBinding](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare/CfEnv.cs#L136-L154) | [DesktopTestingFakesTests.FakeCfR2Bucket](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/DesktopTestingFakesTests.cs#L73-L105) | 模板把固定槽的同一 Bucket 引用交给 RuntimeBindings，再按当前租户取得对象客户端，禁止在根缓存 | CF16 取消 A 不影响 B，旧包装新增调用 0 次 |
| 18 | [r2-bucket.c++ 的 preconditionFailed](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/r2-bucket.c%2B%2B#L791-L827) | [r2-test.js 的 rpc-conditional-metadata](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/tests/r2-test.js#L831-L851) | 只为已知大小、精确标签、合法起点授予条件分段读取，通用范围仍需结构化越界证据。 | CF17 读旧标签不交付新内容，错误文本不决定区间。 |

第 11–16 步在 6 的公共响应验证完成后并行，skip 标记仅指上游样例，所有本地向量均必测。

先做 1。2、3、4、6、8、10 各由独立端口与协议夹具并行推进。5 等 SQ-BRIDGE，7 等 10，9 等 2。某个薄桥失败即关闭其 operation 并保留旧资格列，管理客户端不作为回退路径。

第 17 步先独立验证模板声明和负例，基础端口完成后再运行真实消费切片。原生对照与发布的 Worker 产物单独留证。

第 18 步在对象端口与能力清单就绪后独立核验。保留主机级原始结果，不把已知版本的读取证明扩大到任意范围。
