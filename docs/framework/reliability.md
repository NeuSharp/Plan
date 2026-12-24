# Reliability · 从写入结果到故障恢复

锁定 Design 的 `docs/framework/reliability.md`。主包 `src/Kx.Reliability/`，叶包 `src/Kx.Reliability.Sqlite/`，镜像测试目录 `tests/Kx.Reliability.Tests/`、`tests/Kx.Reliability.Sqlite.Tests/`。前两阶段独立在 Core、Messaging 的公开契约上推进；本地与云适配等 SQ-TX 的对应执行器。以下实测仅覆盖存储原语。

## M1 合同与负例

- REL24 先冻结 8 次上限、原有效期、失联和 canClaim 观测表，不引入新的发送接口。REL25 在 `OrderedInbox.cs` 手列 InboxPosition 和 OrderedInbox 的公开签名、MSG21 帧与 13 字节游标。明确 consumer 与 consumer.apply 不能被其他收件器占用。只用 Core、Messaging 声明，不依赖执行、存储或宿主实现。

- REL23 用 `CapabilityTests.cs` 单独编译只写 Cell、只收消息、业务写加意图、仅中继四个消费者。M2 在 `EffectTargets.cs` 允许空表，拒绝未知目标。空表写一条 Cell 后 Enqueue 非法目标，业务行、操作行和意图均不能出现。只写 Cell 可成功，入站同帧重复只应用一次，两例构造 Relay、Worker、Scheduler 和 Integration 的次数为零。
- M3 把生产者与中继分在两个独立事件，写后中断、持久接单但业务未回复、重启再 Pump，按原键和版本核对。撤掉可恢复唤醒时依赖发布的入口拒绝就绪，只写 Cell 或仅入站仍可运行。停止新投后保留旧目标，旧意图未核销前删绑定必须被拒绝。M4 用同一真实库复验无跨库原子承诺，独立安装 Sqlite 叶包不引入 Execution、Scheduler、Batch、Integration 或 Resilience。

- 分别用同租户同持久资源与同版冻结目标表组装 InboxHandler 和 OutboxRelay，每事件一个新域和新 SqliteJournal，前域释放后才开始后域，访问旧租约必须失败；M1 只编译叶包声明，M2 将 Journal 换成内存模型，M3 运行同一消费者与真实叶包。检查两程序集各一个 Kx.Generation=1。REL01 另注入 tenantId=A 的存储和 B 上下文，所有方法在首次读写前拒绝，错误为 reliability.invalid。
- `Contracts.cs`、`AtomicWriter.cs` 定义冻结写集。REL01 测试原请求、响应、Effect 提交后篡改，回读不变。两次 Put 同键、17 个意图、超限字节、空租户、版本递增越界和回调抛错均零提交。`src/Kx.Analyzers/Features/Reliability/` 及配套测试覆盖 async void、捕获 writer 到字段、嵌套 Commit 的 001..003 诊断。
- `OperationStoreTests.cs` 用独立内存模型先给 REL02，100 个并发同租户同键同请求仅 1 个 Committed，99 个 Duplicate，回调次数允许 1..100，业务行版本只增一次；换正文 Conflict，换授权租户或消费者名独立提交。并发取消后不得泄漏写者。

- REL17 在 `Features/Messaging/CommittedListenerTests.cs` 手列 Inventory 的声明和预期。M2 用真实主包及手写适配器验消费，F16 加同一驱动实际编译可靠标记，核对三个独立消费名、两个 External 目标、一个 stock 输入。加 AfterCommitTo 后新增一个 Frame 目标。重复 consumer、错误 writer、异步方法各编译一次，分别 KXMESSAGING001、002、002。Sqlite 版本仅在显式引用叶包时成立。普通 Inbox 条件为 false 后重投，操作记录 1、业务写入 0、谓词 1、Ack 2。

## M2 主实现

- REL24 `OrphanTests.cs` 让同一行在租约有效期内拒绝第二个领取者，等于截止前后各断一次。旧未知、attempt=1、新租期 30000，剩余 30001 才能按原键重新发送，剩余 30000、能力撤回、attempt=8 均入 NeedsReview。目标可用但过载时 canClaim=false 只改 due，计数、fence、created_ms 和 prior_unknown 不变，恢复时重算窗口。再令后一次明确未发，禁止覆盖前一次未知为 Dead。已 Done、回复 null 的队列丢失事件只能由上层查账，不得把该行改回 Ready。
- REL25 `OrderedInboxTests.cs` 以显式 `stock.x` 消费者接收 x.2、x.2、x.1、x.3。首帧落 `01000000000000000000000002`，重投无新行，号 1 前 DrainAsync(8) 返回 0。收到 1 与 3 后按两次 DrainAsync(2) 得 2、1，业务只见 1/2/3，原帧换一个字节同号隔离。空游标先送 32 应得 0x80000000，33 仅 Retry(5)，测无符号移位。补测缺页、错流、极值溢出、派发后取消、双 Drain 竞争、apply 抛错及去掉框架两项后恰 14 个与 15 个变更。两名调用者可各进回调，仅一次原子业务提交。未选顺序输入，普通 Inbox 不读序列页。

- `AtomicStore.cs` 用模型完成操作表、写集、守卫与强读核对。叶包 `SqliteJournal.cs`、`SchemaV1.cs`、`GuardedBatch.cs` 同时按 M1 接口准备，待 SQ-TX 后在 M3 实库复跑。REL03 调用 stage 后、提交时、提交后解码、外层 DO 输出门失败四点中断。核对业务行、操作表、意图、触发器计数和 guard 清空。未知结果不得自动发布或重做业务。
- `OutboxRelay.cs`、`InboxHandler.cs` 使用手动时钟。REL04 第 1..8 次 NotSubmitted 可重试按 1、2、4、8、16、32、64 秒延期后 Dead，永久失败直接 Dead。REL05 两个 Pump 对同一行抢占，恰好一个获得；30 秒到期后新租约落库，旧租约回调必须 0 行更新。REL06 非幂等接收端发送后断线转 NeedsReview，ResolveAsync 错误 fence 和 Unknown 证明均拒绝。以同名键在另一个租户预置 Done。ReadReviewFenceAsync 只向有权限的原租户核对者返回当前版本，未授权零查库，无关租户读 null。两名核对者持同一 fence，依次交换获胜顺序，首笔证明 Accepted 后确认丢失，第二笔 ResolveAsync 报 reliability.stale。重启 LookupAsync 回读首笔回复，ReadReviewFenceAsync 返回 null，kx_resolution 只有一行，外部派送计数不变。撤销写许可后即使持正确版本也禁止提交。
- REL07 收到 A 成功、B 故障、C 重复 A，期望 Ack、Retry、Ack 且仅一次 A 的业务提交。发送成功后本进程退出，接收方重投时验证 Inbox。未知结果先核对操作表，不依赖进程内去重。

- REL18 在 `CommittedEventsTests.cs` 用手工 ICommittedEvents，F16 再以同一驱动生成的 CreateCommitted 和 CreateSink0/1 对照，目标依次为 events.catalog、events.ledger，按 bin.7 生成两个不同键，核实 `3_evt5_bin.713_events.ledger` 的完整帧 Id。操作查重后推进时钟，再次 Open(7) 返回原响应，库存 1、意图 2。变更请求字节返回 Conflict，新增意图 0。把第二个订阅写入做成超限，库存、意图和操作全为 0。只通过普通 PublishAsync 的对照意图数为 0。

## M3 集成故障与已做的存储差分

- REL24 在 `SqliteJournal.cs` 按持久列重开库，逐个切断领取后、外调后、落回执后、上层转发前。已接收未记账的目标记录完整业务键及原字节，持有者 A 迟到与 B 按有效期重新领取交错，不应增加有效业务提交数。负控丢弃 prior_unknown 并把后次拒绝写 Dead，必须检出错误终态。REL25 在 `tests/Kx.Reliability.Sqlite.Tests/OrderedRecoveryTests.cs` 用两个真实会话，收 2 后重启、1 先提交游标再丢确认。再开库补 3，核对原 Operation 和连续前缀。负控强行取最大号跳过缺口，2/1/3 必须漏掉 1。分两次提交游标与业务的负控必须观察到错位。M3 不需要真实队列。

2026-12-23 在 Python 3.15.3 自带 SQLite 3.55.0（文件库双连接）、Node 24.23.0、Wrangler 4.176.0、Miniflare 5.20261216.0、workerd 1.20261216.1（compatibility_date=2026-12-01，本地 D1 batch 与 DO transactionSync）分别做了以下按序探针。无 Kx 运行时代码、真实网络或云账单验证。REL08 在实际适配器中保持同一组对照，每次重新读库。另以两个独立请求验证 DO 跨调用可见性。

```sql
CREATE TABLE guard(ok INTEGER NOT NULL CHECK(ok=1));
CREATE TABLE item(tenant TEXT,name TEXT,version INTEGER NOT NULL,body TEXT,PRIMARY KEY(tenant,name)) WITHOUT ROWID;
CREATE TABLE intent(tenant TEXT,id TEXT,body TEXT,PRIMARY KEY(tenant,id)) WITHOUT ROWID;
CREATE TABLE trace(name TEXT);
CREATE TRIGGER after_item AFTER UPDATE ON item BEGIN INSERT INTO trace VALUES(new.name); END;
INSERT INTO item VALUES('a','job',1,'ready'),('b','job',1,'ready');
```

每组执行 `UPDATE item SET version=version+1,body=:id WHERE tenant=:t AND name='job' AND version=:v`，紧接 `SELECT changes()`、`INSERT INTO guard VALUES(changes())`、`INSERT INTO intent VALUES(:t,:id,'send')`、`DELETE FROM guard`。失败退出整组，末行负控只移除 INSERT guard。

| t / v / id | 三端观察 | (a 版本,b 版本,意图数,trace 数,guard 数) |
| --- | --- | --- |
| a / 1 / a1 | 直接计数 1 | 2,1,1,1,0 |
| a / 1 / bad | CHECK 失败 | 2,1,1,1,0 |
| a / 2 / a1 | 主键冲突，先前的 UPDATE 和触发器一起撤销 | 2,1,1,1,0 |
| b / 1 / a1 | 同名跨租户提交 | 2,2,2,2,0 |
| a / 1 / phantom | 无守卫时直接计数 0，仍插入孤儿意图 | 2,2,3,2,0 |

REL09 在独立云命名空间运行上述对照与 F17，真实队列发送已接受、写回前强停，重启两次。必须记录同键可重投、单次消费者效果、最终 Done，未声明幂等的相同实验停在 NeedsReview。不得用本地 SQLite 错误文本推断生产未知状态。

### 数据迁移负例

REL10 往返 SQL NULL、空 BLOB、单字节 00、00ff、文本 '00ff' 以及 2^53−1 与越界整数，检查 typeof、长度与原始内容。对照 EffectReply 三个固定向量，拒绝未定义枚举、截断、尾字节与未登记错误。REL11 在数据库迁移半途、版本写入后丢确认两处中断，先强读 schema 与意图集合，再做重启。保留旧去重请求、Done 回复、NeedsReview 和 fence，新实例不得将未决行当成可重发。

### 回执证据链

- REL12 在 `OutboxRelayTests.cs` 把可复用目标设 t=100、去重 61000ms。第一次 Unknown，1100 再领，第二次明确永久 NotSubmitted，期望 NeedsReview 而非 Dead，人工提交只覆盖第二次的证明无效。改窗口为 31000ms 时下一租约正好抵达 31100，首轮即停止自动重发。取消、超长回复 32769、Accepted 附错误、Leased 到期各单独走一次，检查无证据不会直接变为成功或明确未发。
- REL13 在 `RelayLookupTests.cs` 验证三种未决码、Done 的 null 与空回复、死亡记录的最终码。把租约截止设 30100，30100 与 30101 的旧持有者回写皆零行。另让第一行取得租约后在发出前过期，PumpAsync 返回 1，物理发送 0 次。32 个旧版键预检拒绝后全部仅顺延 30000，下一轮立即领到第 33 行，前 32 行 attempt、fence 与首次有效期均不变。给长期 Inbox 目标传 long.MaxValue，持久截止为 253402300799999。模拟重启后撤销去重能力，历史 Unknown 不再派发。对照 Analyzer 协议元数据与 REL01。

- REL19 用 jobs 持久切片和 worker 的队列入口对照本地订阅和 Frame 外发。一项完成，另一项收到提交后断线，核对原帧、同键 Inbox 和独立完成状态。撤销准入后本轮领取与业务调用均为 0，恢复授权才续派。保留旧绑定重启，缺旧处理器不得把意图转 Done。给从未部署过 Inbox 的目标注入 Unknown，应停在 NeedsReview。
- REL20 在应用消费项目将同一命令分别经 ISqliteAtomicWriter 和 Data 的 IWriteSet 桥运行。用同一时间与隔离数据库对比四个 Effect 字段、响应、操作键和业务版本。业务 CAS 为零时两条路径均无孤立意图。负控把发布改为第二事务并在中间中断，校验必须发现业务已提交而事件数为 0。另在同一写集用只读父行 EXISTS 限制子项 INSERT SELECT、UPDATE 和 DELETE，三个动作独立建库。父行同租户可见时各直接影响一行，缺失、软删或只存在于另一租户时影响零行，整组业务、意图与本次操作记录均不提交。跨库、多个写目标或不明副作用在派发前拒绝，负控拆成父预读后裸写须检出。F17 另把 EXISTS 的父查询改为同文件第二连接，ExpectOne 的 FreezeMutation 必须抛 ArgumentException。让调用者吞掉此错，或吞掉 RequireSession 的异域异常，随后再尝试 Publish。两者都必须让回调整体失败，业务批派发 0、三类表均无新增。对照同会话视图，登记后篡改绑定原数组仍写入冻结值。Data 联验复用 F30 的 TenantCommitTests.cs。本例不使两个运行包彼此引用。

### REL21 · 本机进程退出与双订阅重放

2026-12-23 实测 Python 3.15.3 和 SQLite 3.55.0，本地文件使用 WAL、synchronous=FULL。计数按订单、意图、Inbox、实际业务写入、Done 排列。生产事务提交前退出为 `0/0/0/0/0`，重做并在提交后退出为 `1/2/0/0/0`，stock 接收事务提交后、标 Done 前退出为 `1/2/1/1/0`。重开处理全部未完成项得到 `1/2/2/2/2`，取消收件去重的负控得到 `1/2/0/3/2`。两个目标均显示完成时仍可能多执行一次。该实验只验证进程退出时 SQLite 事务和去重效果，未模拟断电、网络、租约、D1、DO 或 Kx 运行时。

在空临时目录把下列内容保存为 proof.py 后执行 `python3 proof.py`。子进程退出码 23 是故障注入。重跑另用空目录。

```python
import sqlite3, sys, os, subprocess
P=sys.argv[3] if len(sys.argv)>1 else None
def open_db():
    c=sqlite3.connect(P,isolation_level=None)
    c.execute('PRAGMA synchronous=FULL')
    return c
def cut(label):
    if len(sys.argv)>1 and sys.argv[1]==label: os._exit(23)
def produce(c):
    c.execute('BEGIN IMMEDIATE')
    c.execute("INSERT INTO orders VALUES (7)")
    c.execute("INSERT INTO effects VALUES ('stock',0),('mail',0)")
    cut('before')
    c.execute('COMMIT')
    cut('after')
def consume(c,k,guard):
    c.execute('BEGIN IMMEDIATE')
    if not guard or c.execute("INSERT OR IGNORE INTO inbox VALUES (?)",(k,)).rowcount:
        c.execute("INSERT INTO writes VALUES (?)",(k,))
    c.execute('COMMIT')
    cut('delivered')
    c.execute('UPDATE effects SET done=1 WHERE k=?',(k,))
if len(sys.argv)>1:
    c=open_db()
    if sys.argv[1]=='delivered': consume(c,'stock',int(sys.argv[2]))
    else: produce(c)
    sys.exit(2)
print(sys.version.split()[0], sqlite3.sqlite_version)
for guard in (1,0):
    P=f'proof-{guard}.db'
    assert not os.path.exists(P)
    c=open_db()
    c.executescript('PRAGMA journal_mode=WAL; CREATE TABLE orders(id INTEGER PRIMARY KEY); CREATE TABLE effects(k TEXT PRIMARY KEY,done INT); CREATE TABLE inbox(k TEXT PRIMARY KEY); CREATE TABLE writes(k TEXT);')
    c.close()
    for mode in ('before','after','delivered'):
        assert subprocess.run([sys.executable,__file__,mode,str(guard),P]).returncode==23
        c=open_db()
        def counts(): return tuple(c.execute('SELECT count(*) FROM '+t).fetchone()[0] for t in ('orders','effects','inbox','writes','effects WHERE done=1'))
        print(guard,mode,counts())
        if mode=='delivered':
            for k, in c.execute('SELECT k FROM effects WHERE done=0 ORDER BY k').fetchall(): consume(c,k,guard)
            print(guard,'replayed',counts())
            assert counts()==(1,2,2*guard,3-guard,2)
        c.close()
```

### REL22 · 从租户待核列表进入单键核对

- M1 手写 `ReviewReaderTests.cs`，A 有待核 a、b、c 和已完成 ba，B 有待核 aa。M2 在 Sqlite 叶包 ReviewReader.cs 对签名夹具实现，Journal 内部仅发单次参数化 SELECT，首页和续页拆成两条固定形状。M3 在 SQ-TX 就绪后换用实际 Journal。每页 2 行，先见 a、b 和 NextKey=b，关闭重开再见 c、null。A/a 已核清后补入 A/ab，从 b 继续仍为 c，新一轮从头应见 ab、b。页间撤回权限，读取次数 0。将 b 改为已终局再用首屏选中它，核对端口、落账、派发均 0。M4 从独立安装的叶包分别验证 Local、绑定到当前对象的 DO、D1 主库强读，缺少强读能力时禁止进入副本路径。结果、日志、追踪均不得出现负载哨兵。
- 2026-12-24 本地原语对照。Python 与 SQLite 3.55.0 文件库按上文列和 `(tenant,state,due,key)` 索引实测，两个查询计划均用该索引，无排序临时树。去掉租户条件首屏含 aa，`key>=?` 让 b 重复，`due=NULL` 使整页为空。强退后续读另由 REL21 覆盖。此处只确认 SQL 选择性、重开和翻页语义，产品 Reader 与云端另验。

## M4 发布验收

- 主包发布消费者去掉 Sqlite 与所有云包，单独测试空目标表、普通收件和顺序收件。Sqlite 叶消费者重启并按原键读回上述两类记录。回退前保留旧线路、原账本、所有未决页、操作键、可核实目标与历史错误码。撤权后 Pump、补投、Drain 均不得进入受保护业务。F17 在真实主库按 REL24 / REL25 重跑，F16 加真实队列与 MSG21，E17 另验接单与业务完成之间退出。没有 C 的队列、数据库时钟和外层提交证据，不可签云端通过。
- 在下表锁定的 Temporal Server 源树用 Go 1.27.4 跑 `go test -count=1 ./common/retrypolicy`、`go test -count=1 ./service/matching -run 'TestBacklogManager_Pri_Suite/TestCompleteTask_OutOfOrder$'` 均通过。SQLite 3.55.0 对 `SELECT coalesce(?+30000<? AND ?<8,0)` 绑定 now=0、(截止,attempt)=(30001,1)/(30000,1)/(90000,8)/(NULL,1) 得 1/0/0/0。Python 3.15.3 用 itertools.permutations(range(1,6)) 遍历 120 种次序，每组追加首号。SQLite 按号唯一插入，首插同事务做 `mask=mask | (1 << (n-last-1))`，循环在低位为 1 时同事务写 last+1 对应业务、last 加 1 和 mask 右移。120 组均为 (5,0) 且有 5 条业务行。把游标直接改成 max(last,n)，输入 2/1/3 只写 2 和 3。该有限模型未覆盖主包、宿主权限、工作线程与真实队列故障。

独立安装两个包，最小可靠包不引入 SQL。NativeAOT 与当前 NetWasm（N） 分轨重放主包模型与对应已验证宿主。以 1/8/16 个变更及 1%/50% 重复率对比直接手写事务，记录每次 batch 数、持有的缓冲字节、失败回收、每秒有效提交和 p99。每次 Commit 写入最多一批，零误投与零过期写入为硬门槛。

- 将 REL17 的队列入口纳入 `dotnet kx test-slice worker`，REL18–REL21 的持久行为纳入 `dotnet kx test-slice jobs`。REL21 的精简模型单列，产品测试须在真实 Journal 上复放相同三个中断点。交付各目标状态、核对次数、操作及业务行计数，禁止仅以全批 Done 判定。

## 文档校验

在 Plan 仓另用 `python3 eng/ci/outbox.py` 复核五组本地 SQLite 精简对照及大整数负控，原始三端差分仍按 REL08 单独验收。在 Plan 仓运行 `python3 eng/ci/schedule.py --module reliability` 查阅模块依赖与派发状态。产品测试按阶段保留用例 ID、宿主、上游快照、输入、期望、实际、计数与失败原始证据。文档检查不能替代宿主验收。

### REL14–REL16 原子条件和证据来源

- REL14 在 `GuardedBatchTests.cs` 对 Job v8、Slot v6 与组 v1 预置截止 30100，暂停在写事务前。30099 且版本一致写入一次；30100/30101 即使无人接管也拒绝；仅换 Slot 为 v7 同样拒绝。观察原 Operation、业务、事件、意图、guard 均无新增。到期扫描反向检查 [30100,∞)。首次成功后 30101 重发原操作仍是 Duplicate。分页置 33 条同 due 的两位 ID，从 01 到 33，首取 32，第二页仅 33，游标不能重复 32。
- REL15 在 `InboxHandlerTests.cs` 对相同 ID、Kind、版本与时间，发送 `{"a":1,"b":2}`，换 receipt 和 attempt 重投同一帧，再将字段次序颠倒。两个 DTO 解码相同，结果依次为提交、重复、冲突隔离，确认隔离才 Ack。仅改 CreatedUnixMs 同样隔离。业务写入共 1 次。
- REL16 在 `RelayLookupTests.cs` 注册 Queue/Frame/External，重复目标拒绝。普通队列首发和重启使用相同 created_ms，帧路由不重复封装，ID 错配变未知。固定 fence=4、attempt=2，人工给 NotSubmitted 而端口仅能证明第 2 次时拒绝；证明全覆盖但核对后 fence=5 报 stale；同版本全覆盖才单次写入 Dead 和 resolution。空回复与 null 不相等。
- REL23 用同一意图分别访问空表、已登记无去重和 61000ms 目标，TryGetDedupMs 依次 false/null、true/null、true/61000。前者整批撤销，中者可首发，断线或租约过期后重开转待核，ReviewAsync 的 UntilUnixMs=null、PriorUnknown=true，二次发送为 0；后者保留首次有效期。REL10 给 External 登记 `new KxError("stock.denied","denied",false)`，再以 true 或其他消息重登应拒绝。合法永久拒绝入 Dead 后重开，LookupAsync 三字段相等。删除旧码禁切换，库内换成未知码拒读，线上的 Retryable 反转拒收。

## 上游行为与实施映射

Temporal Server 固定在 `3d5633b060526deb3c357ed5158a7518b1004c45`，[MIT 许可](https://github.com/temporalio/temporal/blob/3d5633b060526deb3c357ed5158a7518b1004c45/LICENSE#L1-L23) 列明 Temporal 和 Uber 的版权及副本声明要求。仅对照行为与测试，不引入服务端、SDK 或 Go 依赖。

唯一主参照为 Spring Modulith 的事件发布登记机制。读取稳定版 2.2.0 与 main 提交 `9115f1d89ff292f97c2d5db7f771d3611af9834b` 的 [DefaultEventPublicationRegistry.java · store](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-core/src/main/java/org/springframework/modulith/events/core/DefaultEventPublicationRegistry.java#L102) 和 [DefaultEventPublicationRegistryUnitTests.java · releasesInProgressPublicationsIfPublishingTransactionDoesNotCommit](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-core/src/test/java/org/springframework/modulith/events/core/DefaultEventPublicationRegistryUnitTests.java#L266)。采用 main 新增的提交失败清理语义，Kx 将注册记录和写集放入同库原子边界，避免依赖 JVM 事务同步器。下表去重键、租约、字节格式与宿主中断均为 Kx 增补测试。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [DefaultEventPublicationRegistry.java · store](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-core/src/main/java/org/springframework/modulith/events/core/DefaultEventPublicationRegistry.java#L102) | [DefaultEventPublicationRegistryUnitTests.java · obtainsCorrectInProgressPublicationForIdenticalEvents](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-core/src/test/java/org/springframework/modulith/events/core/DefaultEventPublicationRegistryUnitTests.java#L97) | `AtomicWriter.cs` 将事件和目标的对应关系扩为租户、消费者、稳定键及原始字节，拒绝越权和重复 Put。 | REL01 非法写集零提交，REL02 同键 100 个竞争者只提交一次。 |
| 2 | [JdbcEventPublicationRepositoryV2.java · create](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-jdbc/src/main/java/org/springframework/modulith/events/jdbc/JdbcEventPublicationRepositoryV2.java#L288) | [JdbcEventPublicationRepositoryV2IntegrationTests.java · shouldPersistAndUpdateEventPublication](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-jdbc/src/test/java/org/springframework/modulith/events/jdbc/JdbcEventPublicationRepositoryV2IntegrationTests.java#L111) | `SchemaV1.cs` 与 `GuardedBatch.cs` 将 JDBC 发布写入改为同组业务变更和意图，直接行数用约束强制验证。 | REL08 过期版本失败且意图数仍为 1，负控出现 phantom。 |
| 3 | [DefaultEventPublicationRegistry.java · afterCompletion](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-core/src/main/java/org/springframework/modulith/events/core/DefaultEventPublicationRegistry.java#L115) | [DefaultEventPublicationRegistryUnitTests.java · releasesInProgressPublicationsIfPublishingTransactionDoesNotCommit](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-core/src/test/java/org/springframework/modulith/events/core/DefaultEventPublicationRegistryUnitTests.java#L266) | `AtomicStore.CommitAsync` 分离回滚、父事务未定与结果未知，先查操作行再确认。 | REL03 四个中断点均无半份记录，未知状态零重跑。 |
| 4 | [JdbcEventPublicationRepositoryV2.java · markResubmitted](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-jdbc/src/main/java/org/springframework/modulith/events/jdbc/JdbcEventPublicationRepositoryV2.java#L412) | [JdbcEventPublicationRepositoryV2IntegrationTests.java · claimsResubmissionOnce](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-jdbc/src/test/java/org/springframework/modulith/events/jdbc/JdbcEventPublicationRepositoryV2IntegrationTests.java#L532) | `OutboxRelay.cs` 的 PumpAsync 用状态与 fence 竞争租约，替代简单的重新提交标记。 | REL05 两次抢占仅一次成功，过期写回 0 行。 |
| 5 | [DefaultEventPublicationRegistry.java · markFailedOrAbandoned](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-core/src/main/java/org/springframework/modulith/events/core/DefaultEventPublicationRegistry.java#L459) | [DefaultEventPublicationRegistryUnitTests.java · marksPublicationAsAbandonedWhenAbandonPolicyApplies](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-core/src/test/java/org/springframework/modulith/events/core/DefaultEventPublicationRegistryUnitTests.java#L142) | `OutboxRelay.cs` 按明确未提交和未知效果分流，后者禁止无幂等重投，ResolveAsync 要求当前栅栏。 | REL04 第 8 次明确失败进入 Dead，REL06 未确认进入 NeedsReview。 |
| 6 | [JdbcEventPublicationRepositoryV2.java · markCompleted](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-jdbc/src/main/java/org/springframework/modulith/events/jdbc/JdbcEventPublicationRepositoryV2.java#L320) | [JdbcEventPublicationRepositoryV2IntegrationTests.java · doesNotResubmitCompletedPublication](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-jdbc/src/test/java/org/springframework/modulith/events/jdbc/JdbcEventPublicationRepositoryV2IntegrationTests.java#L665) | `InboxHandler.cs` 独立提交消费效果与去重结果，成功后才 Ack。 | REL07 顺序为 Ack、Retry、Ack，REL09 与 F17 重启两次仍只消费一次。 |
| 7 | [JdbcEventPublicationRepositoryV2.java · findIncompletePublications](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-jdbc/src/main/java/org/springframework/modulith/events/jdbc/JdbcEventPublicationRepositoryV2.java#L474) | [JdbcEventPublicationRepositoryV2IntegrationTests.java · shouldSilentlyIgnoreNotSerializableEvents](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-jdbc/src/test/java/org/springframework/modulith/events/jdbc/JdbcEventPublicationRepositoryV2IntegrationTests.java#L233) | `SchemaV1.cs` 保留原始 BLOB，明确拒绝损坏状态，不沿用跳过无法反序列化对象的行为。 | REL10 空 BLOB 与 NULL 可区分，REL11 升级中断后未决行零自动重发。 |
| 8 | [DefaultEventPublicationRegistry.java · store](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-core/src/main/java/org/springframework/modulith/events/core/DefaultEventPublicationRegistry.java#L102) | [DefaultEventPublicationRegistryUnitTests.java · usesCustomClockIfConfigured](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-core/src/test/java/org/springframework/modulith/events/core/DefaultEventPublicationRegistryUnitTests.java#L56) | Prepare 一次读取时钟，每个目标独立编码和持久化。 | REL18 两个意图同一时刻、不同键，重投时不改时间。 |
| 9 | [JdbcEventPublicationRepositoryV2.findIncompletePublications](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-jdbc/src/main/java/org/springframework/modulith/events/jdbc/JdbcEventPublicationRepositoryV2.java#L473-L479) | [shouldPersistAndUpdateEventPublication](https://github.com/spring-projects/spring-modulith/blob/9115f1d89ff292f97c2d5db7f771d3611af9834b/spring-modulith-events/spring-modulith-events-jdbc/src/test/java/org/springframework/modulith/events/jdbc/JdbcEventPublicationRepositoryV2IntegrationTests.java#L108-L135) | 沿用 Spring Modulith 先查未完结发布再核实状态的做法，只分页返回待核摘要。 | REL22 分租户翻页，越权零查询，已处理项零重发。 |
| 10 | [IsRetryableFailure](https://github.com/temporalio/temporal/blob/3d5633b060526deb3c357ed5158a7518b1004c45/common/retrypolicy/retry_policy.go#L27-L62) | [TestIsRetryableFailure](https://github.com/temporalio/temporal/blob/3d5633b060526deb3c357ed5158a7518b1004c45/common/retrypolicy/retry_policy_test.go#L15-L63) | 先按终止、取消和超时分类。已外调的未知结果须另核去重能力和有效期。 | REL24 单次未发不能抹掉先前未知。 |
| 11 | [priTaskReader 连续推进](https://github.com/temporalio/temporal/blob/3d5633b060526deb3c357ed5158a7518b1004c45/service/matching/pri_task_reader.go#L483-L511) | [TestCompleteTask_OutOfOrder](https://github.com/temporalio/temporal/blob/3d5633b060526deb3c357ed5158a7518b1004c45/service/matching/backlog_manager_test.go#L706-L735) | 按连续前缀推进，业务写与前缀一起提交。 | REL25 先收 2 不应用，补 1 再按序提交。 |

并行顺序为 1 先行，2 和 4 可凭同一记录模型并行，3 接 2，5 接 4，6 和 7 在两条路径汇合后独立验证。回退时停止新租约与迁移，强读操作表、意图表和 schema 版本；仅切回能完整读取现有行的构建。无法证明外部结果时保留待核对状态。
