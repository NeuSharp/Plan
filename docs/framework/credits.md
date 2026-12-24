# Credits · 共享预付额度与跨期核对

F42 由 Credits 负责。主包 `src/Kx.Credits/` 只引用 Core，桥包 `src/Kx.Credits.Cloudflare/` 只引用 Core、Credits、Cloudflare.Runtime。每包独立建立 `tests/<完整包名>.Tests/` 和 `tests/consumers/<完整包名>.cs`。额度、交易恢复和跨 Hub 并发属于账本，应用保管计价、权限、证据和外部支付。下文金额单位为 µC，1 Credit = 1_000_000 µC。所有场景先用授权的自有测试数据，不能连接客户或生产支付账户。

## M1 冻结最小消费者和手算结果

CR01 `SharedWalletTests.cs` 先写 minimal 模板 app 切片的消费者和输出表，仅用声明夹具编译。M1 不等待其他实现。受信 wallet 为 `new CreditWallet("demo","A","w")`，时钟固定 1500。已验 A/u 可访问两个 Hub，另有 A/issuer、A/fulfill 两个独立服务。下列短摘要用重复字符代替事先登记的试验依据，禁止作为真实凭据。先跑一个 Hub，再只改变并发入口。第一次只用手写端口，M2 换实包，M3 不改业务代码换桥。

```csharp
var ledger = new CreditLedger(store, clock);
await ledger.ApplyAsync(wallet,
    new PostCredit("issue", 1, "p1", 1000, 2000, "base", 100_000_000, 0,
        new string('1', 64)), issuer);
await ledger.ApplyAsync(wallet,
    new SetCreditAccess("open", 2, "p1", "v1", 2000, true, new string('2', 64)), issuer);
var a = new ReserveCredit("run-a", "search", "p1", "v1", 80_000_000, new string('a', 64));
var b = new ReserveCredit("run-b", "export", "p1", "v1", 80_000_000, new string('b', 64));
var both = await Task.WhenAll(ledger.ApplyAsync(wallet, a, verified),
                              ledger.ApplyAsync(wallet, b, verified));
var won = both.Single(r => r.Status == CreditStatus.Applied && !r.Replay);
var operation = won.Hold!.Reservation.Operation;
var start = await ledger.ApplyAsync(wallet, new StartCredit(operation), verified);
if (start.Status != CreditStatus.Applied || start.Replay)
    throw new InvalidOperationException();
var final = await ledger.ApplyAsync(wallet,
    new SettleCredit(operation, 60_000_000, new string('3', 64)), fulfillment);
var balance = await ledger.ApplyAsync(wallet, new ReadCredit("p1", operation), verified);
```

实际应用在 start 确认后独占启动，成功履约证据写入后才走 final。夹具由履约服务预置该事实。两个请求均到达准备栅栏后同时放行，不依赖胜者身份。Version 1、2 登记来源和权限，3、4 分别是 Applied 和 Insufficient，5 启动，6 结算。只有胜者有保留，最大额 80_000_000，实扣 60_000_000，差额 20_000_000 回池。Read 返回 Found、Version=6、Sequence=2、Available=40_000_000、Held=Debt=0。在双 Hub 轮另设结算提交后丢回执，重启用原键重放为 Replay，Version 仍为 6，可用仍是 40_000_000。单 Hub 省去失败请求时 Version=5。把钱包按 Hub 拆开并都装入整份额度，须观测到两次准入。将 A 换成 B 但复用 A 的身份，读写均失败。

CR02 `ContractTests.cs` 冻结两个命名空间、九条命令、结果和异常。主包消费者显式引用 Core、Credits，桥消费者显式增引 Cloudflare.Runtime、Credits.Cloudflare。接口声明单独取自公开契约。固定 StartCredit("a") 为 `04000161`，SettleCredit("a",9007199254740993,64 个 a) 的前 14 字节为 `0500016100200000000000010040`，随后 64 字节 61。负例包含长 65 标识、空 Hub、斜杠、非 ASCII、摘要含大写、非法 UTF-8、奇数尾字节、重复尾随命令、未定义枚举、bool=2 和任意派生类型。预检失败调用 Store 零次。声明阶段不把测试端口作为可发布存储。

## M2 实现主包并核对持久行为

`CreditLedger.cs` 负责预检和单次派发，`CreditTransition.cs` 在 Process 内按受信时间、身份、策略、查重、状态、算术、编码、原子写执行，`CreditCodec.cs` 用显式字节序，不生成反射序列化器。测试自行实现隔离的 ICreditStore。M 用独占锁、完整副本、临时文件刷盘和同卷原子替换实现单机重启夹具。A、N 用可回滚字典比对同一字节向量。所有写路径逐次在每个 Put 后抛错，恢复只允许旧状态或完整新状态。下列用例独立初始化，不复用变更后的钱包。

- CR03 `AuthorityTests.cs` 以真实 Core 跑未绑定、空租户、错误空间、越权退款、异主体查保留、Allow 抛错、取消和截止。分别计数 Store、策略、Get、Put。预检不派发，策略拒绝零账务读取，保留归属不符无明细返回。撤销后重放同键也必须拒绝。换到同名 B/w 的有效身份，余额、已登记请求及流水互不可见。
- CR04 `ReplayTests.cs` 以 CR01 的两键各送 32 次。共 64 次预扣，两个首次回执、62 次 Replay、仅一笔冻结。把落败键在补款后原样重放仍 Insufficient，胜者结算后重放预扣仍是原 Held 快照，Read 才为 Settled。改 Hub、请求、费率、主体、上限或结算金额不得第二次记账。应用保存两份同摘要异原文的冲突夹具，第二份在入账前被拒。去掉一条终局回执再核对，原流水和保留必须暴露缺件。
- CR05 `TerminalTests.cs` 先发 Settle 缺保留和缺 Start，均 Gap。启动前撤权返回 Blocked，确证未派发后 Release。另一轮已启动后取消、丢业务回复、保留跨期，均不得自动释放。拿到实际终局证据后同时测相同回复重试和互斥终局。账内终局槽至多一次，应用层矛盾证明应隔离。Actual=0、Maximum 通过，负数 invalid，超上限 Conflict。对 60_000_000 实扣两次退款 15_000_000、45_000_000，重复第一笔无新增，第三笔 1 被拒，Available 回到 100_000_000。重复证明换 Change 在应用证据登记处拦截，绕过该登记另验账本自身的 f 键冲突。
- CR06 `PeriodTests.cs` 在 999 提前 Post 返回 Gap，1000 发放。1999 成功冻结并启动，2000 原期拒绝新申请，此后时钟退回 1999 也不能复活。新期 `[2000,3000)` 独立供给 100_000_000，切权限后旧单结算 60_000_000，p1 的 Expired 为 40_000_000，p2 可用不变。旧单再退 10_000_000 只令 p1 的 Expired 变为 50_000_000。拒绝重叠、旧 Source 换期和相同基础交易重复发放。源第一次给出 Issued=100、Revoked=30，下一修订仍为 30，净额始终 70。
- CR07 `SupplyOrderTests.cs` 供给序号按 2、1、1、2、4、3、4 送达，结果依次 Gap、Applied、Replay、Applied、Gap、Applied、Applied。重复内容变更 Conflict。升级样例在账期正中过渡，由 100 到 150，以单独差额来源补 25，不能再发 150。撤权、补差、授权三步分别崩溃，核清前暂停新消费，成功后旧 Tariff 的预扣不能启动。降级当期不减旧供给。已完成的基础交易与差额交易分别全额撤回只影响各自来源。
- CR08 `DebtTests.cs` CR01 后将 base 的累计 Revoked 改成 100_000_000，总债为 60_000_000，新期即使已到账仍 Blocked。原拒付完全反转，p1 在期内可用 40_000_000，跨期则全为 Expired。另在 Held=80_000_000 时撤回全部，阻止启动，核实无业务后释放，债归零。已经启动的订单仍可凭成功证据结算，保留变成实际欠款。用金额 3、额度 10 的行做三笔最小单位退款，累计撤回 3、6、10，末笔无舍入残差。
- CR09 `PrecisionTests.cs` 验 1、9007199254740993、long.MaxValue 的存取与比较。额外加一、流水号溢出、跨期总债溢出均为 credits.overflow 且零部分写入。任意时点按流水独立重放，逐期和逐操作验守恒、来源唯一、终局唯一、所有负数拒绝。损坏值版本、调换租户、删除引用行和替换同数量回执，在读取或全量核对时隔离。纯时钟水位不增加流水。
- CR10 `RecoveryTests.cs` 在预扣、启动、结算、退款前后逐项截断。在临时文件尚未替换时杀进程，旧头与旧回执完整。替换已成但未回包时重开，按原键得到相同版本和结果。到达 Start 后业务是否受理未知时不再派发。先查业务方所有在途和执行权，能证明成功则 Settle，能证明无效且旧执行权被封锁才 Release，否则保留并进入人工核对。删掉事务边界使头已写而回执缺失，必须被逐版本复算检出。

## M3 在同一 SQLite Durable Object 内落账

CR11 `CloudflareCreditStore.cs` 与 `AtomicCreditTests.cs` 采用 CF18。两个 Hub 均经受信 Worker 调同一 `CREDITS` 绑定的 `cr1/demo/A/w`。先由记录端口校验请求、响应和上下文，再由真实宿主复跑。事务内部只适配 NowUnixMs、Get、Put。单条最多 32 次访问、256 KiB、单值 8192 字节，请求与回复各最多 16384 字节。实际最长合法样本须小于限额，测试端口另注入超限、跨调用代、错误对象、尾随字节、错主体、延长截止、缺同槽 body.read、缺 do.atomic 和在事务内重入。资格或身份失效零写。回执损坏映射 unknown。云端装配之外不引用宿主包。

CR12 `SubmissionTests.cs` 复用 CR01、CR04、CR10。每笔调用一条 route、对象内一个 Transact，同步委托异常必须整笔回滚，逻辑返回后经宿主输出门取得回复。NotSubmitted 只按已证原因分类，SubmittedUnknown 不能进入自动退款。强读旧值但旧请求仍在途时保持待核。提交后人为丢弃响应，替换 Worker 实例重新请求原键。对照用不同对象名路由同钱包两 Hub 或只写入余额就返回，必须发现双准入或回执不一致。删掉真实桥能力后启动拒绝，绝不切换到最终一致存储。

**已做的独立实验。** 2026-12-24，Node 24.23.0、Wrangler 4.176.0、workerd 1.20261216.1。可在空目录写单独模块 Worker，配置 compatibility_date 2026-12-01、绑定 CREDITS 到 Ledger、迁移 new_sqlite_classes 含 Ledger。用 `wrangler dev --local --no-latest --ip 127.0.0.1 --port 37231 --persist-to ./state` 启动。Ledger 的 fetch 用 storage.transactionSync 包住 storage.kv 的读、判额、写操作、头、版本流水与回执，异常抛出回调。客户端用 Promise.all 并发发 64 个不同业务键到 A，每笔要 80_000_000，初始 100_000_000。仅 1 次准入、63 次不足。启动胜者、实扣 60_000_000，外层在对象回复后故意返回 503，停止并以原目录重启，重放见重复且可用 40_000_000。改实扣值冲突。先写 used=999 再抛错，A 仍为 60_000_000，B 初始零。B 删去抛错则错误值 999 持久化。A 全额拒付后欠 60_000_000，申请 1_000_000 被拒，反转后可用 40_000_000。该探针用小整数与简化结构，未登记失败回执，三笔成功变更版本为 3，与 CR01 完整协议有别。未测试实包、SharpFlare、真实输出门故障或跨区云端。

## M4 逐项目安装、独立应用与发布

CR13 `PackageTests.cs` 用 SDK 11.0.101 分别检查 PK.Credits 与 PK.Credits.Cloudflare 的直接依赖和干净还原，禁传递编译引用。第一份消费者显式装 Core、Credits，通过手写事务运行 CR01，资产无 Runtime、SQL、Usage、业务支付方、生成器或管理客户端。第二份再装 Credits.Cloudflare、Cloudflare.Runtime，编译真实路由工厂调用，移除 Runtime 须编译失败。仅云宿主另引 Cloudflare.Runtime.SharpFlare 与 SharpFlare.Sdk 0.2.1。应用执行 `dotnet kx new Shop --starter minimal`，加入显式引用后运行 `dotnet tool restore`、`dotnet kx build`、`dotnet kx test-slice app`、`dotnet kx explain --format json`。替换 Store 而业务调用保持一致。记录 M、A、N 的产物增量、首次调用、每次读写次数与字节、回执增长和峰值内存。

CR14 `PrivateFeedTests.cs` 在应用侧使用自造规范事件和本地测试凭证，支付适配不进入产品包或共享测试依赖。按 Design 的私有适配验收边界执行以下序列。外售 Billing Hub 用另一套独立受信供给，不连接自用商户。固定模拟月 20 USD、100 万 Credits，L1..L4 分别 1、10、100、1000 Credits，仅为算例。

1. 单一事件换 notification_id 投递两次、同 event_id 换语义、坏签名、原文改空白、时间偏差 ±5 和 ±6 秒、未知类型、收件落盘后断线。只有已核验且稳定落盘的事件可确认，首条一次处理，冲突隔离。验签原始字节不可用时拒绝。
2. 先发 adjustment.updated 批准，再到 created 待审与 transaction.paid，之后收到 completed 和 subscription.created。按实体时间和强查结果恢复，原额 2000 最小货币单位，已退 500，只允许首次净发 750_000_000_000。再送一组仅 created 即获批的退款，不能漏记。未获批先冻结，rejected 不减少供给。补测拒付、反转、warning、credit、缺行分摊、同刻异状态、商户或环境错配，核对前不放行。
3. 升级已预览但支付失败、成功后重复 completed、订阅旧事件后到、取消排期撤回、暂停再恢复、逾期、下月未付款和延迟续费各自独立。验证补差只一次，不因订阅刷新重置消费或因为计时器到点补发。缺少真实沙箱或商户授权时，外部互操作单列 blocked，不阻塞独立账本取证。

**乱序对照。** 以 Python 3 的 itertools.permutations 枚举 6 个位置的全排列。交易 paid、completed，订阅 active，调整 pending_approval、approved 及同一 approved 的重投，事件时间依次为 1、2、3、5、6、6。先按事件键仅保留首次投递，再按各实体最新生效时间投影，全部输入到齐后对 CR14 的 2000 和 500 复算。720 个位置排列均为净额 750_000_000_000。改成每实体最后到达者覆盖，600 个位置排列错误。另枚举 Issued、Held、Spent 为 0..8，Revoked 和 Refunded 分别遍历 0..Issued 与 0..Spent，过期位取两值，36450 组等式成立。分三次各退 1 时逐笔向下取整仅撤回 9，按累计重算恰好 10。以上是终点投影和整数恒等式检查，未证明处理中间不会误放行。

CR15 `ReconcileTests.cs` 本模块先手写独立期望，不要求引入其他叶包。按 Version=V 截取前缀，逐条读 ReadCreditEntry，另用独立整数计算器比对每个来源、原命令、回执、保留、终局和期行。每日核对及重启补漏先冻结有差异的钱包，缺页、少一流水、重复消费退款、改一字节证明、错误恢复旧快照均不放行。验证保留恢复容量，停写、核实待决、完整迁移、重放和单写者切换。E25 组合宿主另装实际所用的 Usage、治理、并行或执行包及其直接消费的公开类型。用业务 Operation 关联多个 AttemptId，真实资源观测逐次保留，重试和失败没有独立商业扣费，缺成本证据留未知。按下列运行级入口启动一次，确认发布后才结算。跨组件禁止持有账本事务等待。

CR16 `tests/framework/F42/CreditConservationTests.cs` 以真实 Core 身份和 Cloudflare CF18 驱动 CR01–CR12，M、A、N 用目标支持的事务端口复验，C 在隔离部署上用 NetWasm 0.17.1 与已通过资格的宿主真实复跑提交、丢回执、恢复、拒付和反转。将检查和预扣拆成两个事务，在两次读完同一初始余额后同时提交，须检出冻结合计 160 Credits 超过总额 100。绕过终局查重重启再扣 60，须检出多一条终局或净额为负 20 Credits，正确实现不得让 Available 变负。E25 再验两种部署隔离、业务只执行一次、供给与账务分离。无云端资格则 C 维持 blocked。发布按两个项目分开锁定公开面、编码、实包与回滚条件。先升级可读旧记录的读者，最后开新写。撤权、容量不足、宿主或权利核验失效先关受影响入口，保留受控核对、清理和旧格式只读恢复，禁止恢复空账、降代双写或绕过未决。撤销一个桥不影响其他独立存储。

### E25 两个入口提交同一运行

在 E25 场景宿主增加 `RunAdmissionTests.cs`，直接引用 Core、Credits、Governance、Parallel、Parallel.Execution、Reliability 及使用的 Usage，云端和收件桥仅在对应组合宿主显式安装。独立 F42 无需安装这些叶包。用 CR01 的 A/w 另开干净夹具，账期 [1000,601000)，许可截止 601000，控制票按每次新尝试独立设定，始终不超过 60000 毫秒。按 Design 的 H，`H("op","A","crm-1")` 为 `bd4fa5873f88d67bb7eff42c1669255ac6f2162d36b1acfe5b0dc8426be87d20`，首个控制 Demand.Key 为 `5ea848770edd20bb1f5dc509b2d0a684c7450294dc4f95e5715d07c135e5cdb0`。业务运行号不直接当物理尝试号。

1. 手工和计划入口在同一租户控制分区同时用 IAtomicStore.CommitAsync 注册。Scope=`billing.bind`、Key=Operation、Request 含完整授权分区和冻结原文。一次提交写两条互指记录及初始阶段，billing.run 的 due 为可信当前毫秒。相同请求只能一份 Committed，Duplicate 只看原状态。换钱包、快照、主体或报价，任一方向冲突均拒绝。后续每次转移按 `billing.run` 旧版本更新，记录控制 Demand、票据、待调用动作、原回执、运行版本和核销证明。未知用原 Operation 与 LookupAsync 核实，不跨服务持锁。
2. 在唯一已登记的流程中先预扣，再申请**运行控制**票。Waiting 持久延期，不能持票阻塞。获 Granted 后先将票据、GateStarting 阶段与下一次核对时间同事务保存。下列方法用于正常正额首发，或已证明旧代未发、以新票取得首次发送权的路径。调用前从控制行核对代、票、原授权、预扣和阶段版本。若 attempt>1，previousKey 必须来自紧邻前代，强读并核实相应 unsent 全链证明。claim 与 intent 是不同的 Reliability Operation，分别登记 CreditStarting 和 Dispatch，按 Design 计算键。两份阶段字节包含各自动作、控制 Key、Fence 和冻结原文引用。调用失败由外层流程恢复，不能凭异常重跑。

```csharp
static long NextCheck(IClock clock)
{
    long due = checked(clock.UtcNowUnixMs + 1000);
    return due is >= 1000 and <= 253402300799999
        ? due : throw new InvalidOperationException();
}

static async Task<ParallelView> AdmitPaidAsync(ICapacity pool, Permit ticket,
    CreditLedger ledger, CreditWallet wallet, ReserveCredit reservation,
    IAtomicStore store, long attempt, string? previousKey, long expected,
    Operation claim, byte[] claiming, Operation intent, byte[] dispatch,
    IParallelRuns runs, ParallelRequest request, KxContext scheduler,
    KxContext owner, IClock clock)
{
    if (attempt < 1 || (attempt == 1) != (previousKey is null))
        throw new InvalidOperationException();
    var gate = await pool.StartAsync(ticket, scheduler);
    if (gate is not { State: GateState.Running, Error: null } || gate.Permit != ticket)
        throw new InvalidOperationException();
    var control = scheduler.Child(default, ticket.UntilUnixMs);
    var payer = owner.Child(default, ticket.UntilUnixMs);
    var held = await ledger.ApplyAsync(wallet,
        new ReadCredit(reservation.Period, reservation.Operation), payer);
    if (held is not { Status: CreditStatus.Found, Hold.State: CreditState.Held }
        || held.Hold.Reservation != reservation) throw new InvalidOperationException();
    var row = new RecordKey("billing.run", request.RunId);
    var checkClaim = NextCheck(clock);
    var claimed = await store.CommitAsync(claim, writer => {
        writer.RequireWindow(null, ticket.UntilUnixMs);
        if (previousKey is not null)
            writer.RequireVersion(new RecordKey("billing.unsent", previousKey), 1);
        writer.Put(row, expected, claiming, checkClaim);
    }, [1], control);
    if (claimed.Outcome != Outcome.Committed) throw new InvalidOperationException();
    control.ThrowIfStopped(clock);
    var started = await ledger.ApplyAsync(wallet, new StartCredit(reservation.Operation), payer);
    if (started is not { Status: CreditStatus.Applied, Replay: false,
        Hold.State: CreditState.Started }) throw new InvalidOperationException();
    var checkDispatch = NextCheck(clock);
    var won = await store.CommitAsync(intent, writer => {
        writer.RequireWindow(null, ticket.UntilUnixMs);
        writer.Put(row, checked(expected + 1), dispatch, checkDispatch);
    }, [1], control);
    if (won.Outcome != Outcome.Committed) throw new InvalidOperationException();
    control.ThrowIfStopped(clock);
    return await runs.StartAsync(request, control);
}

static async Task<DueCursor?> SweepPageAsync(IAtomicStore store, long through,
    DueCursor? after, Func<Cell, KxContext, Task> reconcile, KxContext recovery)
{
    var page = after is null
        ? await store.DueAsync("billing.run", through, 32, recovery)
        : await store.DueAfterAsync("billing.run", through, after, 32, recovery);
    foreach (var item in page) {
        var live = await store.ReadAsync(item.Key, recovery);
        if (live is null) throw new InvalidOperationException();
        if (live.Version == item.Version && live.DueUnixMs is long due && due <= through)
            await reconcile(live, recovery);
    }
    if (page.Count < 32) return null;
    var last = page[^1];
    return new DueCursor(last.DueUnixMs!.Value, last.Key.Id);
}
```

reconcile 是宿主对单条已授权记录的核对入口，必须按 live.Version 条件写入阶段和下次 due，已核清的终态才写 null。扫描不发放执行权。示例每次预算足够处理一整页。调用方在独立周期事件和冷启动中按租户保存 through 和返回游标，重复页按原动作键查重。页内超预算沿用 Design 的部分页规则。真实入口还要核对控制上下文仍有效，并在所有已知及未知结局分别登记停机和核销进度。

3. 控制调用在目标已确认停止、旧票已封闭时用独立有界同身份上下文 FinishAsync，不占票等待数据作业。控制票核销获证后才放行分片。未启动的 Waiting 或 Granted 按原 Demand 用 CancelAsync。未知保留，按原票复查。物理分片每次抢占独立走 IParallelPolicy，治理键取 AttemptId。一个分片失租重试后，商业 Start 仍一次，治理票和成本按实际尝试分别登记。移除运行控制改为只在首片调用 StartCredit，零 Job 反例必须发现缺控制登记，已冻结订单仍为 Held。
4. 以 PL01 的 101 行、单源、每片 50 行固定三份原叶，独立演示费率每份 20 Credits，与 L1..L4 无关。整批的合同天花板 80 Credits，Published 时 Total=Completed=3、Reused=0，实扣 60，余额 40。只改第 51 行，冻结前序与两片复用证明，Maximum=20、Reused=2，实扣 20，余额 20。金额入账时乘 1_000_000。按相同输入新 RunId 全复用，另用 0 行快照，两者均运行控制一次、零数据 Job、Free、零账本请求，余额不变。独立轮次先按已接受的正上限预扣并启动，封口才确认 Reused=Total，断言恰一笔 Started→Settled、Actual=0、Held=0，不得因零 Job 留下冻结。普通 SaaS 即使有 CPU 观测仍无自动扣款。
5. 丢掉首次 ICapacity.StartAsync 成功回复，CheckAsync 读 Running/replay，钱包仍 Held。让旧入口迟到的 CreditStarting 与恢复者的 Closing 同时以同一个 GateStarting 版本提交。Closing 先胜时，迟到入口零发送。独立验证旧票已封闭、所有接收已停、Finish 已核销，且无商业启动发送、在途或运行意图。在一笔提交登记旧票 unsent 和 RetiredHeld（保留 due）。两恢复者竞争新序号，只发一个新 Demand。新票首次 Running/null 后按 AdmitPaidAsync 取得首次商业启动权，最终共两张治理票、一次预扣、一次 StartCredit、一次运行、一次实扣。若旧入口先胜但回复不明，仅见 Held 不得换票重发。分别删掉 unsent、保留旧调用、伪造前代 Key、用 Running/replay 冒充首次许可，要求零次新的商业启动；移除控制行版本条件应检出旧代与新代同时获得发送权。
6. 分别丢失 StartCredit、启动意图提交、IParallelRuns.StartAsync 以及 Published 后 SettleCredit 的回执。冷启后先核对相应原操作、治理状态、Hold 和运行视图。旧尝试尚可能生效保持未决。已证实 Started 而尚未提交派发意图，只允许隔离旧执行者后获新控制票，用原阶段版本条件接管。启动已受理时 GetAsync 读原运行，核对发布版本和结果根后原键结算。结算已提交时重放只返回 Replay，始终一个运行、一笔实扣，不能回到预扣或重跑分片。把 Replay 视为新启动权，或在首个分片就结算，均须被双入口或末片失败反例检出。
7. `ColdSweepTests.cs` 将时钟定在 1500，Dispatch 已提交且 due=2500，调用 IParallelRuns.StartAsync 前立即终止进程。此时没有运行、Job、待送消息或业务重投。只靠独立宿主扫，2499 时零命中，2500 时必须发现。先隔离旧发送者并核销，按 Parallel 的原启动凭据及在途记录证明未受理，不能把 GetAsync 查空当证明。确认后新控制尝试按原操作恢复同一派发意图，最终结算一次。另测 65 个相同 due 的运行，按 32、32、1 页读取，首条长期不明，第二页处理后保存游标前中断。冷启动重复页只推进尚未完成项，最后一条仍可处理。再插入较早到期项，下一轮从头发现。将 Dispatch 改成 due=null，或仅靠新 Job 触发扫描，均须复现已预扣却永久漏扫。

**本地断点实验。** 2026-12-24，Python 3 与 SQLite 3.55.0 文件库，子进程在写入带旧版本、阶段和 due 的记录提交后直接退出。重开后用相同旧版本分别先写 Closing、先写 CreditStarting，再写相反动作，两轮影响行数均为 1、0。移除后一个版本条件得 1、1。单独保存旧票未发证据，条件更新竞争新代和首次发送权均为 1、0，缺证明为 0。写入 Dispatch 后关闭并重开，仅用 `due<=?` 查询，2499 与 2500 命中数为 0、1，删 due 后 2500 为 0。另用 65 行按 `(due,id)>(?,?)` 分页，得到 32、32、1。第二页重开重读，重复版本更新全为零。较早插入和长期未决两行均在下一轮被发现。只验证存储条件和发现顺序，未模拟真实治理停机或远端提交。

**签名复验。** 2026-12-24 使用 SDK 11.0.101 Roslyn、net11.0 引用集和 C# 14、15，从 Design 取公开声明并以抛异常方法体补齐，Core 为最小身份、时钟声明，CF18 为真实接口文本。分别编译主包、桥包和上方消费片段，再单独编译构造桥的宿主，均通过。移除 Runtime 编译引用，两次宿主均报 CS0012。再取 Governance 的 ICapacity、Parallel 的请求、Parallel.Execution 的运行视图及 IParallelRuns、Reliability 的 IAtomicStore 等公开签名，分程序集编译上方 AdmitPaidAsync、NextCheck、SweepPageAsync，包括 RequireVersion 和 DueAfterAsync。两版均成功，删除治理 StartAsync 的上下文均报 CS7036。Python 独立复算两个 H 向量。SQLite 内存夹具为五场运行各插入两次相同绑定、再换钱包，按初始阶段条件更新派发权，按 RunId 和 Operation 分别查重发布与结算。整批、增量、全复用、空快照、迟确认全命中的实扣分别为 60、20、0、0、0 Credits，共三笔结算。用首片作启动条件的末例保留在 Held。仅证明签名与简化状态预期，未验证 net10.0 资产、真实实现或运行时。

### 上游复验与权利边界

2026-12-24 对指定 tag 以 `git rev-parse HEAD` 核对下表提交。OpenMeter v1.0.0-beta.242 采用解引用后的提交，Go 1.27.4 在仓根执行 `go test -p 3 -count=1 -v ./openmeter/credit/grant ./openmeter/credit/engine ./openmeter/credit/balance`，三个包共 20 个顶层测试通过。上游 100 额度消耗 110、保留超支、按 50 重置后剩 40。Kx 拒绝主动超扣，撤款产生的旧期缺口单独阻断。Paddle Node SDK v3.13.0，避开主分支预发布版。Node 24.23.0、pnpm 11.25.0 在其仓根执行 `pnpm install --frozen-lockfile --ignore-scripts` 和 `TZ=UTC node node_modules/jest/bin/jest.js --runInBand --coverage=false src/__tests__/notifications/`，三套 95 项通过，含 Node、Edge 原文验证和事件解析。均未运行上游完整服务或接入真实支付。

[OpenMeter 根许可](https://github.com/openmeterio/openmeter/blob/5e02edf78952d30c9c9870c70d7be5c52c5d6ecf/LICENSE#L2-L16) 与 [Paddle SDK 根许可](https://github.com/PaddleHQ/paddle-node-sdk/blob/fbf59d0a524415da895260edb144c44b14b5197c/LICENSE#L1-L15) 为 Apache-2.0。OpenMeter 另有 [Benthos 内部目录 MIT 文本](https://github.com/openmeterio/openmeter/blob/5e02edf78952d30c9c9870c70d7be5c52c5d6ecf/collector/benthos/internal/LICENSE#L1-L18)。仅观察行为，不复制实现、测试、商标或数据，不添加依赖。实际再分发须逐文件核对许可、归属、变更和通知义务，服务和商户授权另审。权利无法确认时移除相关素材与接入，保留自造向量和独立实现。

## 上游行为与实施映射

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
|---|---|---|---|---|
| 1 | [NewStartingSnapshot](https://github.com/openmeterio/openmeter/blob/5e02edf78952d30c9c9870c70d7be5c52c5d6ecf/openmeter/credit/balance/balance.go#L10-L34) | [当前及未来来源](https://github.com/openmeterio/openmeter/blob/5e02edf78952d30c9c9870c70d7be5c52c5d6ecf/openmeter/credit/balance/balance_test.go#L14-L41) | 仅当前有效额度可准入，按整数和钱包串行预扣。 | CR01 两 Hub 争同一份额度。 |
| 2 | [ActiveAt](https://github.com/openmeterio/openmeter/blob/5e02edf78952d30c9c9870c70d7be5c52c5d6ecf/openmeter/credit/grant/grant.go#L79-L113) | [起点与失效边界](https://github.com/openmeterio/openmeter/blob/5e02edf78952d30c9c9870c70d7be5c52c5d6ecf/openmeter/credit/grant/grant_test.go#L185-L221) | 右端不含，跨期履约仍落原期。 | CR06 到期不能再次启动。 |
| 3 | [按阶段使用续期额度](https://github.com/openmeterio/openmeter/blob/5e02edf78952d30c9c9870c70d7be5c52c5d6ecf/openmeter/credit/engine/run.go#L153-L190) | [后续变更不重复续期](https://github.com/openmeterio/openmeter/blob/5e02edf78952d30c9c9870c70d7be5c52c5d6ecf/openmeter/credit/engine/run_test.go#L805-L854) | 按已证实交易来源和修订序号归并，升级仅补差。 | CR07 乱序与重复不重置余额。 |
| 4 | [reset](https://github.com/openmeterio/openmeter/blob/5e02edf78952d30c9c9870c70d7be5c52c5d6ecf/openmeter/credit/engine/reset.go#L24-L56) | [结转超支](https://github.com/openmeterio/openmeter/blob/5e02edf78952d30c9c9870c70d7be5c52c5d6ecf/openmeter/credit/engine/reset_test.go#L144-L209) | 保留旧期缺口单独复核，拒绝通过续期抵销。 | CR08 旧债阻断及反转。 |
| 5 | [ExactlyForGrants](https://github.com/openmeterio/openmeter/blob/5e02edf78952d30c9c9870c70d7be5c52c5d6ecf/openmeter/credit/balance/balance.go#L68-L86) | [等量换键与缺项](https://github.com/openmeterio/openmeter/blob/5e02edf78952d30c9c9870c70d7be5c52c5d6ecf/openmeter/credit/balance/balance_test.go#L50-L90) | 来源集合以外复核原始请求和全部终局。 | CR15 同数量替换回执也失败。 |
| 6 | [验证原文与时差](https://github.com/PaddleHQ/paddle-node-sdk/blob/fbf59d0a524415da895260edb144c44b14b5197c/src/notifications/helpers/webhooks-validator.ts#L32-L50) | [原文与边界](https://github.com/PaddleHQ/paddle-node-sdk/blob/fbf59d0a524415da895260edb144c44b14b5197c/src/__tests__/notifications/webhooks-validator.node.test.ts#L31-L100) | 私有入口验签后再解析并持久去重。 | CR14 改空白与时间窗口。 |
| 7 | [两种调整事件](https://github.com/PaddleHQ/paddle-node-sdk/blob/fbf59d0a524415da895260edb144c44b14b5197c/src/notifications/helpers/webhooks.ts#L81-L92) | [调整解析](https://github.com/PaddleHQ/paddle-node-sdk/blob/fbf59d0a524415da895260edb144c44b14b5197c/src/__tests__/notifications/notifications-parser.test.ts#L159-L160) | 分离获批退款、待核与拒付，按行对账。 | CR14 调整先于交易仍只发净额。 |
| 8 | [订阅和交易事件](https://github.com/PaddleHQ/paddle-node-sdk/blob/fbf59d0a524415da895260edb144c44b14b5197c/src/notifications/helpers/webhooks.ts#L153-L190) | [订阅、完成与已付](https://github.com/PaddleHQ/paddle-node-sdk/blob/fbf59d0a524415da895260edb144c44b14b5197c/src/__tests__/notifications/notifications-parser.test.ts#L193-L216) | 事件解析不授权发放，按交易、订阅和调整共同确认。 | CR14 paid、completed 和降级。 |
