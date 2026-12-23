# Kx.Harness · 实施与 TestSpec

查阅 Plan 的 Python 调度结果与锁定的 Design `docs/framework/harness.md`。以下为未来实现和行为验证规格，文档检查不产生运行证据。

```sh
python3 eng/ci/schedule.py --module harness
```

## M1 · 状态机契约与反例

**HA-15 / HA-16 对话消费者** 主包冻结 Assistant、Turn 和 Assistant.CommittedTurn。桥另冻 DurableAssistant、IRunRegistry、Registration。空项目手写定义表，另备 [KxAgent("cart",1)] 声明以供 M2 对照，暴露 cart 和 subtotal，固定 run 键 ID 源、脚本计数和独立 store。保留未调用清单和客户端实际可见的消息。

* 固定 `src/Kx.Harness/Contracts.cs`、`tests/Kx.Harness.Tests/Fixtures/` 和 `tests/consumers/Kx.Harness.cs`。主包只依赖 Core、AI、Streaming。先以静态假 Driver 保存每轮的输入、预期 Intent、Event、Snapshot 和未调用名单。首个脚本为用户输入 → prepare → model(Calls) → tool(sum) → prepare → model(Completed) → commit，断言每次只产生一个意图，接受 commit 前不得交付最终结果。
* HA-01 租户 A/B、主体 a/b、Agent x/y、Session=s 交错写入，八个分区各自只有自己的消息。无身份、过期授权、只换租户或主体的恢复、从另一个 RunId 接续 cursor 都拒绝且无读取泄漏。版本 2 不得解释为 1，旧版本仍有匹配处理器时走旧定义。
* HA-02 固定历史三轮，其中第二轮含一个工具请求与结果，8 条参考材料。以假策略每条 1 token，将输入空间依次缩到只能放两轮、最后一轮、当前必需项，断言先按逆序丢参考，再整轮删除，永远不拆开调用与结果。把摘要完成前的 Revision 从 5 推进至 6，旧摘要被丢弃。两个同修订的新请求至多一个提交，另一方 harness.conflict 且不重做工具。

### HA-18 · 三份可独立交付的程序集

- M1 主包在 AgentWire.cs 加 ReadTool 与 ToolBinding，冻结 IntentValidator、Validate 与 ValidateResult，不泄露 AI 类型给后两个桥。持久桥签名固定 IntentGuard、CheckedEffect、IRunGrants 与 RunGrant。`src/Kx.Harness.Approvals/` 单独建同名项目，显式引用 Harness、Harness.Execution、Execution、Reliability、Core 和 Messaging。`tests/Kx.Harness.Approvals.Tests/` 与 `tests/consumers/Kx.Harness.Approvals.cs` 只读这些公开契约。冻结 ApprovalBridge、IApprovalAccess、Decision、PendingAction、PendingPage 和 ListPendingAsync，不引模型 SDK。所有项目均打开 DisableTransitiveProjectReferences。
- M2 主包以手写表真实运行 IntentValidator。M3 持久组实现 IntentGuard.cs，按 E05 双读和复验身份。CheckAsync 在 NeedsReview 必须拒绝，VerifyReceiptAsync 在 Waiting 也必须拒绝，后者成功不能拿到执行上下文。普通运行无批准时仍经 Guard。审批组并行用固定作业、对象桩与时钟实现 ApprovalBridge.cs、ApprovalWire.cs、ApprovalSweep.cs、ApprovalVerifier.cs。逐个调用表驱动 SendAsync、ListPendingAsync、DecideAsync、ReconcileReceiptAsync、SweepAsync 与 VerifyAllAsync。未安装审批包时 HA-16、HA-17 正常，部署含需审批工具、缺失规则或仍有 Pending、Allowed 的旧版本必须拒绝。检查普通执行包无引用审批桥。卸载前按原版本结清审批与信号，保留核对证据。
- 迁移保留 HA-04、HA-06、HA-08 的纯状态机和普通恢复在原工程。上述用例的审批部分、HA-10 的 Pending 落盘、HA-12、HA-13 和 HA-14 的审批子键恢复全部转入审批套件。HA-10 的原始 checkpoint 授权复验在持久组单独运行。HA-07 仍用普通工具验证订阅断线不取消。禁止新增 Execution 等待状态、改变原快照或复用审批人为业务主体。
- M3 先以本地目录和受控端口验证，F24 另跑持久组合。待本域与 MCP 的 M3 完成，F38 用 MC01 至 MC05 的真实 SDK 加进程内服务替换目录。只在组合夹具引用 Kx.AI.Mcp。两路都以 sum(2,3) 冻结原键，批准一次，重放历史与同版本重复批准，Pending、approved、signal 各唯一且工具物理执行仅一次。第二次命令改为拒绝、换版本或换身份，不得再次执行。另建新运行，在批准后派发前撤掉原主体委托，工具 0 次。保持授权但把远端第二页换成同名异构定义，工具仍 0 次。脚本返回 input_required 时绝无自动批准或续调。已发送工具后丢确认，再创建新桥并扫描，只有原键进入核对，绝不再发。将“按原记录绑定”变异为“从审批人请求中重新构造工具载荷”，必须在字节或调用次数上检出。
- M4 分别归档本地、普通持久、审批三份发布物。联合门另存审批加 MCP 发布物。普通前两者不能含审批桥、审批扫描器或 MCP。第三份无 MCP 即可恢复审批。第四份依 F38 只认实际支持组合，禁止拿 F24 的本地工具结果为远端能力背书。

## M2 · 主包独立推进

Assistant.cs 实现 HA-15。首问 s7、修订 0、预算 (2,1,0,2048,2000) 返回 6 和修订 1。两次准备共加载一次，模型两次，工具和追加各一次。换 scope 再问时能读首轮，换主体读不到。携修订 0 的旧请求冲突且调用数不增加。追加 CAS 失败不得交付 6，缺可信计数时拒绝派发。去掉计数器或再套 SDK 循环必须能检出。

1. `AgentMachine.cs`、`FrameStack.cs`、`SnapshotCodec.cs` 负责纯状态转换与 HA-03。模型连续提出两个工具，给第一个成功回执后重启，只剩第二个。第一个回执重放、给错键或把工具结果塞进模型槽报 harness.stale，原快照逐字节不变。给第二个打断点，重启后恢复同一逻辑键；相同输入、相同固定时钟得到相同编码。终态不能再发意图。
2. `AgentDriver.cs`、`LocalAgent.cs`、`SessionPolicy.cs` 独立实现 HA-02/06。固定 A、B 两个钩子，成功轨迹为 Before A、Before B、工作一次、After B、After A。B 拒绝则无工作，仅 After A，After 抛错不重发。预算 100，可信上界 60、输出预留 20、实测 50+10，剩余 40；未知时剩余 20，实测 61+10 则 harness.overrun。Decisions=1 且工具返回后要二次模型时不得出网。子任务链超过三层、循环 A→B→A、模型增添工具名、过期截止一律拒绝。子帧无父记忆，完成后的文本仅放回原调用槽。
3. `src/Kx.Generators/Features/Harness/` 和对应 `tests/Kx.Generators.Tests/Features/Harness/` 负责静态注册。重复键、带参数方法触发 KXHARNESS001/002。合法输入与手写注册的输出、顺序、故障一致。改变一个无关工具不得重新发射 AgentTable。主包发布物不包含编译器。

## M3 · 持久桥与恢复

在 Kx.Harness.Execution/DurableAssistant.cs 实现 HA-16。用 q17 在创建登记后和调度提交返回前分别终止，重建实例以完全相同输入补交，断言同一 JobId、原始 Due、一个作业。换问题复用 q17 报 harness.conflict。断开订阅不影响 Waiting，未知回执进入 NeedsReview 且不再发模型。核对后提交新修订 2，再提交修订 3。重读旧 JobId 必须只给修订 2 的原文。撤权后读会话 0 次，缺已提交记录时报 harness.snapshot。关闭传递项目引用编译桥，禁止桥直接使用 AI 的 Message。主包单测把修订 3 的历史冒充 2，或把末条换为 Tool、空文本、有待执行调用的 Assistant，全部报 harness.snapshot。

* `src/Kx.Harness.Execution/` 下独立写 AgentStep、AgentEffectSink、对象封装和事件读取，配套 `tests/Kx.Harness.Execution.Tests/`、`tests/consumers/Kx.Harness.Execution.cs`。单独关闭传递项目引用（DisableTransitiveProjectReferences=true），核对 Streaming、Messaging 均直接声明。分别移除其中一项，StreamEvent 或 SubmissionState 必须解析失败。接入 Execution 的单步定义和 Reliability 的 Relay，禁止再建租约系统。HA-04 分别在步提交前、提交后发送前、供应商成功后确认前、确认后 Signal 前、Signal 后下一步前强制重启。逐点检查当前检查点、Outbox 行数、租约、对应业务回执和 AgentEvent.Number。只有同键去重能力已登记且未过有效期的操作可安全重投；普通模型或未知工具结果停在 NeedsReview。只收到队列入队确认不得前进一步。
* HA-05 32767 原文字节加封装恰好内联，32768 原文字节改用引用；读回损坏、对象缺失、身份不符、快照未知版本或缺字段均不产生工具调用。更改程序集版本但保留数据 schema 时可读旧快照。先写对象后事务失败，只留未引用对象；重启读取最后已提交版本，不发射旧写者的事件。模拟外部副作用已发生后调用取消，保留待核对键，禁止再次派发或报告自动撤销。
* HA-06 审批持久化。时钟 1000，运行截止 4000，授权截止 3000，审批截止 2000。写 Pending 后丢失唤醒并重启，1999 扫描无动作，2000 扫描或稍后定时补扫得到 Expired、一个原键的 core.deadline_exceeded 信号、工具 0 次。并发批准与补扫在 2000 都只能判到期。同次判定含明确拒绝时优先 harness.denied。分别在批准、拒绝、到期 CAS 提交后且 Relay 运行前强停，重启后每个分支只有一个对应的 approved 或 signal 意图。1999 已批准但到 2000 才派发仍为 0 次工具调用；再把授权截止提前到 1500，验证 Due 随之提前。有效期内已发送却丢失结果时，重复扫描和批准都不能发第二次，核对后只用原回执唤醒一次。
* HA-07 / F24 订阅者取得第一项后在工具发送时断开，主运行仍在 Waiting。供应商成功后丢失回执，重启后只做核对；带证据恢复后发出的下一个业务请求只能是后继操作。持 cursor 新订阅，Sequence 从 1 开始，Number 严格大于旧值。无 cursor 从首项重读。伪造跨用户 cursor、超前位置或过期位置必须失败。主动取消订阅和调用调度器 Cancel 分别断言。
* M3 使用确定性原子端口替身，禁止依赖上游完整发布。在 F24 等 Reliability.M3 结案后，以本地真实 SQLite 和 workerd 的 DO 存储各重放一次故障矩阵，逻辑键、最终会话修订、输出和事件顺序一致。外部模型和工具用固定应答，避免把网络采样误差引入恢复判断。

### HA-08 · 按字节接续

输入行使用不带尾 LF 的 UTF-8，内联封装前置单字节 0x00。第一行是 Start，第二行是准备阶段被拒绝后返回的 Result，第三行是应用回执后已提交的检查点正文。固定 tenant=t、subject=u、时钟 1000、可用定义 a/v1，初始时间预算无额外收紧。

```jsonl
{"session":{"agent":"a","sessionId":"s"},"runId":"00000000000000000000000000000001","version":1,"expectedRevision":"0","input":{"role":"User","parts":[{"kind":"Text","value":"Q","id":null,"name":null}]},"limit":{"decisions":1,"calls":0,"depth":0,"tokens":"100","deadlineUnixMs":"2000"}}
{"operationId":"h.00000000000000000000000000000001.1","payload":"","errorCode":"harness.denied"}
{"schema":1,"tenant":"t","subject":"u","session":{"agent":"a","sessionId":"s"},"runId":"00000000000000000000000000000001","definitionVersion":1,"revision":"0","phase":"Failed","remaining":{"decisions":1,"calls":0,"depth":0,"tokens":"100","deadlineUnixMs":"2000"},"frames":[],"pending":null,"nextNumber":"3","events":[{"number":"1","phase":"Preparing","operationId":"h.00000000000000000000000000000001.1","code":null},{"number":"2","phase":"Failed","operationId":null,"code":"harness.denied"}]}
```

三段正文依次为 286、96、493 字节，均不含封装字节。Begin 必须只发一次 prepare，先持久化 Wait 后销毁实例。以第二行恢复，预期 Fail、无下一意图、模型 0 次、会话写入 0 次，快照与第三行按字节一致。从 `00000000000000000000000000000001.1` 读取只有 Sequence=1、Number=2、Kind=harness.failed。将 nextNumber 变为 "2"、pending 设为对象、事件倒序、增加键、截断 UTF-8、把外层 Schema 改为 2，应在副作用前拒绝。外层 `01 6f 62 6a 31` 指向 obj1，预置其值为第三行，结果与内联完全相同。空引用、未知前缀 02、跨主体对象均不得读取正文。

从尚未 Apply 的 Waiting 样本另行分叉，提交有效 Signal，再部署 a/v2，一次保留 v1，一次卸下 v1。前者只使用旧处理器，后者停在 Paused。会话影子分区写完前插入并发修订，验证指针 CAS 失败、原版仍有新消息。丢失一个 Result 或去重映射时不允许迁移成功。

### HA-09 · 状态接续和用量联合回放

1. 在 `tests/Kx.Harness.Tests/SessionPolicyTests.cs` 令未压缩首轮顺序为 System、历史 User/Assistant、参考 User、当前 User。策略每条 10，Window=50，MaxOutput=10，availableTokens=40。删参考后仍需 50，整轮历史也删，最终上界 20。随后工具回复后重新 prepare 必须保留当前 User、Assistant(Call)、Tool(Result) 与 System，已删消息不得重新出现，预算不足时模型调用数不增加。
2. 在 `AgentMachineTests.cs` 首轮 prepare.1 获未知回执，事件 2 为 Suspended 并保留 .1。以原成功回执恢复，事件 3 为 ModelPending，Intent 和 Request 同为 .2。连续两次恢复同键第二次得 harness.stale。初始 Tokens=100，上界 60，MaxOutput=20，实测 (50,null,4)，剩 30；Input 总量包含缓存，不得再扣 4。派发时刻 1000，回执落地后停止，时刻 2000 再消费。持久路径以 CompleteAtAsync 禁用实时写入。外部 CreateObservations 投影输出 null、输入 46、命中 4，三条 AtUnixMs 均为 1000。输入落库后确认位写入前中断，恢复跳过已确认输出，输入 Duplicate，仅命中新写。M3 到本地投影和确认位桩为止。E17 另用 F21、F22、F23 的真实导出与计量路径使导出同时失败，按原键统计 output、input、cached 写尝试 1、2、1，模型仍 1 次，已确认三项再消费写入增量为零。若实测 61+10 仍保留实际观测且没有后继调用。
3. 在 `tests/Kx.Harness.Execution.Tests/RecoveryTests.cs` 分别强停于子帧压入后、弹出前和父提交后。父历史 1 次读取、子历史 0 次，子文本只能写入匹配的父槽，深度 1→0→1，调用数减一。两轮提交分别返回 6、7，按第一轮 RunId 恢复只得到修订 6 的答复。以修订 7 伪造第一轮确认不得发布 Completed。重复保存同一大回执取得同一 ID。把角色 result 换为 intent 重新引用时类型校验失败。cursor 恰等水位无输出，前导零报 harness.cursor。
4. LocalAgent 并发重入报 harness.busy。工具派发中取消后 LastState 保留 ToolPending，调用者改写返回数组不影响二次读取。确认未发后 Apply(harness.cancelled) 进入 Cancelled；无法证明未发则不得走该分支。审批扫描分别注入 ready、leased、needs_review、Accepted 无结果和最终回执，仅最后一种推进，原模型和工具均无新增请求。

### HA-10 · E05 持久审批接线

在 `tests/Kx.Harness.Approvals.Tests/ApprovalBindingTests.cs` 组装受信分区、可撤销委托源、IJobAccess、强读作业库、对象存储与批准外层 Sink。固定 E05 的 RunId 末位 1，Agent a/v7，Job 协议 v1，原键为该运行的第 3 个意图。按 [AI-03](ai.md) 的 schema 构造 callId=c1、Name=sum，参数 `{"X":2,"Y":3}`，返回 Result.Value 必须为 `{"Total":5}`。E05 使用会记录一次不可重复效果的远端测试工具，固定 ToolMode.Uncertain，批准后实际工具不复用键。另以 Pure 版本只作无外部效果的本地对照，两个注册清单分开。先执行一次小状态与内联意图，再用上一轮的 32768 个 ASCII 字母 h 的历史文本和 32768 个 ASCII 字母 d 的 Tool.Description 使检查点与意图各自转为引用。使用手写目录，模型为受控本地测试适配器，Window=65536、Tokens=65536、MaxOutput=128、该适配器给出的每次输入上界固定 48000、实际 12000，输出 32。其余 7 行成功轨迹使用短样本的独立预算。两次使用独立夹具。逐次记录不含正文的调用顺序和计数。

1. 分区定位 → Resolve → send 授权 → ReadStatus → ReadCheckpoint → 展开 state → 比对 pending → 展开 intent → 再读 Revision → Pending CAS。内联对象读取 0 次，双引用各读取 1 次，审批记录固定 v7，未批准工具 0 次。运行请求截止 4000，原授权 3000，Start 和快照均为 3000，审批截止 2000，当前时钟 1000，短 Tick 截止 1001。新建 Pending 的 ApprovalDeadlineUnixMs 与 DueUnixMs 都是 2000，时刻 1100 用新上下文仍可批准，合法派发只返回一次 5。重启后将授权缩短到 1500，1500 派发应为 0 次，不能等待 30 秒复查后再判断。
2. 依次更换分区、主体、RunId 末位为 2、撤销委托、把序号改为 03，均无检查点或对象读取，无新增审批。给权限正确的任务依次返回 null 检查点、schema=2、错误定义 v1、错误 pending 键、目标或 ReusableKey，均不读取 intent。替换意图引用为其他主体对象、篡改 sum(2,7)、把剩余截止改为 4000 或只改审批记录截止，不得获得更长权限，工具 0 次。
3. 两次 ReadStatus 之间提交取消、替换 Revision 或暂停，旧快照不可触发审批。另在 approved 派发前撤权，禁止用旧批准继续执行。短 Tick 在读取中超时，原键下一次核对仍受绝对截止 2000 限制。把扫描 Due 改为 31999 但保留批准有效期 2000，于 2000 派发仍拒绝。短窗只断言拒绝及物理调用数。已发未确认的恢复另起一组，使用 HA-12 的 90000/120000 毫秒窗口。1100 批准，重复唤醒和审批只核对原键，31100 恢复扫描，授权仍有效，确认原结果 5 后仅推进一步。

4. 根 a/v7 和子 b/v7 都有 sum，前者免审、后者需审。在 b 的槽停机重启，只能得 FrameAgent=b、Pending 一项、inner 零次。依次改子 schema、父当前槽或子 index，均报 harness.snapshot。只将批准后的 Cancel 提交提前至首次 ReadStatus 之前，两读即使同版也不得发送，最终按 HA-13 走 Cancelled。
5. HA-18 从零作业信息、仅审批人身份打开 ListPendingAsync。第一页候选只有 Allowed，limit=1，Items 为空且 Next 非空。续页读到未到期 sum 一条，按返回键和版本批准两次，只有一条 approved。未获 list 授权零读，只有 list 无 decide 零写，换租户读不到原条目。并发过期后旧页不得批准。F38 用相同读法换入远端目录，原定义批准只发一次，换 schema 零次。
6. 把 sum 的成功结果加入长字符串使封装超过 32768 字节。Accepted 指向另一运行同名同槽的对象、原运行错角色对象、错 Id 的结果、harness.unknown 分别只保留 Allowed 并报警，signal 零条。独立正确对照展开原引用一次、Settled 保存原封装、唯一 signal。核验者撤权时对象零读，取消后已发结果仍需受权核验。

### F24 · 审批与定义恢复断点

- HA-11 `SnapshotCodecTests.cs` 用末节短样本，另设 Tokens=110、首次实测 30+5，其余不变。两库事件 3 都剩 75，逐库对照连续运行与此处冷启动。工具各一次，事件 4 的 prepare.4 使用 availableTokens=75、后继键 .5。首项原 Start 分别为 100、110，逐库冷热 Intent.Payload 逐字节一致。删根 initialLimit、子帧改非 null、余量大于原值均报 harness.snapshot。
- HA-12 `ApprovalRecoveryTests.cs` 原键 k 不可重放，1000 领取，审批截止 90000，运行及授权截止 120000。Pending 提交后、原 Relay 确认前断电，31000 到期并轮询为 NeedsReview。32000 ReconcileReceiptAsync 后 Job Waiting，事件仍为 3，Pending 一条，工具和信号均 0。33000 重新验权批准，工具返回 5，仅一次 Signal(k) 推进事件 4。删首次 Operation、换原封装、伪造单次证明均保持待核。另组在原租约内 2000 并发拒绝，signal 已入列但首次预检不领取，attempt=fence=0。31000 原键转待核，32000 核清原键，分别在 Resolve 前后断电。重启补到 Accepted/null 且 Waiting 后只交付一次拒绝，原等待键进入失败，工具 0 次。
- HA-13 同夹具批准后令 approved.k 永久 NotSubmitted(harness.denied)，在 Allowed 到期后重启并双扫描。工具 0 次，仅一个 signal.k，Settled 的 Due=null，未取消 Job 为 Failed/harness.denied，另加取消的分支仅 Cancelled。换成 SubmittedUnknown 后无 Signal，仍保留 Allowed，只有覆盖全部尝试的未发证明 Resolve 为 Dead 后才走相同收尾。让批准在 89999 预读、90000 存储判钟，应 Expired，零批准子意图。
- HA-14 `RecoveryTests.cs` 并排运行 a/v1、a/v2，共用 harness.run/1、advance、Schema=1。旧版在 prepare 回复已 Signal 后仅卸载 a/v1。旧 Job Paused/execution.incompatible，模型 0 次、Attempt 抵回、输入和 Prior 原字节不变，v2 照常推进。恢复原定义并 Resume，仅签发一次 .2。换成工具回执已确认的断点则只签发 .4，工具累计一次。仅篡改根版本使其与登记不符报 harness.snapshot，不走暂停。再将授权、运行截止均设为 600000，时钟从 1000 开始。让 v1、v2 共用 harness.model，v1 的 .2 已入列尚未领取时卸下 v1。间隔 30000 连续 Pump 八轮，v1 保持 Paused，原键 attempt=fence=0，无模型调用，v2 正常发送。恢复原版本、Resume、到达下个 due 后 .2 仅发送一次。按 HA-04 的 M3 替身与 F24 实库分别复验。

### HA-17 · 断线后恢复状态显示

- M1 在桥的 `RunProgressTests.cs` 固定旧运行和稍后提交的新运行。M2 在独立消费者中用手写 JobView 替身固定只读调用次数，不给主包引入 Execution。M3 在桥的 DurableAssistant.cs 复用 ReadAsync 的受信登记查验，将 GetProgressAsync 的状态读取与结果读取分开。主包不增加 Execution 引用。M3 固定旧运行在 Waiting、NeedsReview、Completed 三个独立检查点重复打开新请求，每个检查点查两次，得到同一 JobRevision。每次各一次登记查阅、版本授权和受权作业读取。会话、快照对象、模型、工具、审批请求、效果派发和事件写入各 0 次。完成后改用 ReadAsync，只返回 HA-16 的旧轮结果。
- M4 分别在批准前和工具回执未确认时杀进程。新进程第一步只取进度，绝不重跑。已登记无作业行报 harness.pending，权限撤销或错误租户不查作业。用旧运行 ID 读取另一条作业行时必须拒绝。订阅断线不触发取消。把进度查询改成重交 SubmitAsync 或读取最新会话，计数反例必须失败。对照原授权到期前后各一次，过期后不得继续显示旧状态。

**本地签名验证。** 2026-12-24 用 SDK 11.0.101 的 Roslyn 和 net11.0 引用程序集，手写与公开记录同形的 EffectReply 及独立 SubmissionState 引用桩。只引 Core 和 Reliability 的消费者读取 `reply.State == default` 报 CS0012。直接增加 Messaging 后编译通过，因此审批桥显式声明此边。实验只覆盖签名可见性。

**2026-12-24 本地 SQLite 对照。** 在测试表里按 (Due,Id) 查一条候选，跳过 Allowed 后以末项续页得到 Pending。用同一版本先拒绝再批准，后者更新零行。将 signal 领取限制为原键已 Accepted 且回复为空，在 leased、待核、已确认、再次处理时更新行数分别为 0、0、1、0。仅验证独立查询和条件更新，未运行 Relay 或实际作业。

## M4 · 验收

本地助手由 ai 切片跑 HA-15，持久宿主另组装 jobs 和 ai 所需端口跑 HA-16。记录从空项目到首答、停机恢复和重放的调用数。桥缺失时绝不把本地助手标记为可恢复。

归档 HA-01..18、F24 的提交/发送/确认轨迹、旧版快照回读、公开 API 和三份 NuGet 单独消费结果。核查主包不带 Execution、Reliability、HTTP、SignalR、供应商 SDK 或真实密钥。NativeAOT、当前 NetWasm（N） 各自重放短循环、16 次决策、32 个工具、3 层子任务和 1 MiB 临界输入。记录峰值、字节量、模型与工具次数、每步互操作和冷恢复时延。离线假模型仅证明编排，真实服务幂等、宿主唤醒和资源消耗另存独立证据。

## 上游行为与实施映射

唯一主参照选 Microsoft Agent Framework for .NET [dotnet-1.29.0 的 HarnessAgent](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/src/Microsoft.Agents.AI.Harness/HarnessAgent.cs) 和[同提交的恢复测试](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/tests/Microsoft.Agents.AI.Workflows.UnitTests/CheckpointResumeTests.cs)。按 Design 锁定的 harness.md 对照每个源码位置和测试。保留单一循环、调用绑定和恢复先后。Kx 不引入该框架依赖，执行状态显式编码，等待与外部效果走本框架的 Execution。工具许可来自宿主。模型适配器只完成一次模型请求，必须关闭其自动工具循环。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [HarnessAgent.BuildAgent](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/src/Microsoft.Agents.AI.Harness/HarnessAgent.cs#L167) / [BuildInnerAgent](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/src/Microsoft.Agents.AI.Harness/HarnessAgent.cs#L198) | [HarnessAgentTests.Constructor_DoesNotConfigureCompactionWithOnlyOneTokenLimit](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/tests/Microsoft.Agents.AI.Harness.UnitTests/HarnessAgentTests.cs#L2043) | 在 AgentDriver.cs 装配前验证窗口与输出上界，冻结 Definition 和工具表。循环归 AgentMachine，钩子仅包单个意图 | HA-02、HA-06，缺可信输入上界时零模型请求，合法输入 Before 正序、After 逆序 |
| 2 | [AgentSessionStoreKey.WithPartition](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/src/Microsoft.Agents.AI.Abstractions/AgentSessionStoreKey.cs#L95)、[ChatClientAgent.PrepareSessionAndMessagesAsync](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/src/Microsoft.Agents.AI/ChatClient/ChatClientAgent.cs#L752) | [AgentSessionStoreKeyTests.Equality_DistinguishesPartitionNamesValuesAndMissingPartitions](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/tests/Microsoft.Agents.AI.Abstractions.UnitTests/AgentSessionStoreKeyTests.cs#L93) | SessionPolicy.cs 固定四元分区，首次 prepare 读取历史和参考，后继只读本次冻结版本 | HA-01、HA-02，8 个分区不串读，重算 2 次仍只读历史 1 次 |
| 3 | [ChatClientAgent.RunCoreAsync](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/src/Microsoft.Agents.AI/ChatClient/ChatClientAgent.cs#L234)、[LoopAgent.EvaluateAndBuildNextAsync](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/src/Microsoft.Agents.AI/Harness/Loop/LoopAgent.cs#L333) | [LoopAgentTests.RunAsync_PendingApprovalRequestOnLaterIteration_AggregatesUsageAsync](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/tests/Microsoft.Agents.AI.UnitTests/Harness/Loop/LoopAgentTests.cs#L1152) | AgentMachine.Begin/Apply 先扣预算再发单一请求，外部等待保留用量。自行存储待处理槽 | HA-03、HA-06、HA-11，等待时调用数不增长，工具结果与原 ID 配对 |
| 4 | [BackgroundAgentsProvider.ValidateAndBuildAgentDictionary](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/src/Microsoft.Agents.AI/Harness/BackgroundAgents/BackgroundAgentsProvider.cs#L437) / [ReleaseSessionAsync](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/src/Microsoft.Agents.AI/Harness/BackgroundAgents/BackgroundAgentsProvider.cs#L230) | [BackgroundAgentsProviderTests.Constructor_DuplicateNames_Throws](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/tests/Microsoft.Agents.AI.UnitTests/Harness/BackgroundAgents/BackgroundAgentsProviderTests.cs#L74) | FrameStack.cs 按固定名称出入栈，共享预算，子委托不保留内存 Task | HA-03，重复与递归拒绝，子帧重建后只归还原调用槽一次 |
| 5 | [ToolApprovalAgent.EnsureRequestIdsUnique](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/src/Microsoft.Agents.AI/Harness/ToolApproval/ToolApprovalAgent.cs#L486)、[ApprovalResponseBindingChatClient.ValidateInboundApprovalResponses](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/src/Microsoft.Agents.AI/ChatClient/ApprovalResponseBindingChatClient.cs#L240) | [ToolApprovalAgentTests.RunAsync_ForgedApprovalResponseDuringQueue_IsNotHonoredAsync](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/tests/Microsoft.Agents.AI.UnitTests/Harness/ToolApproval/ToolApprovalAgentTests.cs#L469) | AgentEffectSink 外的宿主审批端口精确绑定分区、RunId、操作键与调用字节。缺该能力时拒绝需审批的工具 | HA-04、HA-08、HA-12、HA-13，篡改参数调用 0 次，重复批准同一合法请求执行 1 次 |
| 6 | [CheckpointManagerImpl.CommitCheckpointAsync](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/src/Microsoft.Agents.AI.Workflows/Checkpointing/CheckpointManagerImpl.cs#L19) / [LookupCheckpointAsync](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/src/Microsoft.Agents.AI.Workflows/Checkpointing/CheckpointManagerImpl.cs#L26) | [CheckpointResumeTests.Checkpoint_Resume_RespondToPendingRequest_CompletesWithoutDuplicateAsync](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/tests/Microsoft.Agents.AI.Workflows.UnitTests/CheckpointResumeTests.cs#L493) | AgentStep 先核身份与 schema，恢复后只接受已确认业务回执。检查点与意图同事务 | HA-04、HA-05，断电重启只恢复当前槽，未知结果停住，旧键无第二个效果 |
| 7 | [StreamingRun.WatchStreamAsync](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/src/Microsoft.Agents.AI.Workflows/StreamingRun.cs#L76) / [CancelRunAsync](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/src/Microsoft.Agents.AI.Workflows/StreamingRun.cs#L106)、[ChatClientAgent.CreatePartialResponseMessages](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/src/Microsoft.Agents.AI/ChatClient/ChatClientAgent.cs#L1091) | [ChatClientAgent_PartialPersistenceOnCancellationTests.RunStreamingAsync_FlagEnabled_RemovesUnmatchedFunctionCallAsync](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/tests/Microsoft.Agents.AI.UnitTests/ChatClient/ChatClientAgent_PartialPersistenceOnCancellationTests.cs#L118) | AgentFeed.ReadAsync 只读已提交事件。丢弃全部未完成模型片段，观察取消与作业取消分离 | HA-07、F24，断开后重新订阅无重复事件，终态前无未配对消息写入历史 |
| 8 | [WorkflowSessionCheckpointRecovery.TryPrepare](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/src/Microsoft.Agents.AI.Workflows/WorkflowSessionCheckpointRecovery.cs#L50) | [CheckpointVersionToleranceTests.Test_Checkpoint_Resumes_AfterAssemblyVersionRewriteAsync](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/tests/Microsoft.Agents.AI.Workflows.UnitTests/CheckpointVersionToleranceTests.cs#L31) | SnapshotCodec.cs 用显式 schema 和定义白名单，禁止按程序集名构造对象 | HA-05、HA-08、HA-14，兼容数据换程序集可读，旧定义缺失暂停，正文未知字段拒绝 |
| 9 | [HarnessAgent](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/src/Microsoft.Agents.AI.Harness/HarnessAgent.cs#L167) | [HarnessAgentTests](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/tests/Microsoft.Agents.AI.Harness.UnitTests/HarnessAgentTests.cs#L345) | Assistant.cs 在外层装配唯一循环。 | HA-15 两次模型一次工具。 |
| 10 | [AgentSessionStoreKey](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/src/Microsoft.Agents.AI.Abstractions/AgentSessionStoreKey.cs#L53) | [AgentSessionStoreKeyTests](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/tests/Microsoft.Agents.AI.Abstractions.UnitTests/AgentSessionStoreKeyTests.cs#L92) | DurableAssistant.cs 按原运行查已提交轮次。 | HA-16 不串租户或后续轮次。 |
| 11 | [StreamingRun.GetStatusAsync](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/src/Microsoft.Agents.AI.Workflows/StreamingRun.cs#L32-L35) | [Checkpoint_Resume_WithPendingRequests_RunStatusIsPendingRequestsAsync](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/tests/Microsoft.Agents.AI.Workflows.UnitTests/CheckpointResumeTests.cs#L435-L483) | 参照 Microsoft Agent Framework 的恢复后状态读取，绑定 Kx 的原运行和当前授权。 | HA-17 重复读取不驱动运行，等待状态不等价于批准。 |
| 12 | [BindApprovalContents](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/src/Microsoft.Agents.AI/ChatClient/ApprovalResponseBindingChatClient.cs#L370-L425) | [ReplayedApprovalAfterConsumption](https://github.com/microsoft/agent-framework/blob/05e5fe82a560672d6a04d688e294f5d1732daefc/dotnet/tests/Microsoft.Agents.AI.UnitTests/ChatClient/ApprovalResponseBindingChatClientTests.cs#L568-L593) | ApprovalBridge 按原意图、版本和分区消费一次批准，重放历史不能再次触发。 | HA-18 换目录和重建实例后均不重发。 |

1、2 冻结输入和授权夹具，3、4 与 5 的宿主替身可并行。6 和 7 只通过已提交记录联测，8 重放所有旧样本。以下为 HA-03/04/07 的成功轨迹。固定 HA-08 的身份、时钟、运行与会话，改为 Decisions=2、Calls=1、Depth=0、Tokens=100。每次可信输入上界为 30，最大输出 10，两次实际输入/输出分别为 20/5 与 25/5。时钟不前进。每行是刚持久化的状态，后续回执是下一次推进的唯一输入。键尾 n 对应 `h.<RunId>.n`。预算列为剩余 Decisions、Calls、Tokens，已包含预留。最后两列为已确认会话修订与可交付最终消息数。

```tsv
number	phase	intent	key	remaining	revision	output
1	Preparing	prepare	1	2,1,100	0	0
2	ModelPending	model	2	1,1,60	0	0
3	ToolPending	tool	3	1,0,75	0	0
4	Preparing	prepare	4	1,0,75	0	0
5	ModelPending	model	5	0,0,35	0	0
6	Committing	commit	6	0,0,45	0	0
7	Completed	-	-	0,0,45	1	1
```

两次 prepare 都回同一修订的可信计数。第一个模型回 Calls、callId=c1、sum(2,3)，工具返回 `{"Total":5}`，第二个模型回 Completed 与文本 5，提交确认版本 1。运行两遍，第二遍每行后都销毁进程，用同一个存储和已确认回执恢复。原始工具参数、记录顺序、预算、一次修订和输出须相同。另在第 3 行截断，宿主存入待批项，重放批准和同键不同参数，后者拒绝。只有受理确认时行号仍为 3，工具已执行却无确定结果时保留原记录并进入核对，取得原业务结果才能进入第 4 行。第 6 行提交后响应丢失只能以原键与原字节核对，修订仍为 1。回退时停接新定义，保持旧定义、审批绑定和去重表到未决运行清零，不能降级为本地新运行。
