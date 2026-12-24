# Governance · 跨 Worker 的租户容量

F41 的驱动为 TenantCapacity，产品路径 GV01 进入 E24。实现遵循锁定 Design 的 `docs/framework/governance.md`。先在 `src/Kx.Governance/` 与 `tests/Kx.Governance.Tests/` 完成算法，只直接引用 Core。桥在 `src/Kx.Governance.Cloudflare/`、`tests/Kx.Governance.Cloudflare.Tests/`，直接引用 Core、Governance、Cloudflare.Runtime。两库均不依赖 Boot、Resilience、Parallel、信用账本或宿主 SDK。独立消费者放 `tests/consumers/Kx.Governance.cs` 与 `tests/consumers/Kx.Governance.Cloudflare.cs`。除标明外，各例从 t=0 毫秒和全新页开始。

## M1 固定一次申请和责任归属

GV01 `Contracts.cs` 固定两个包的全部公开声明、枚举顺序、错误、页格式和授权顺序。净空编译只用冻结的 Core 与 CF18 声明，业务用例只编译到 ICapacity。禁止在主包造第二份上下文、网络接口或宿主类型。下列输入用于后续每阶段同一份夹具。u1/A、u2/B 为两套已核验身份。键 A1、A2、A3、A4、B1 分别为字符 a、b、c、d、e 各重复 64 次，分区 p1..p5，默认每项 1 槽、2 子请求，A2 截止 10，其他截止 100。真实宿主扩大截止，仍在 60000ms 限制内，以屏障控制顺序。

```csharp
var plan = new CapacityPlan("pool", 7, 2, 2, 4, 16, 1000, new[] {
    new TenantLimit("A", 2, 8, 2, 32, "eu", "us"),
    new TenantLimit("B", 2, 8, 2, 32, "eu")
});
var a1 = new Demand(new string('a', 64), "p1", "eu", 1, 2, 100);
var granted = await capacity.RequestAsync(a1, verified);
if (granted is { State: GateState.Granted, Permit: { } p }) {
    await remember(p);
    var start = await capacity.StartAsync(p, verified);
    if (start is { State: GateState.Running, Error: null }) dispatch(p);
}
```

capacity、verified、remember 和 dispatch 分别是 ICapacity、KxContext、Func&lt;Permit,Task&gt;、Action&lt;Permit&gt; 参数。片段止于交接。dispatch 在进入目标前验证许可、原始记录、父取消、截止和当前资源资格，结束后按 Design 的 ExecuteAsync 或远端核对路径归还。事先写出预期轨迹，不从被测实现生成。

| 顺序 | 事件 | 预期 |
|---|---|---|
| 1 | 两个入口并发提交相同 A1 各八次，再对票据并发 Start 各八次 | 同一 Fence=1，只有一次 Running/null，其他为 replay，A 次数为 1 |
| 2 | A2 获准并开始，顺序加入 A3、A4、B1 | Fence=2，A 占两槽四子请求，A、B 分别有 2、1 个等待，次数为 2、0 |
| 3 | 重开，在 t=10 强查 A2，随后 A1 归还两次 | A2 为 Blocked 且占一槽。只有 B1 获 Fence=3，A3 仍等待 |
| 4 | t=12 排除 A2 一切迟到执行并归还 | A3 获 Fence=4，A4 等待，两租户授予累计 3、1，活跃两槽 |
| 5 | B1 与 A3 均不启动，t=100 用独立有效身份和新需求触发推进 | 原候选全部到期，旧计数仍为 3、1。新项若授予只能是 Fence=5 |

## M2 主包在没有云绑定时运行

`CapacityGate.cs` 只调用一次 ICapacityStore.TransactAsync。M 用测试专属的文件存储，单进程同池共享短锁，完整页在同目录临时文件 Flush(true) 后原子替换，重开时只读已替换的文件。A、N 用同一契约的测试页和受控时间。测试存储不承诺生产跨主机原子性。先用真实主包复跑 GV01，再按每项独立测试。每次提交后由单独解码器重算占用、次数、入队序、游标、最大 Fence，断言任何前缀的槽和子请求总和都不越界。

- GV02 `PolicyTests.cs` 构造后改写输入数组不改变绑定。非法空主体、跨租户偷票、篡改主体、65 字符键、负用量、Slots=3、Subrequests=5、重复租户、Records 合计 129、截止在 now+60001，逐项断言拒绝、业务零调用。A 和 B 使用相同 Key、不同分区可分别获准。A 同 Key 改分区或延长截止须 conflict。恶意变更池或回退到 IP 都不能新建配额。
- GV03 `WindowTests.cs` 取 A.Grants=2、池限 3、B.Grants=3。t=998 依次授权并撤销 A1、A2、B1，所有原截止改为 2000。t=999 重放 A1 不赠新票。A3、B2 都 Waiting/rate，等待 1ms。t=1000 查询原 Demand，轮转从 A 开始，分别新授一次。把时钟改 999 报 clock，页逐字节不变。越过 100 个窗只清一次，绝不累积未用额度。把已取消票退回次数的变体应错误地在 999 放行。
- GV04 `QueueTests.cs` 沿 GV01 第 2 步再入 A5 应 Denied/queue，B2 仍可入队。第一次先归还 A1，再启动并归还 B1，先后选中 B1、A3。A4 不得越过 A3。另设 A.Records=2，先授予并取消两项，第三项 records，B 不受影响。截止过后才可复用记录位。相同可用条件下对两租户持续补货，单槽、足够窗额度时连续 20 次严格交替。仅某租户分区阻塞时跳过该桶。
  - 满表重开。A 的 QueueSize=Records=2，t=0 授予 A1、A2 后分别撤销，二者原截止均设 50。t=1 新请求 A3 截止 100，唯一一份 Request 得 Denied/records，未落行。按应用适配的持久阶段记 Aborted 和拒绝证据，重开只复核本地记录，Cancel=0，Start=0，额外 Request=0。t=50 记录位重获可用仍不得按 A3 旧号重试。将 records 改为明确的 queue 拒绝，重复本地收尾结果一致。
  - 在相同初态令 A4 的申请在途，截止 100。先登记禁止启动，t=1 Cancel 得 Denied/records，t=2 Check 给 Denied/missing，均不可关闭。重启后 t=51 放行迟到的原申请，它能取得许可，证明早先的 Denied 不足以封闭在途请求。到 99 仍未启动时可由原键 Cancel 写墓碑。另跑不撤销一轮，t=100 Check 给 Retired/absent，查证无启动可能后才关闭。迟到的 Request、Cancel 均 expired，回拨至 99 报 clock。移除 LastNow 持久化且允许回拨应使旧键复活。测试适配只用原始记录模拟业务 CAS，不在主包测试中安装 Parallel。
- GV05 `PartitionTests.cs` A1 在 p1 占 1 槽 3 子请求，B1 请求同 p1 的 1 槽 1 子请求不得持有任何一维。换独立试验，B1 用 p2 请求 2 槽 2 子请求，A2 用 p3 请求 1 槽 1 子请求。游标指向 B，A2 不得连续填空。A1 停止后 B1 一次性获得两槽，另无占用。并发交错两笔相反资源需求，任何记录都不出现部分持有。应用在申请前拒绝跨池操作和执行中嵌套取票。
- GV06 `FenceTests.cs` 将 Cancel 与获准、Start 交错，Cancel 先提交产生墓碑，Start 先提交则 Cancel 不能归还。Running 到期跨窗仍占用，强杀调用者后用新进程读页。令旧执行迟到且忽略取消，目标关闭该 Fence 的新接收并确认所有在途结束前，分区绝不能重新授予。确认后用原票 Finish 两次，最多释放一次。用旧 Fence 加新 Key、错截止、旧租户票归还新租户条目全报 stale。移除到期隔离应观察到实际占用变成 3，直接失败。
- GV07 `PressureTests.cs` 独立单元使用 HardSlots=InitialSlots=4、16 个等待位、充足次数和子请求。四项运行时第一项报告 Overload 停止，目标降到 2，活跃 3 不强杀。重报同票不再减半。下一项 Neutral 结束达 2，仍不补位。保持排队，连续四次饱和 Healthy 在第四次后升至 3，另四次升至 4，再四次不超过 4。中插一次 Neutral 应重新计连续值。重建保留目标和连续值。两次过载降到 1 后，两槽单项持续等待至过期，没有隐形扩容。
- GV08 `EventBudgetTests.cs` 入口扣除控制路由、确认和归还预留后给业务 EventBudget(3,1)。占一连接后第二分支立即拒绝，连接 Dispose 两次也只有一位。三个子请求包含重定向、失败传输、成功各一次，第四次先取的连接须立即退回且零发出。M 上 64 项抢 3 单位恰三次 true。连接未真正关闭前不释放。静态缺 CPU、内存或传输上界时零派发。另给可用区 us、eu，A 选 eu，只余 us 时 A 选 us 而 B 报 region。区切换不更换计数池。

## M3 桥包与故障注入

GV09 在 `Wire.cs`、`PageCodec.cs` 分离路由帧和主包持久页。用 A1、父截止 100，命令 118 字节，前 32 字节 `4756433104706F6F6C0000000000000007027531014100000000000000640040`。Waiting/waiting/100 的完整响应为 `475652310000000000640777616974696E67`。最大页结构上界 39489 字节。空页、少一个字节、尾字节、未知枚举、租户下标越界、长度声明越界、重复 Fence、伪造 Permit、计数大于硬限、过期代和 UTF-8 错误均拒绝。不因往返失败创建新页。页面先写再故意抛错，证明原页完整。

GV10 `CloudflareCapacity.cs` 和 `CapacityObject.cs` 消费真实 Runtime 契约，M3 测试用脚本路由与事务端口记录名字、时间、调用次数与原始字节，不安装 SharpFlare。验证请求仅往 `GOVERNANCE/gv.pool`。Worker 和对象端分别检查同槽 body.read 与 do.atomic。每次成功恰好一次 InvokeAsync、一次 Transact、一次 Get、一次 Put。路由拒绝、缺 do.atomic、重入、越权外网入口、错误对象、区限制不合格时无业务。模拟提交前回滚、提交后丢 Request 回执、丢 Start 回执、丢 Finish 回执。依次得到原页、重查同票、Running/replay 不能再次启动、Retired 不再减少占用。迟到的旧 Worker 无法覆盖新页。去掉事务或按 Worker 命名对象时，两入口各拿两槽的变体必须失败。

同一 GV10 加两轮 `RecoveryTests.cs`，使用签名相同的两名调用者，原池、代、身份不变。

1. 对 GV09 的命令将零起偏移 30 的操作改为 04。Check 响应末尾必须完整回显这 118 字节。空池在 t=99 回 missing。换独立核对事件，父截止设为 300，重新编码命令的 Deadline 字段，原 Demand 的截止仍为 100。t=100 回 absent，完整响应长 135 字节。两次均不创建记录、不发新票。删掉回显或换成相同 Key 的其他截止一律 unknown。模拟满表撤销失败，重开复跑 GV04，原池不可达期间不切换代或新建尝试。
2. 两个分区 B1、B2 在 t=110 已运行，均截止 200。分别保存原许可及受信派发记录。B1 在 t=120 保存目标封口与停止证据后提交 Finish/Overload，丢应答。B2 未确认停止。重开后 t=200 旧 B1 票直接 Finish 只得 stale，不关闭。Check(B1) 给 absent，核验原票及两份证明后才关闭，过载采样仍为一次。逐项删除票据、封口或停机证据，均保持待核。Check(B2) 给 Blocked 和原票，篡改 Fence、跨代或拿 B1 凭据冒充均不得归还。t=201 补齐独立证明，按原票 Finish 一次，重查 B2 为 absent。最终占用 0，两个归还各计一次，未新增派发。另在截止前丢回执重查为 Retired/retired，按相同证据核销。

GV11 `ReplacementTests.cs` 停止接受新申请，处理等待、未决与清理，隔离旧代。旧页最后时间 100、旧新窗均 1000，剩一条已终止且截止 200 的墓碑。t=1099 不允许换代，1100 独占原子替换 7→8，保留授予和入队高水位，计数和游标重置。存在一条 Blocked、旧页缺失、原策略字节不符、换池、代不增加时不得替换。回复丢失以权威页核对代际，禁止重新初始化。回退先排空，8→9 用原配置值；旧 7 代、旧 8 代调用全部 generation。平台权限撤销前保留受控核对通道，彻底失权时隔离池并暂停工作，恢复同一权威后再核对。

### 已执行的本地对照

2026-12-24 的独立实验均在研究目录进行。复验不依赖产品代码。以下是重建步骤，输入与预期一同保留，避免把探针当作已交付的桥。

1. Apache APISIX 3.21.0 按下表 SHA 检出，Valkey 8.1.3 为 `d063dff523340e5a075f7ddc436e0c2a43d04061`。执行 `make -j4 BUILD_TLS=no MALLOC=libc OPTIMIZATION=-O1 valkey-server valkey-cli`，用 `valkey-server --port 0 --unixsocket tmp/gv.sock --appendonly no --save ""` 开空库。在源码 util.lua 的第 28–34 行读取脚本原文。以 `valkey-cli --raw -s tmp/gv.sock EVAL "$script" 1 "$key" 2 30 1` 交错并发 8 次，jack1、jack2 各四次，分别排序得到 1、2、3、4。按上游阈值各前二次通过。负 cost 报错且键仍为 4。只清脚本缓存再 EVAL 得 5。实验运行了原子脚本，未启动 OpenResty 或完整网关。Kx 的计数只消耗已授予次数。
2. Node 24.23.0、Miniflare 5.20261216.0、workerd 1.20261216.1。研究目录运行 `TMPDIR="$PWD/tmp" node pool.cjs`。复建时以 convertV4MiniflareOptions 配两个独立 Worker 和一个 useSQLite=true 的对象类，兼容日 2026-11-01，固定 resourcePersistencePath。两 Worker 用同一 idFromName 调对象 fetch，事务内用 storage.transactionSync 读写 storage.kv 单键，保存状态、游标、Fence 和计数。按 GV01 跑 16 次申请和 16 次启动，分别只授予、启动一次。在第 2 步后注入写后抛错，重读 Fence 仍为 2。dispose 后原目录重开，A2 过期仍占位，两次归还 A1 后 B1 获 3，确认 A2 停止后 A3 获 4。再次重开在 100 读取，活跃和等待均零，计数 3、1。改跑 `node pool.cjs --release-expired`，只把过期 Running 改成直接释放，B1 在 A2 没有停机证明时即成功启动。三个未关闭的启动记录与页上两槽相矛盾，反例命中。这里用受控时间、短键、对象值、只读触发推进，未实现生产鉴权、二进制协议、完整多维控制或真实断电。没有用模拟器替代 N 或 C。
   同一环境执行 `TMPDIR="$PWD/tmp" node reopen.cjs`，按 GV04 的 50、100 边界和 GV10 的 200 边界，两个 Worker 对单个对象做三次装载。观察到满表撤销失败、提前查空后 A4 仍可迟到获准，t=100 核对 absent 后迟到申请 expired、回拨 clock。丢 B1 归还回执后重开得 stale，再查 absent。B2 同时为 Blocked，确认后归还，采样总数 2。此探针只检查存储状态、时钟和计数，未验证票据、授权、应用封口、证据链或真实网络丢包。
3. SDK 11.0.101 下以 `dotnet run --project sdk --configuration Release --disable-build-servers` 编译两包签名与 Design 应用方法，方法体用声明桩，按大端字段独立组帧核对 GV09 的 118、18、39489。真实 .NET 并发限制器的实例反例见 [RS17](resilience.md)。探针未运行 Kx 产品。

## M4 单包发布与跨域验收

GV12 清空消费者依赖并禁用传递编译引用，分别打包、还原 Core+Governance 与 Core+Governance+Cloudflare.Runtime+Governance.Cloudflare。逐项对照 nupkg、资产文件、公开声明、Trim 与 AOT 警告。仅主包跑 GV01–GV08，桥包消费者再跑 GV09–GV11。删除 Runtime 后引用 ICfObjectRoute 的代码必须编译失败。移除治理扩展再编译普通 Worker，不能残留绑定或 SDK 以外的新宿主依赖。M、A、N 分轨保存峰值页、拒绝 10000 次后的分配、p50/p99、操作数和产物大小，状态行不超过配置，零长驻轮询任务。

GV13 在 `tests/framework/F41/TenantCapacity.cs` 用实际发布包串 GV01–GV12、RS17、CF18、CF19 和 C02。应用从 `dotnet kx new CapacityShop --starter worker` 起步。两个业务编译追加上述四个直接引用和 Resilience。Worker 宿主另装 Cloudflare.Runtime.SharpFlare 和 SharpFlare.Sdk 0.2.1，NetWasm 0.17.1、SDK 11.0.101。请求级资源包含 ICapacity，生产以 CloudflareCapacity 和私有 CapacityObject 接线。只在 `tests/worker/Program.cs` 用同一主包替换路由与存储。运行 `dotnet kx build`、`dotnet kx explain --format json` 和 `dotnet kx test-slice worker`。复跑 GV01，替换策略时改为一槽，冷启仍最多一项，撤销扩展后基线切片通过。切片不作生产联验证明。

- M、A、N 用真实包、实际目标和绑定协议，记录替代的外部存储。C 另须获授权的隔离命名空间、两个真实 Worker 入口、已验证 do.route 与 do.atomic、受限区域与控制预算。严禁对公网开放初始化或测试入口。实测两地同键、不同键抢末槽、事务异常回滚、重复投递、对象冷启、旧派发者迟到和目标封闭证据。记录对象归属、策略代、各时刻票号、活跃上界、队列、各窗授予数和实际目标调用次数。缺平台证据或桥资格则 C 为 blocked。缺失 transactionSync 时不能改用先读后写。
- E24 在 `tests/scenarios/E24/` 由业务组合把 F40 的并行尝试、F10 的受信路由、F16 的队列、F18 的单次调用、F19 的持久延期、F21 的诊断和 F26 的宿主接到 F41。用实际消费的项目显式直接引用，仅联验组合增加这些依赖。分两轮运行。第一轮由应用保留 GV01 的排队需求直到取得执行权，第二轮按 F40 的 IParallelPolicy 逐次映射，Waiting 即 Aborted 撤排，下一物理尝试重新排队，不能宣称跨尝试保留原位置。第一轮执行 GV01 加入重复唤醒，本轮把除 A2 外的业务截止改为 10000，并以 t=1001 触发跨窗，A2 失联跨窗时仍占位。另一路 B1 在 A1 归还后获得执行资格并收到上游明确拒绝，按单次策略本轮一次发送，只有持久所有者按 RetryAfter 和 0、50ms 抖动端点安排下一次。确认 B1 停止再报告 Overload，目标降至 1，等 A2 核清后才推进。保持排队跨窗继续四个健康样本再升至 2。任意前缀实际活跃不超过 2，每个物理尝试最多派发一次，未决与重试分开。一个变体提前释放 A2 并延迟原结束，必须捕获第三个实际执行。另一个变体在内层重试须多一条传输。第二轮重放同号 Reserve、Start 和 Record，按 F40 的记录状态检查 Waiting 后无残留、成功回执丢失时没有第二次启动、关闭后旧票无效。日志只记录受控关联和计数。账本只在 E25 由应用另装，E26 以物理尝试作计量关联。
- E25 由应用安装 Credits 与相应存储，按 [预付契约](credits.md) 在一个独立运行中取 Maximum=80_000_000。先 ReserveCredit，再用独立控制尝试成功申请并启动一张治理票，确认一次 StartCredit、排他登记同一 Operation、启动唯一 RunId。控制交接停止后归还该票，再让两片并行，其中一片重试一次。核对一张控制票、三个不同的叶尝试票，另有归并则另计票。预扣和商业启动各一次，最终只按整场成功履约结算。改为空快照或报价已确认全复用，各用新业务键，均记录 Free，控制尝试一次，数据票、数据任务和账本调用均为零。另在已同意正上限、预扣并启动后，到发布才证实全复用，按同一 Started 的 SettleCredit 以 Actual=0 结算一次，整笔解冻。丢 StartCredit 回执只强查原钱包及业务登记，未核清前零次补启动。

## 上游行为与实施映射

APISIX 3.21.0 的 LICENSE、NOTICE 及 workerd 所核提交的 LICENSE 为 Apache-2.0。Valkey 测试工具的 COPYING 列两份 BSD 三条款声明，Miniflare 包声明 MIT。源码阅读与本地对照均不分发实现、商标或样例资源，不引入运行依赖。点开 workerd 行号得到源码快照，实验中安装的二进制版另行标明，不能推定两者相同。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
|---|---|---|---|---|
| 1 | [APISIX gen_limit_key](https://github.com/apache/apisix/blob/07446140f87b475330ab86f280b94eaf2aeda020/apisix/plugins/limit-count/init.lua#L362-L388) | [两个消费者各用独立计数](https://github.com/apache/apisix/blob/07446140f87b475330ab86f280b94eaf2aeda020/t/plugin/limit-count-consumer-isolation.t#L144-L170) | 先绑定可信租户，按同一池和 Key 核对身份，不随 Worker 更换而重置。 | GV02 跨租户取票失败。 |
| 2 | [APISIX 固定窗原子计数](https://github.com/apache/apisix/blob/07446140f87b475330ab86f280b94eaf2aeda020/apisix/plugins/limit-count/util.lua#L27-L35) | [达到阈值](https://github.com/apache/apisix/blob/07446140f87b475330ab86f280b94eaf2aeda020/t/plugin/limit-count-redis.t#L182-L194) | 使用 UTC 对齐窗口。计数、授予和占用一次提交。 | GV03 旧窗重放零增长。 |
| 3 | [APISIX 延迟同步队列满](https://github.com/apache/apisix/blob/07446140f87b475330ab86f280b94eaf2aeda020/apisix/plugins/limit-count/delayed-syncer.lua#L262-L288) | [满时跳过同步](https://github.com/apache/apisix/blob/07446140f87b475330ab86f280b94eaf2aeda020/t/plugin/limit-count-redis-delayed-sync.t#L211-L241) | 反例。硬配额禁止丢计数后继续，用独立记录位和租户队列拒绝。 | GV04 A 满时 B 可排队。 |
| 4 | [APISIX 并发准入](https://github.com/apache/apisix/blob/07446140f87b475330ab86f280b94eaf2aeda020/apisix/plugins/limit-conn/init.lua#L221-L246) | [十项中三项进入](https://github.com/apache/apisix/blob/07446140f87b475330ab86f280b94eaf2aeda020/t/plugin/limit-conn-redis.t#L162-L211) | 取消隐式突发位，分区、槽和子请求合并判定。 | GV05 两槽对第三项零放行。 |
| 5 | [APISIX 后端错误处理](https://github.com/apache/apisix/blob/07446140f87b475330ab86f280b94eaf2aeda020/apisix/plugins/limit-count/init.lua#L667-L688) | [后端不可用时拒绝](https://github.com/apache/apisix/blob/07446140f87b475330ab86f280b94eaf2aeda020/t/plugin/limit-count-redis.t#L365-L381) | 区分明确受限、未提交与失联，不开启故障放行。 | GV10 失联零补启动。 |
| 6 | [workerd transactionSync](https://github.com/cloudflare/workerd/blob/bf3ac21df07d7a89ea79b6578fd05258e7dde7f5/src/workerd/api/actor-state.c++#L746-L789) | [提交和回滚](https://github.com/cloudflare/workerd/blob/bf3ac21df07d7a89ea79b6578fd05258e7dde7f5/src/workerd/api/tests/sql-test.js#L821-L858) | CF18 封装同步事务，业务只保存单页，委托内无网络和异步。 | GV09 页完整，GV13 冷启恢复。 |
