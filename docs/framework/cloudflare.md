# Cloudflare · 平台实施和 TestSpec

在 Plan 用 `python3 eng/ci/schedule.py --module cloudflare` 查阅调度。以下为后续实施边界。SQLite 的 SQ-PORTS 和 SQ-BRIDGE 仍有唯一所有者，数据库变更回到原合同和夹具。

## M1 · 独立冻结

固定 Design 的 `cloudflare.md` 公开声明，向依赖方交付完整的可移植签名、能力键和失败通道。CF6 先冻结预期，M2 只引用 Runtime，分别编译全部对象端口替身和独立调用者，检查九个 Supports 键及未知键 false。删除 ICfR2Create 或引入 Providers 的反向边必须失败。分 `src/Kx.Cloudflare.Runtime/`、`src/Kx.Cloudflare.Runtime.SharpFlare/` 与各自 `tests/<包名>.Tests/`。Runtime 下按 Bodies、Environment、Kv、Queue、Trigger、Workflow、Sockets、Ai、Service、R2 分文件。按本模块公开签名先写两种独立夹具，一种完整回放调用序列，一种严格执行租约和读取状态。缺少任一能力、对象已过期或传入错误类型时，要求零次宿主调用。不得等待具体 SDK 才冻结规范。

CF18–CF21 另冻结 AtomicObject.cs、ObjectRoute.cs、R2Multipart.cs 及已有 Queue.cs 的声明。在本模块准备调用代、操作表、命令和原始帧的独立正反预期。明确 do.route 与 do.atomic 两种对象只能在各自入口登记。记录错误码与 Observation 的组合，禁止等待业务包或引入数据库。

## M2 · 两条并行工作

* 端口组按 Runtime 合同和 ICfR2 实现签名测试，独立检查 BCL 签名，只有 CF4 组合另验 [SQ-PORTS](../sqlite/tasks/SQ-PORTS.md) 的真实通过记录。CF1 使用同名变量与 secret 的部署清单应拒绝，配置缺失返回 null，读取 secret 不写入日志。KV 空字节命中，TTL 59 拒绝，60 传 60。服务路径 //example 与含换行的头在发送前失败。
* 适配组先使用受控替身。CF2 用数组 [8,0,255,9] 的中间两字节，提交后立刻清零原数组，接收仍为 [0,255]。批 A、B 只一次发送，A Ack，B Retry(5)，重复 Ack 或把另一批项传入时拒绝。发出后丢回执为 SubmittedUnknown。CF3 对同一 DO 连续 Set(100)、Set(200)、Delete，预期 Get 依次为 100、200、null。Cron 重复触发同一时间，调度键相同。未知 workflow 状态原样返回，未绑定时 Start 不得调用公网接口。ICfAi 分别只注入模型、只注入索引、两者都注入，缺失路径、别名大小写不符、Gateway 参数未受支持均零派发。合法检索只命中指定索引，不调用模型。

### 运行时归属与拒绝

* CF1 在 CapabilityTests.cs 为 K 仅开 kv.get，为 Writable 开 get 和 put。登记与工厂各跑 K/Writable、Writable/K 两序，K.Get 命中空数组，K.Put(60) 为 cloudflare.unsupported / NotSubmitted，Writable.Put(60) 仅 Writable 派发一次。撤回 Writable 写资格后旧包装写入零派发且 K.Get 仍成功。未登记对象报 denied，同对象映射两槽在注册前失败。
* CF2 / F16 在 DeliveryTests.cs 对 A.X 执行 Retry(5)，重投 B.X 时 Id 不变、Attempts=2。B.Ack(A.X) 与 B.Ack(B.X with {}) 都报 cloudflare.invalid / NotSubmitted，底层 Ack=0，B.X 仍 Open。B.Ack(B.X) 成功一次，重取包装再决定失败。另测批内同 ID 或末条缺 BodyBytes，首条也零确认。
* CF3 / F23 在 AiTests.cs 经 ICfAi 分别注入同次 429 且明确未受理、同次 429 但受理不明、仅异常文本含 429 的已发断线。前两项报 cloudflare.rate_limited，观察依次为 NotSubmitted、SubmittedUnknown，末项 cloudflare.transport / SubmittedUnknown。各只派发一次，无备用路由。组合消费对照 [AI-01](ai.md)，仅首项可标 Retryable。宿主缺乏可信状态时记录未验证。

* CF1/9 以仍在运行的同租户 A、B 验证事件归属。A 暂停且未关，B 调 A 的 Head 报 expired、派发 0，恢复 A 后同一端口 Head 成功。交换恢复顺序再测。把当前代替换为端口自身代号必须检出。CF3 只登记 Orders，orders 工厂 denied，create=0。仅撤回 Orders 的 start 保留 status，旧句柄只能查。恢复后新绑定才可启动。CF17 单独撤下同槽 body.read，预检拒绝，运行时旧槽新增 Get=0、Head=1，其他槽授予正文不能补足。撤权前已开的正文下次读拒绝，底层关闭一次。M3 再以真实宿主重放，未能证明续体身份时不开放并发共享。

CF18–CF21 在 `tests/Kx.Cloudflare.Runtime.Tests/CommandTests.cs` 只引 Runtime，手写委托、route、事务和桶的严格替身。0 与 262144 字节命令及回执正常，262145 拒绝。键 256/257、值 65536/65537、128/129 次及 16/17 次最大值写入各测边界和回滚。手排事务时刻 999、999、998，同一委托重复读取不变。CF19 对空字符串与 null 分开断言，CF20 帧 120000/120001、批 100/101、总字节 240000/240001，CF21 片号 0、1、10000、10001。移除任一扩展接口，调用者必须无法编译。替身只验证接口和预期，M3 才判宿主可用。

## M3 · 真实绑定与故障

1. 独立完成非数据库入口，在 F10 等 [SQ-BRIDGE](../sqlite/tasks/SQ-BRIDGE.md) 后用同一入口并装数据库与 Runtime，检查 ABI 清单中无重复符号、旧 shim 或漏导出。CF4 / F10 建表后写入 7，保留旧调用的包装对象，入口分别关闭数据库租约与 RuntimeBindings。下次事件用旧包装读写均拒绝且零派发。旧 Exec 在 Validate 报 InvalidLease。用新包装在 TransactionSync 的子租约写 8 后让异常逃出闭包，子租约失效，重建实例只见 7。模拟替身和真实 workerd 各保留一份证据。
2. CF6 WebSocket 保存长度 1024 的附件并清空内存，新事件读出完全相同内容。1025 字节在调用前拒绝，旧代令牌不可复用，真实休眠后必须重新授权。服务绑定中断响应，读者释放一次。AI 的 SSE 分片和 R2 的上传中止分别复用 [AI](ai.md) 和 [Providers](providers.md) 向量。CF7 以本地适配验序列，组合验收另通过真实 Workflow 外部定义发送 0、255 的二进制负载，验证 base64 往返、状态、事件和终止。仅绑定可用时才列为已验证。
3. 各调用保留能力键、序号、输入长度、是否提交、是否确认、释放计数。重叠读、释放时异常、重复 Promise 回调和迟到的成功不能改变第一结论。真实远端能力单列，默认离线任务不连接计费端点。

4. CF8 在 `tests/Kx.Cloudflare.Runtime.SharpFlare.Tests/BridgeStatsTests.cs` 注入 2 项各 3 字节的 sendBatch，桥各自复制一次，首次回应丢失再晚到成功回调。预期 Dispatches=1、Completions=1、Unknown=1、BytesOut=6、BytesIn=0、Copies=2，关闭后 LiveHandles=0。再测调用前取消、能力缺失，均零增量。将计数夹具设为 long.MaxValue−1 后加 6 必须饱和并置 Overflow。对照独立账单记录，在没有供应方计量时不得因 1 次提交或 2 项消息自动记费。
5. CF9 按入口分别建立两个 RuntimeBindings，同一流分片长度为 0、3、1，目标缓冲长度为 2。预期返回长度 2、1、1、0，不能在处理中途把空块当 EOF。关闭首个实例后其旧包装拒绝，第二实例仍可使用。注入缺失 BodyBytes、重复消息 ID 和清单冲突时不允许任何 Ack。相同的工作流二进制 [0,255] 只接受 v=1、base64=AP8=，未知版本和非法填充不推进。

CF6 / E06 在 `tests/Kx.Cloudflare.Runtime.SharpFlare.Tests/R2UploadTests.cs` 预置已有键，分别用不匹配的 ifMatch 和仅创建条件。上传 65537 字节，在首片 65536 字节的 WriteAsync 内受控触发 writer 关闭和同一次宿主 put 返回条件失败。交换两个通知次序，各应抛 `CfPortException("cloudflare.precondition_failed", Submission.NotSubmitted)`，宿主 put=1，Complete=0。调用方 Abort 和 Dispose 各一次后底层 writer 只关闭一次，LiveHandles=0。仅保留 writer 错误并丢失 put 结论，必须得到 cloudflare.transport 与 SubmittedUnknown。另把拒绝推迟到 CompleteAsync，结果应为 null。替身验证时序，真实宿主若无法触发提前拒绝则该路径单列未验证。

### 组合入口故障复测

1. CF1/2/3/9 在 `tests/Kx.Cloudflare.Runtime.SharpFlare.Tests/CapabilityTests.cs` 输入同槽同版本但不同签名的两项，必须在注册前失败。六参数 RuntimeBindings 默认无资格。七参数使用可记录的 IRuntimePolicy，断言收到槽、操作与版本 1。依次让检查器拒绝、返回未知枚举值、抛错，预期 denied、unsupported、unsupported，均零派发。授予一次后在本次调用已派发时撤回，旧调用结算一次，下一调用零派发。仅为槽 K 开放 kv.get，读取成功，PUT 报 cloudflare.unsupported 且 Observation=NotSubmitted。换未授权别名报 cloudflare.denied。只给 queue.send 时调用 send_batch，单发和批发计数均为 0。移除 retry 后禁止注册消费入口，平台留存原消息。只给 r2.put 不给 create_only 时不触发条件创建。把非 runtime 行混入清单时预检失败。每次检查 CF8 计数未增加。

### CF18–CF21 每个宿主能力单独取证

**CF18 / F10。** 在 `src/Kx.Cloudflare.Runtime.SharpFlare/AtomicObject.cs`、ObjectRoute.cs 和同包的 `runtime/atomic.mjs` 实现。私有导入挂在 sharpflare.host，符号均带 `kx_cf_runtime_v1_`，原 SDK 及 SQL companion 不变。sync(JSObject storage,int token) 返回 int，get(JSObject storage,string key) 返回 byte[]?，put(JSObject storage,string key,byte[] bytes) 和 delete(JSObject storage,string key) 返回 void。同步导出 apply(int token,long nowUnixMs) 返回 int。ABI 以 W6/W10 实际 import/export 签名为准，时间按实测的 JS BigInt 对接 i64，不可把毫秒传成截断的 i32。token 按调用代登记正整数，在实例内分配，不复用，耗尽时拒绝新事务。每次回调核对当前实例、token、调用代、状态和唯一委托。回执字节或原错留在本轮登记项。apply 正常返回 1，故障返回 0。JS 在 transactionSync 内遇到 0 抛本轮私有哨兵，其他非 1 或 Promise 一律抛协议错误。仅 transactionSync 外捕获同一哨兵才回报已回滚。缺少对应回调、未知宿主异常、释放保存点失败按未决处理，finally 清空临时登记。禁止捕获错误后从宿主事务内正常返回。

1. `tests/Kx.Cloudflare.Runtime.SharpFlare.Tests/AtomicObjectTests.cs` 与真实入口都让首次写 v=07 80 ff、op=01 后抛错，独立读应全缺失。改为只在托管侧吞掉错误、让 JS 正常返回作为负控，必须检出可见写。用空值验证 Get 非 null，删除两次再读 null。Get 返回数组改成 09 不影响下次读。委托捕获第 129 次读取的失败也必须回滚。分别注入迟到 token、重入、故障后无回调、重复回调、读到非二进制及回执溢出。
2. 新对象 a 同一命令竞争两次，从强读检查回执再写 v、op。仅一次新增，另一次复用；独立 b 保持空。注入事务完成后响应丢失、部分响应、500、正文多一字节，均 SubmittedUnknown，零补投。停掉进程，同状态重启后只读确认。取旧对象包装再用时零访问。F40、F41、F42 各取同一个路由驱动，分别绑定其私有协议，不复用已验证的身份或存储。验证明确拒绝与未决结果在调用方分开处理。
3. `ObjectRouteTests.cs` 校验唯一 POST、固定地址、媒体类型、原始字节与释放计数，传入用户 URL、额外头、未经授权的转发请求应在业务入口前失败。停用同槽 body.read，路由派发为 0。拦截件只留操作、观察和字节数。CF19 对同名 a 分别从受审部署送 enam、weur，捕获两次传入选项及实际分区读回；验证无提示走 SDK、缺桥或错误提示时无 stub、无新对象、无回退。本地不判物理位置。云端按部署限制逐项核实，若只有机房头、提示或其他槽授权，一律不能为硬驻留需求签收。

**CF20 / F10。** QueueBytes.cs 只补一次二进制 sendBatch 和原始入站形状检查。发送两帧 00 ff 80、01 ff 80，接收先记录字节与尝试数，首条 Ack，次条仅首次 Retry(0)。等待重新投递，三项观测应为 (0,1)、(1,1)、(1,2)，按首字节和次数比对多重集。另用同一值的 JSON 数组、裸 ArrayBuffer 发送，均不得计成功。入站 text、伪造 attempts、批内 ID 重复、后项非二进制均在任何 Ack 前拒绝。注入第二项决定失败，前一项不重做。保留 CF8 派发和未知计数。再将 AlwaysFail 消息送隔离夹具，核对第 4 次尝试之后进入独立死信队列且未回源。真实队列逐项核对，不以本地版本的模拟保留时长计算生产丢失率。

**CF21 / F10。** R2Multipart.cs 绑定同一 R2 工厂，分别记录 create、part、complete、abort 次数和大小。Create 后用新事件恢复，发送 5242880 个 07 与尾 00 ff 80，Complete 一次应回全长 5242883。交给独立读取者检查偏移 5242879 长度 4 及 [7,0,255,128]。在另一会话中止后 resume 仍可能成功，后续写拒绝，不能写恢复完成。测试只给 r2.put 或缺任一分片位，普通 put 的资格不变。完整覆盖取消、回执丢失和独占键交给 F11 复核，F10 无需加载 Providers。

**原生对照复验，2026-12-24。** Node 24.23.0、Wrangler 4.176.0、workerd 1.20261216.1，compatibility_date=2026-12-01。新建独立目录，以入口 probe.mjs 声明 D 为 SQLite DO 类 Cell，R 为测试 R2，Q 的 producer 和 consumer 同为 edge-q，max_batch_size=2、max_batch_timeout=1、max_retries=3、dead_letter_queue=edge-failed。执行 `wrangler dev --local --no-latest --ip 127.0.0.1 --port 39134 --persist-to ./state`。按下面的请求顺序执行，每个变更请求仅一次。

* /tx 的 a 对象先在 storage.transactionSync 中对 storage.kv 写 v=[1]、bad=[0] 后抛错，外面读两者都缺失。再用 Promise.all 两个独立 stub 同时提交，回调有 receipt 则直接返回 duplicate，无则递增 v 并将新值写 receipt。实际 applied 和 duplicate 各一次。换提示读 a 仍为 1，换名 b 为 0。重启同状态，a 仍为 1，未见 bad。
* /send 使用 `Q.sendBatch([0,1].map(i => ({body:Uint8Array.of(i,255,128),contentType:"bytes"})))`，queue 入口按上述决定，把各项写为 R 的 q/正文十进制串/attempts。四秒后读到 q/0-255-128/1、q/1-255-128/1、q/1-255-128/2。/negative 只将 Uint8Array 改成其 .buffer 实测被拒，未留下记录。R2 部分按 [P12](providers.md) 的两次进程复验。JS 结果只证明该本地平台行为，C# 直调与最小事务探针见 [W10](wasm.md)，不能合并成产品资格。

**F10 / E26 的 CPU 归属。** 独立阶段后，`tests/framework/F10/InvocationEvidenceTests.cs` 的组合宿主显式引用 Core、Usage、Usage.Cloudflare、Cloudflare.Runtime 和实际所需宿主适配器，单独的日志接收端不引用 SharpFlare。按 [US-14、US-15](usage.md) 先登记每次 invocation，再提交调用并核对一个保留标记。N 在真实 Worker 事件中验证登记和标记，平台 CPU 缺失必须记 null。另跑 US-14 的受控日志正反例，明确标回放。C 用同一 N 原件及获准的独立日志接收端，核对真实 CPUTimeMs、脚本、事件、部署、时间、覆盖率和唯一标记。w1=3、w2=0 同毫秒乱序且 w1 重放三次的夹具只得两项、总计 3；缺 w1 不可算成 0，批次 CPU 禁止重复分给每条。另交单次失败、冷启动、队列重投与 DO 子调用各自可证或缺测的记录。E26 只收脱敏匹配数、缺测、实际尝试与校正证据，不能把 BridgeStats 或等待时长当 CPU。无远端权限保留 C 缺测并关闭精确归因。

## M4 · 独立消费与证据

用仅 KV、仅回执、仅消息、数据库加 Runtime 四个消费者验证依赖闭包和可达的 JS 导出。按 [WASM](wasm.md) 分列记录每种能力的 BCL、workerd、真实宿主、资源和许可结果。对照手写绑定，记录同样数据的跨桥次数、复制字节、峰值、冷启动、p95 和终止后未释放句柄数。最后一项必须为零。归档 `artifacts/framework/<sha>/cloudflare/M4/` 下的 CF1–CF4、CF6–CF9、CF16–CF21、CF-Assets、F10、SQ 交接摘要和各入口的独立结论。能力掉级时禁用对应入口并回退先前合格的适配版本，不影响纯管理调用或可移植端口。

### CF16 · 新建 Shop 后的首个 Worker 事件

模板先按空替换清单运行。仅在取消和过期夹具启用 eventClock，并按 Design 同步登记 worker 的 clock → eventClock。额外保留源码但撤回登记，要求退出 3 且无 Worker 启动。恢复清单后复跑，再同时撤销源码和登记，原模板须重新通过。

1. M1 冻结 Business 共享编译项、生成入口及下列手工预期。CF16 的真实模板和跨包切片由 W7 联合消费，在空白目录运行 `dotnet kx new Shop --starter worker`，进入 Shop 后执行 `dotnet tool restore`、`dotnet kx build`、`dotnet kx test-slice app`、`dotnet kx test-slice worker`。保留真实 App.StartAsync、App.RequestSlot 和 App.Receipts。检查 explain 的对象客户端依赖 request、clock，业务类只见 ObjectClient 和验证过的 KxContext。无绑定打开空 scope 后首次解析必须 core.input_missing。测试切片以外无测试实现。
2. M2 本地只验手写端口。W7 组合在 `tests/worker/Slice.csproj` 用 SliceCase.Create("worker","receipts",1) 固定时钟，给两个事件各一个独立 Runtime 端口，使用真实 ProviderMap、R2Store 和业务入口。槽 receipts 只准 r2.head。预置 A/orders/o1 为 [0,1,2]。A 查 o1 为 3，B 查 o1 为 null。A 和 B 交错，挂住 A 再取消，B 仍能完成。验证一次启动、每个已准入事件一个 scope、每次只取一次 bucket。新事件访问旧包装报 cloudflare.expired，旧端口新增调用数 0。替换 IClock 为同键 Singleton，核实标准时钟退让。最后 Complete，等待释放。
3. M3 在宿主适配测试依次删去 OBJECTS、改成 KV、给相同对象登记两个槽、仅有读取权却调用创建。分别验证缺绑定、类型或身份不符、权限越界在实际派发前拒绝。改以另一已登记的测试 bucket 实例覆盖资源映射，业务源码及 logical key 不变。让单例保存上一事件门面作为负例，应被错代测试捕获。联合 P9、W7 再走真实产物，记录桥调用、退回和清理次数。
4. M4 独立发布先验只读入口，按完整资格另开创建权限。重建 Worker 后只从已持久化对象重读，缺失的绑定不可降级到本地。回退时先停对应操作，等待活动事件清理，再恢复上一个已核验的绑定表及包。宿主集成与部署分别归档，模板切片不能授予真实环境资格。

W7 逐文件比较两个 Compile 集合与内容，删掉 Worker 链接且仅引用 Shop，直接调 internal App 应报 CS0122。恢复链接改为 Worker 自写 SizeAsync，即使 3/null 一致仍因输入来源不一致失败。web 扩展按 W8 锁建，隔离 workerd 先挂起 revision=7、limit=5 的 A，再启动 revision=8、limit=6 的 B，取消 A。B 的检查与业务只见同一份 8/6，A 无第二次读取，源各读一次。部署控制另测两条 RPC major 并行，新 Region 只在 v2 必需，原 major 原地修改禁止发布。停新写、结算在途后回到能读 v1/v2 的合格业务资产并以 revision=9 发布，旧读路径和已写 v2 均可读，禁止复用旧事件。

### CF17 版本内读取与能力降级

1. M1 在 `tests/Kx.Cloudflare.Runtime.Tests/SectionTests.cs` 准备两个槽，只有 A 提供 ICfR2Section。即使 A 通过 section 也不能推得 range。B 缺接口、A 撤回 conditional_read、旧事件句柄、起点等于全长、空标签逐个拒绝，底层 Get 计数保持 0。新开合法 A 请求验证能力只绑定本次事件。
2. M2 在 `src/Kx.Cloudflare.Runtime/ICfR2Section.cs` 和 `src/Kx.Cloudflare.Runtime.SharpFlare/R2Section.cs` 接线。记录同一 get 同时具有正确标签、偏移与长度。伪响应分别改起点、长度、标签、全长，或删除 range。均须 cloudflare.malformed、关闭一次、交给消费方的字节数 0。普通 Error 即使含 range 字样也只报 transport，错误后补查次数 0。
3. M3 验本地桥，M4 用发布的 N 消费者重放，F11 在获准云列重放下列夹具。每个阶段独立归档能力快照、传入选项、响应区间、有效字节、调用和关闭次数。若桥丢任一字段，移除 section 后重跑 CF16，必须仍能查询大小。不将独立 JS 结果标为 C# 桥资格。

**2026-12-24 本地实测。** Wrangler 4.176.0、workerd 1.20261216.1、compatibility_date 2026-12-01，独立本地桶两轮。每轮先写 A/receipt=[0,1,2,3] 并保留返回的原始标签 e。用 `get(key,{range:{offset,length:2},onlyIf:{etagMatches:e}})` 做原生边界探针。offset=1 返回全长 4、区间 (1,2)、[1,2]。offset=3 返回区间 (3,1)、[3]。offset=4 仅抛普通 Error，自有字段只有 stack、message，没有结构化越界码，故该本地组合关闭通用 range。三种偏移换成 B/receipt 均为 null，换错误标签均给元数据且无 body。覆盖为 [9,8,7,6] 后，偏移 1 以旧标签仍无 body，以新标签读 [8,7]。产品 `GetSectionAsync` 对尾片只传裁剪后的长度 1，偏移 4 不派发。

### CF-Assets · 包和事件均以入口为准

1. M1 在 `tests/Kx.Cloudflare.Runtime.Tests/Assets/` 只引用 Runtime，构造所有公开接口的签名替身。运行时端口不引用 Core、Cloudflare.Abstractions 或任何 SDK，直接编译 ID1Commands 必须失败。CF9 同时从 `PK.Cloudflare.Runtime` 的最小端口消费者输出还原清单，交 F39 只读核对。仅数据库组合需要 SQL 项目，其他入口并行。原 CF5、CF10–CF15 测试和对应源码对照全部移到 [Management](management.md)，不并入 N/C。
2. M2 由 `src/Kx.Cloudflare.Runtime.SharpFlare/` 固定对上游 SharpFlare 0.2.1 和 Runtime 的引用。为每个 Kx 薄桥生成符号与操作表。按 Design 的槽和资格交集生成清单，逆序输入必须逐字节相同。删除必需项、引入未授权槽、符号签名冲突或混入旧摘要各拒绝一次。不得因某种绑定被 SDK 声明而导出入口。
3. M3 在 `tests/Kx.Cloudflare.Runtime.SharpFlare.Tests/Assets/` 由隔离项目比较最小 fetch、KV、回执、队列、仅数据库和回执加数据库。最后两项留到 F10 在 SQ-BRIDGE 通过后联测，分别断言 SQL 独占、两套绑定并存。与 [W8](wasm.md) 用同一构建锁和基线比包、事件、ABI、绑定及实际调用。逐项删除 queue、DO 和 D1 后干净重建及复用输出目录重建，结果一致。KV 只保留 fetch 与 kv.get，queue、scheduled、tail 和 DO 入口为零，KV 读取一次，其他操作派发零次。
4. M4 对 F10 归档实际还原图、选取表、SDK 基线差异和每个入口的正反运行结果。单包合同实验中用 SDK 11.0.101 和隔离 NuGet 源构造同图空壳，Runtime 只还原自身，R2 适配还原 Core、Providers、Providers.Cloudflare、Cloudflare.Runtime，强行在两者中编译管理端类型均报 CS0246。该实验仅覆盖依赖传播，Worker 与真实绑定必须单独执行。

CF18–CF21 逐包归档 F10 所需的正反向量，另存真实门结果。分别安装只用路由、只用同步事务、单条队列、二进制批与分片的隔离消费者。只用路由时不得出现 SQL 或事务回调；只用事务时不得出现数据库或其他业务依赖。资格撤回先阻断相应新调用，等待已发结算并封存未决记录，旧版本不能解码时维持停写。workers-rs 0.9.0 对照提交的根 LICENSE 与 worker/Cargo.toml 均为 Apache-2.0，workerd 为 Apache-2.0，SharpFlare 0.2.1 为 MIT。只取行为与测试边界，不复制代码、工具或测试，不引入 Rust 依赖。

## 上游行为与实施映射

唯一主参照为 SharpFlare 0.2.1 的 [CfEnv](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare/CfEnv.cs) 和 [DesktopTestingFakesTests](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/DesktopTestingFakesTests.cs)。保留公开绑定与入口约定，单独施加租约、精确字节及权限检查。仅对 SDK 缺口使用 workerd 的协议用例做补充对照。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [CfEnv.TryGetVar 与 TryGetSecret](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare/CfEnv.cs#L89-L116) | [FakeCfEnv_And_FakeCfExecutionContext_CaptureVarsWaitUntilAndKv](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/DesktopTestingFakesTests.cs#L34) | `RuntimeBindings.Environment` 和 `Kv` 区分命名清单和空值。变量、秘密不能共享允许列表。 | CF1 清单交集拒绝，TTL 59 零派发，60 原样传入。 |
| 2 | [CfQueue.SendBytesAsync 与 SendBatchAsync](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare/Bindings/CfQueue.cs#L136-L178) | [FakeCfQueue_TracksSentMessagesAndIncomingAckRetry](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/DesktopTestingFakesTests.cs#L131) | `ICfQueue.SendBatchAsync` 仅在 bytes 语义成立时启用。Delivery 独立跟踪每条决定。 | CF2 切片读出 [0,255]，发送一次，Ack(A) 与 Retry(B,5) 不互相覆盖。 |
| 3 | [CfDurableObjectStorage.GetAlarmAsync](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare/Bindings/CfDurableObject.cs#L823-L859) | [FakeCfDurableObjectNamespace_RunsRealDoClassKvSqlAndAlarm](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/DesktopTestingFakesTests.cs#L180) | `RuntimeBindings.Alarm` 使用同对象单闹钟，`Scheduled` 保留原始事件调度时间。 | CF3 依次读取 100、200、null，同一 Cron 时间重复到达产生相同调度键。 |
| 4 | [CfAi.RunStreamAsync](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare/Bindings/CfAi.cs#L150) | [FakeCfVectorizeIndex_RanksMatchesByCosineSimilarity](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/DesktopTestingFakesTests.cs#L155) | `RuntimeBindings.Ai` 分离模型和检索路径。相似度替身只测路由，Gateway 必须有独立实测能力。 | CF3 缺模型仅允许合法检索，缺 Gateway 参数支持时模型调用 0 次。 |
| 5 | [CfDurableObjectSqlStorage.Exec](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare/Bindings/CfDurableObject.cs#L549) | [testDurableObjectWorker](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/run-integration-tests.mjs#L290) | `RuntimeBindings.DisposeAsync` 终止请求，入口另关数据库租约，数据库事务借用 SQ-BRIDGE 已验证的同步入口，补充跨代访问反例。 | CF4 / F10 旧对象零调用，写入 8 后抛错，重建只读到 7。 |
| 6 | [CfServiceFetcher.FetchAsync](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare/Bindings/CfServiceFetcher.cs#L95) | [testServiceBindingsAndWebSocket](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/run-integration-tests.mjs#L355) | `RuntimeBindings.Service` 只允许固定 origin，`Socket` 增加附件与重新授权。原生 echo 不证明可休眠。 | CF6 1024 字节附件可往返，1025 零调用，中断响应只释放一次。 |
| 7 | [WorkflowImpl.create、InstanceImpl.sendEvent](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/cloudflare/internal/workflows-api.ts#L52-L123) | [workflowsApi](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/cloudflare/internal/test/workflows/workflows-api-test.js#L36-L158) | `ICfWorkflow.StartAsync` 和 `SendEventAsync` 只桥接显式部署的 v1 负载，状态与终止独立观察。 | CF7 / CF9 字节 0、255 对应 AP8=，未知版本不推进，未知状态不得当作成功。 |
| 8 | [CfQueue.SendBatchAsync](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare/Bindings/CfQueue.cs#L151) | [bytesBodies、bufferDetachment](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/tests/queue/calls.js#L937-L1020) | `RuntimeBindings.Snapshot` 单列复制、字节、提交和首次完成，拒绝以派发数推算账单。 | CF8 两条共六字节，Dispatches=1、Completions=1、Copies=2、Unknown=1，最终无存活句柄。 |
| 9 | [CfBodyStream.ReadChunksAsync](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare/Http/CfBodyStream.cs#L72) | [testHelloWorker](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/run-integration-tests.mjs#L99) | `ICfBody.ReadAsync` 在原生 SSE 消费路径增加单读者、空片跳过和片内偏移。 | CF9 输入块 0、3、1 且缓冲长度 2，读出 2、1、1、0；旧包装复用失败。 |
| 10 | [CfEnv.GetBucket 与 GetRequiredBinding](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare/CfEnv.cs#L136-L154) | [DesktopTestingFakesTests.FakeCfR2Bucket](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/DesktopTestingFakesTests.cs#L73-L105) | 模板把固定槽的同一 Bucket 引用交给 RuntimeBindings，再按当前租户取得对象客户端，禁止在根缓存 | CF16 取消 A 不影响 B，旧包装新增调用 0 次 |
| 11 | [r2-bucket.c++ 的 preconditionFailed](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/r2-bucket.c%2B%2B#L791-L827) | [r2-test.js 的 rpc-conditional-metadata](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/tests/r2-test.js#L831-L851) | 只为已知大小、精确标签、合法起点授予条件分段读取，通用范围仍需结构化越界证据。 | CF17 读旧标签不交付新内容，错误文本不决定区间。 |
| 12 | [按导出决定入口](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare.Sdk/Tasks/GenerateSharpFlareWorkerTask.cs#L116-L132) | [Execute_FetchOnly_OmitsUnusedHandlersAndDurableObjects](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/GenerateSharpFlareWorkerTaskTests.cs#L160-L180) | 宿主按入口导出并核对薄桥、绑定与包清单，额外检查增量构建残留。 | CF-Assets 仅 KV 时查不到队列、数据库、管理入口或桥。 |
| 13 | [transactionSync](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/actor-state.c%2B%2B#L746-L790) | [回滚与嵌套](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/tests/sql-test.js#L792-L871) | AtomicObject.cs 只开放单级同步子租约，要求失败越过回调。 | CF18 两行同回滚，重启后只见已确认值。 |
| 14 | [get_by_name_with_location_hint](https://github.com/cloudflare/workers-rs/blob/c578afc352a49dc518fb482ffa77b687855777ee/worker/src/durable.rs#L157-L180) | [命名对象提示](https://github.com/cloudflare/workers-rs/blob/c578afc352a49dc518fb482ffa77b687855777ee/test/tests/durable.spec.ts#L111-L124) | ObjectRoute.cs 复用已有无提示调用，额外选项逐槽审核。 | CF19 提示不改逻辑归属。 |
| 15 | [send_raw_batch](https://github.com/cloudflare/workers-rs/blob/c578afc352a49dc518fb482ffa77b687855777ee/worker/src/queue.rs#L681-L717) | [发送两项](https://github.com/cloudflare/workers-rs/blob/c578afc352a49dc518fb482ffa77b687855777ee/test/tests/queue.spec.ts#L31-L56) | QueueBytes.cs 保留一批一次，改用二进制视图。 | CF20 两帧不转文本。 |
| 16 | [retry_with_options](https://github.com/cloudflare/workers-rs/blob/c578afc352a49dc518fb482ffa77b687855777ee/worker/src/queue.rs#L224-L245) | [失败后第二次投递](https://github.com/cloudflare/workers-rs/blob/c578afc352a49dc518fb482ffa77b687855777ee/test/tests/queue.spec.ts#L93-L133) | 逐条结算，不依赖上游样例的静态内存。 | CF20 只重试第二条。 |
| 17 | [resumeMultipartUpload](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/r2-bucket.c%2B%2B#L1221-L1226) | [失效上传](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/tests/r2-test.js#L1768-L1791) | R2Multipart.cs 每次重新取得临时包装。 | CF21 恢复包装不证明上传存在。 |

先做 1。2、3、4、7、9、12 可按独立契约并行。5 等 SQ-BRIDGE，6 等 9，8 等 2。10 和 11 先各验模板与对象端口，再接真实宿主。薄桥失败只关闭相应 operation 并保留旧资格列。已知版本的读取证明不能扩大到任意范围。
