# Parallel · 多 Worker 分片执行和增量发布

F40 由 Parallel 负责，联合驱动名 ParallelRecovery，跨域业务 E23。三个项目使用 `src/Kx.Parallel/`、`src/Kx.Parallel.Execution/`、`src/Kx.Parallel.Cloudflare/`，各自同名的 `tests/<项目名>.Tests/` 和 `tests/consumers/<项目名>.cs`。命名空间、签名、协议和错码以锁定 Design 的 parallel.md 为准。无外部服务也能独立验收主包。宿主把并行选项加入 jobs 切片，普通 jobs 不增加队列或商业依赖。

## M1 冻结规则、声明和独立预期

PL01 `CrmGroupsTests.cs`。登记唯一阶段 totals、规则 amount v1，布局 crm v1，ChunkRows=50、FanIn=2、Buckets=1，窗口二。输入 A/u1，快照 s1，客户号 1..101 对应金额 1..101，Index=客户号−1，Key 为无前导零十进制客户号。输入九字节为一字节奇偶（奇为 1）和大端有符号八字节金额。第二份 s2 只改客户 51 金额为 61。规则按首字节产生 odd 或 even，状态只含金额，归并作 checked i64 加法。M1 用手写声明和以下两次调用锁定消费面，不依赖其他包的实现，预期值独立计算。后一次在首版 Published 后发起。

```csharp
var a = await runs.StartAsync(new ParallelRequest("crm-1", "crm", 1, s1), verified);
var b = await runs.StartAsync(new ParallelRequest("crm-2", "crm", 1, s2, "crm-1"), verified);
```

| 区间 | 输入客户号 | even | odd | 合计 |
|---|---|---|---|---|
| [0,50) | 1..50 | 650 | 625 | 1275 |
| [50,100) | 51..100 | 1900 | 1875 | 3775 |
| [100,101) | 101 | 无项 | 101 | 101 |
| s1 全部 | 1..101 | 2550 | 2601 | 5151 |
| s2 全部 | 1..101 | 2550 | 2611 | 5161 |

`Contracts.cs` 分开冻结三个命名空间的完整可空签名、枚举值、程序集元数据和入口。固定 s1 最终单页十六进制 `00000002000000046576656e0000000800000000000009f6000000036f6464000000080000000000000a29`。租户 A 的 crm-1 操作摘要为 `bd4fa5873f88d67bb7eff42c1669255ac6f2162d36b1acfe5b0dc8426be87d20`。M1 仅锁声明、手算预期、固定字节及坏例；M2 换主包，M3 再换实际持久桥，F40 才要求各域联合驱动。

## M2 只用 Core 的确定性计算

主包 Kx.Parallel 唯一直引 Core。实现 `ParallelPlan.cs`、`LayoutWire.cs`、`SortedFold.cs` 和 `BlockWire.cs`，禁用传递编译引用、运行时扫描、Task.Run、Parallel.For、线程池并行和阻塞等待。PL01 先由真实消费者执行 Count、Slice、Map、Merge、Encode、Decode，逐项断言上表。

- PL02 `PlanTests.cs`。乱序给出两个根 a、b 和依赖 b、a 的 finish，颠倒声明后同摘要、同拓扑，输入按 a 后 b。换 Rule 版本、改变依赖和桶数分别改变摘要。重复阶段、缺边、双终点、环、超 32 阶段、未知或多余规则注册、越界版本在首个读取前拒绝。构造后篡改原依赖数组、Map 返回的 byte[] 和外部字典，已冻结计划及页不变。
- PL03 `CutTests.cs`。0、1、49、50、51、101、9007199254740991 行逐一验证首尾及 Count，最后一档只定位三个序号，禁止预分配叶数组。负值、最大值加一、ChunkRows=0、FanIn=1、Buckets=3、空范围外序号均失败。256 桶固定 o1→125、A→204，改变并发窗与目标次序不改变桶。只对合法 ASCII 原字节求值，非法或超长键拒绝。
- PL04 `FoldTests.cs`。遍历三片的六种完成顺序，按序号组树，第一轮归并 0、1，2 原样上提，第二轮合并两份，结果逐字节一致。去掉目录占位、重录中间片，错误结果必须分别为 1376 和 8926。覆盖一片无输出、空快照和同键全部集中。将合并规则换成左右相减、整数平均的平均，规则登记前的多种括号顺序测试必须检出差异，checked 越界报 parallel.overflow。
- PL05 `WireTests.cs`。空向量为四个零。合法页在 M、A、N 逐字节相同。每个截断点、末尾多一字节、超长前缀、未配对代理、重复或逆序键、空状态和伪造 0xffffffff 项数在分配大数组前报 parallel.encoding。H("ab","c") 与 H("a","bc") 不同。原值相同而租户不同必须隔离。主动替换已登记摘要的原字节，禁止跨运行命中。
- PL06 `BoundedMergeTests.cs`。构造八个已排序流与交错、相同和跨页键，逐页调用主包，比较独立单遍字典的规范输出。PageBytes=1024 时测试恰好装满、再多一项、单项超一页、单行第十七项及 BufferBytes 少一。已满页不拉下一行，输入取消后无后续 Map 或写，记录峰值输入页数及解码、复制、输出缓冲。用枚举器在第二次并发读时抛错，并验证提前关闭只释放一次。持久流的实际推进与释放在 PL12 复测。
- PL07 `ScaleTests.cs`。按 50 行、扇入 8、单桶从 1 到 1000000 生成数据，逐层槽数 20000、2500、313、40、5、1，独子不建 Job。313 到 40 时最后一项直接上提，共 20000 个叶和 2858 个归并 Job，累计 22858。even=250000500000，odd=250000000000，合计 500000500000。新快照只改客户 51 后每层恰一份结果改变，总和加 10。再将全部键改为 hot，归并每父最多八份输入，最后一层只承载局部状态。增加高基数分布和 99% 热键，分别保存峰值活跃页、输出字节、桶直方图及槽空闲时间，禁止只测均匀数据。

## M3 持久控制与 Cloudflare 桥

`Kx.Parallel.Execution` 直引 Core、Parallel、Execution、Reliability、Messaging。`Kx.Parallel.Cloudflare` 直引 Core、Parallel、Parallel.Execution、Cloudflare.Runtime、Messaging、Messaging.Cloudflare、Providers、Providers.Cloudflare、Execution、Reliability。主包不反引桥。应用按实际引用另装 JobRuntime 所需 Resilience、可信身份适配、存储、模板与宿主。先用手写端口控制时序，再由 M 测试工程直引 Reliability.Sqlite 和实际本地驱动，控制区、两个工作区、共享块区各自单独文件，所有断点关闭重开。N 与 A 按同签名重放，不凭内存替身宣称跨资源原子性。

- PL08 `ParallelControlTests.cs`。用已验权目录启动 PL01 两次，只有一份 Planning。异快照同键拒绝。B/u2 不能读 A，撤回原权限后所有恢复入口先拒绝。按 limit=1 推进到两个槽全满，第三片不得再发。每次发送前已存 Sent、槽、原报文与意图。无策略先派 0、1，收妥 1 已核销却丢回复，才派 2。报告接收顺序为 1、1、2、0，第二次 1 无影响，直到 0 到达前水位为零。未发布读报 parallel.pending。逐次确认结果和读回 Published，原运行仍为 5151。另验不同来源双根合入一个后继，缺任一前驱绝不派发后继。
- PL09 `DeltaTests.cs`。冻结真实来源树，跟踪 InspectAsync 与 ReadAsync，增量只取 [50,100) 的原行，逻辑叶 Completed=3、Reused=2，重算两层祖先。重复提交 crm-2 不再撤回。将客户 51 改组、删除某键全部贡献及插入一行跨片，分别与全量结果逐项对照。移除旧值撤回得到 5212，必须检出。错根、伪造未变、版本漂移、错父、前序未发布和跨租户基线不能产生结果。PL07 百万档另验 19999 个叶复用，读取行数 50，目录查询次数单列。
- PL10 `ReplanTests.cs`。在中间叶开工前、进行中、完成后提交 Split，验证先封口一方获胜。若拆分胜出则原槽受控冻结，旧尝试确停后取 [50,75)、[75,100) 两段，局部归并为 3775。原修订迟报不能进入父掩码，目标不因重放改变。关闭旧代比较的对照必须检出双计或覆盖。单行超限、第五层拆分（上限四）、任务耗尽均停止。未发布时破坏一个已收块，进入 Checking，升代后只重建损坏支路及祖先；已发布时不得暗改原根。
  - 拆分先 CAS 为 Stopping，在执行区尚未写 done 时直接取消 Job。旧租约结果必须失败，目标封口、确停、核销后只发 stopped。确认前不得建子任务；确认后只生成两份描述。将同一 stopped 迟送到已换代且槽已复用的控制区，返回已登记，当前槽不变。若先有完整 done，走原报告核销，不能另造 stopped。
- PL11 `LeaseAndReportTests.cs`。每项在提交前、后及回复丢失处分别中断，覆盖 start、任务意图、块创建、JobLease.Require、done 与回调意图、父位、最终发布。另测 PendingParent、冲突、旧 fence、错 JobId、同 Id 异报告和旧命令 Revision。每次重开强读原操作与槽，未决不认成功。直接按公开协议手写 parallel.start 请求，依次改租户、计划摘要、快照、布局或控制存储，验证越权、异帧和未命中均不得冒充已受理。再用 JobWire 原帧与改变 Due 的帧强查 execution.start，只有相同初始凭证且独立停机证据齐全才允许无 done 封口。故意删掉 Require 再让旧持有者恢复，必须观察到违规结果。队列接受而无任务、任务完成无报告分别核查三次进入待核，不能凭 ACK 发布。验证 Pause、Resume、Cancel 与最后一片竞争，只存在一个终态。
  - 用同一目标的 IJobStore 和 IAtomicStore 装配 ParallelWork。分别在未进入 RunAsync、写 open 后、完成下游但未写 done 时 Cancel，观察 Execution 直接 Cancelled 且旧租约失效。以原 JobWire 和独立授权域调用 SealAsync。伪造终止版本、CancelPending、未封口、未闭合尝试、未核清外部工作分别阻止 stopped。有效终止且清空指针后，断在 open 封口、stop 和 Outbox 同提交前后，重开最终只产生一份停机证明，零成功报告、零父位、一次释放。替换原报告中的一字节、送错停机 AttemptId、错来源或把 Cancelled 换 Completed 必须拒绝。先有 done 后失租则恢复原完整报告，原号原字节重放不占新位。
- PL12 `WindowAndPolicyTests.cs`。策略确认归还先于报告到达时必须拒收并重送，报告先到也须等待归还。两槽满时重复发送唤醒，Ready 计数可增长但未核清工作始终占槽。逐页保留各路偏移和输出引用，写页后丢检查点、归并中途取消、慢读者暂停及读取权限撤回均无失控预取。对每个尝试注入 Reserve 未发、Waiting、Granted 后撤销、Start 丢回复、Running 失联、Record 已提交丢回复、失租后补停止证明。按原号核对，只有单次 Started 能开工，Unknown 不归还，记录重放不增加物理条目。移除策略后无治理、用量和扣款依赖。
  - 保存 JobId、胜出 AttemptId、动作 1 原字节与核销位。先送上次抢占号的动作 2，应答拒绝且槽仍占用；正确号确认一次后重送，不清已改属他人的槽。动作 3 不可替代已登记报告。无策略同样验 H("attempt",OperationId,JobId,Fence)，同一抢占重放不变，新 Fence 必变。批次独立记号、关联两项，分片不成为上游批次之父，只有自己发起的子读写可用该父号。
  - 用原池一条记录装满和独立队列满各试一次。首次 Denied 确认无在途申请，重开只恢复本地 Aborted，Cancel 和二次 Request 计数均为零。另让同号申请回执不明，Cancel 满表 Denied、截止前 Check 为 missing、截止后 Cancel 为 expired，三项均不能释放。封闭本号启动和目标接收后，只有原池 Check 已确认持久截止下界并返回 absent 才关闭。使迟到申请在截止前被接收，改验 Waiting 或 Granted 走原 Demand 撤排。重启漏记原截止和重复申请均为硬失败。
  - 模拟 Finish 已提交后丢回复、未提交后跨截止与原池不可读。强查分别得到 Retired、原票 Blocked、无法核对。第一种在原授权、原票、封口和停止证据齐全时关闭；第二种用同票同压力 Finish 一次；第三种保持待核。清理后只见 stale 不关闭，再核对跨截止 absent。分别删去原票、封口、停机证明和更换池代，均无法销号。逐项确认未重复减槽、未补压力样本。
- PL13 `CloudflareTests.cs`。用序列端口核对 ObjectLink 在已绑定对象名上转发精确字节，越界、未知动作、错来源和错租户均零业务派发。队列经 JobRequestCodec 只编码一次。MSG21 仅取原帧重投、隔离补投及独立业务确认断言，execution.start 不再套 SequencedBody。R2Blocks 要求只创建、提交前中止、强读和条件读，逐个移除能力均拒绝。并发同块创建核对胜出字节，模拟条件冲突、错误标签、短读、尾字节、主体释放失败和回执丢失。禁用 R2 路径时独立用 AtomicBlocks 复测。错分区、未知目标和区域提示不可用时不能自动跳到未授权区域。
  - ObjectLink 构造时绑定部署登记的对象名、routeId 和时钟。取线路 `crm.work`（8 字节），生成有效内层 L 字节，完整命令 L+27，裁决回执 9 字节。测试宿主限额恰为 L+27、少一、仅能容纳内层三种，后两者零次路由。测试 64 字节线路和 16384 字节内层的外层边界 16467，内层还须独立验格式。伪造目标、分区代际、来源、超长、尾字节、无界截止和目标收到时已到 deadline 均零业务。提交后断线先核对，允许重送时只更新外层期限，旧内层及操作号逐字节一致。错版本、截短、错误裁决或输出门未过均不能确认。

### 可重复的独立实验

2026-12-24 在 macOS arm64，cargo、rustc 1.100.0，libprotoc 36.2。按下表各仓固定 SHA 取干净源码，分别以仓库短名为目录。ballista 目录名为 datafusion-ballista。PROTOC 指向上述编译器，临时目录、包缓存和构建输出均在独立研究区。以下为实际过滤器，五个项目均取上游原测试，不能以零条匹配为通过。

```sh
export CARGO_PROFILE_TEST_DEBUG=0 CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=5
cargo test --locked --manifest-path datafusion-ballista/Cargo.toml -p ballista-scheduler --lib planner::
cargo test --locked --manifest-path datafusion-ballista/Cargo.toml -p ballista-scheduler --lib state::execution_graph::
cargo test --locked --manifest-path datafusion-ballista/Cargo.toml -p ballista-scheduler --lib lost_executor
cargo test --locked --manifest-path datafusion/Cargo.toml -p datafusion-physical-plan --lib repartition::tests::
cargo test --manifest-path timely-dataflow/Cargo.toml -p timely --lib progress::frontier
cargo test --manifest-path differential-dataflow/Cargo.toml -p differential-dataflow --lib consolidation::
cargo test --manifest-path rayon/Cargo.toml -p rayon --lib fold_chunks::
```

依次通过 46、31、3、51、3、6、6 项，共 146 项。Ballista 56 的依赖是其锁定的 DataFusion 56，独立 DataFusion 工作树为 57.0.0-dev。Timely、Differential 与 Rayon 由 Cargo 在各自工作区解析依赖。Ballista 测试链接时 ld 提示 unwind 表偏大，未作性能基准。Ballista、DataFusion 为 Apache-2.0，各有 NOTICE；Timely 与 Differential 主 crate 为 MIT；Rayon 为 MIT OR Apache-2.0。只参考行为，不复制实现、测试、商标或引入运行时依赖。若以后分发上游内容，先复核各文件、生成物及传递依赖权利，按所选许可保留授权、版权、改动说明与适用 NOTICE。缺少权利证据时撤下相关资产，以自写向量独立验收。

本地研究目录 `.kx-research/cf-native/parallel/` 下执行 `python3 proof.py`，用 SQLite 3.55.0 的文件库重开核对。PL01 的六种排列最终字节一致，PL07 两档每层仅一个差异；缺片发布被阻止，拆分后旧提交影响零行，结果重复写零行，待送记录重开仍一条，发布一次，重复零次。三个错误对照为 8926、1376、5212。独立复做时按 PL01 表逐叶求两组和，每层取连续扇入，更新后逐槽比较。另建主键为叶号的修订表和独立结果、待送表，先封 0、2，对 1 按旧修订 1 改 2，旧修订写零行，新修订提交与待送同事务。重开只在 0..2 三键齐全时按唯一运行键插入聚合行，再次插入不得成功。此实验仅验证单库 CAS 和数值预期。

同一研究区初版 `python3 check.py` 直接抽取 Design 三组声明和两段示例，以外域最小声明补齐。`dotnet build contract/check.csproj -t:Rebuild -p:LangVersion=14` 和 15 均在 SDK 11.0.101、net11.0 零警告零错误。运行 `dotnet contract/bin/Debug/net11.0/check.dll` 两次算出 2601+2550=5151、2611+2550=5161。修订后复验须在该夹具的 Kx.Execution 命名空间补充 JobRequest 和 IJobStore 两项声明。用 SDK 内置 Roslyn 的 CSharpCompilation.Emit 对更新的签名与示例分别按 C# 14、15 在内存编译，两次均成功。另用 SQLite 3.55.0 内存表验证旧号、正确号、重复归还分别影响 0、1、0 行，槽改属后相同 stopped 影响 0 行。动作 2 内层 142 字节和八字节线路构成 169 字节命令，换新截止后内层逐字节相同。仅真实执行示例规则，控制类是声明桩。研究目录不随两仓发布。以上结果不代替 Kx 实包、生成器、Worker 或真实资源验收。

## M4 独立交付、F40 和跨域恢复

PL14 `PackageTests.cs`。三个消费者各自从净空项目只安装本项目及其直接用到的包，禁传递编译引用。分别检查 nupkg、资产、程序集依赖和发布目录。主包只有 Core；执行桥无云 SDK；云桥无 SharpFlare 直接绑定、管理令牌或商业包。M、A、N 跑相同 PL01 字节。移去 Execution 后 IJobStep 消费者应编译失败，移去云桥只影响 ObjectLink、R2Blocks。jobs 模板开关前后对照生成的单份 JobTable、MessageDispatch、队列和事件入口，已有手写转发时拒绝重复。逐项目完成签名、包图、首次运行和重复投递的证据，不等其他可选叶包。

PL15 `tests/framework/F40/ParallelRecoveryTests.cs`。F40 只收 PL01–PL15，PL16 是通过 F40 后 E23 的独立组合。联合 EX32、REL24、MSG21、CF18、CF19、CF20、P9、P10、C02。用真实组件接入两个工作分区、独立控制分区和共享块服务，保留强读取证。执行 PL08–PL13 全链，记录按 JobId、AttemptId、原帧、控制版本和块引用关联的轨迹。先登记再发布，每个分区各取原操作与状态，倒序和重投不得产生第二个父位。移除分片版本守卫以及先发布后登记两种变异都必须使测试失败。M、A、N 验证可运行的真实切片，禁用不具备的平台部分分别留证。C 必须用实际入口、独立租户、两个消费者、DO、Queues、R2 和已核验的身份授权、透明绑定、存储事务及逐条回执。NetWasm 0.17.1、SharpFlare.Sdk 0.2.1 只引用合格端口，缺 R2 只创建或对象路由等资格时相应云门 blocked，不可用无条件写或本地结果补绿。

PL16 `tests/framework/E23/CrmRecovery.cs`。按 flows.tsv 串接定时和人工启动，二者冻结同一请求，两槽上限。让第二片确认前断开、倒序重投、失租、归并前停机，重开只读胜出凭证。确认 Published 前零可见，之后按 PL01 核对两版，独立取消运行跨重启不再派发。另跑 PL07 百万档，记录各层任务、重用、队列往返、强读、写放大、冷启动和峰值内存，区分失败尝试和成功履约。E24–E26 再由应用显式装配治理、物理计量与商业账本。正额报价只在整场入口确认一次 StartCredit 并排他登记，控制票核销后才放行分片。重试与重规划零次新增商业启动。首次报价已知 Free 时零账本调用，全复用或空快照只取控制票。正额启动后才知全命中时核对一次 `new SettleCredit(operation, 0, proof)`。发布前做双读切换与回退，未决尝试、回调、资格或旧版读者尚未核清则保留旧处理器并关闭新单，禁止删除去重与结算证据。

## 上游行为与实施映射

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
|---|---|---|---|---|
| 1 | [FoldChunks::len](https://github.com/rayon-rs/rayon/blob/599425d4a4c64714632817f48496dbc53f656a90/src/iter/fold_chunks.rs#L70-L72) | [check_fold_chunks_len](https://github.com/rayon-rs/rayon/blob/599425d4a4c64714632817f48496dbc53f656a90/src/iter/fold_chunks.rs#L187-L194) | 有限块数取上整，Kx 直接定位逻辑区间，不以本机线程切片。 | PL03 空源及余数边界。 |
| 2 | [fold_iter](https://github.com/rayon-rs/rayon/blob/599425d4a4c64714632817f48496dbc53f656a90/src/iter/fold_chunks.rs#L110-L118) | [check_fold_chunks](https://github.com/rayon-rs/rayon/blob/599425d4a4c64714632817f48496dbc53f656a90/src/iter/fold_chunks.rs#L129-L142) | 块内按序折叠，Kx 以有版本的状态跨事件组合。 | PL04 尾片长度一仍参与归并。 |
| 3 | [push_partition_indices](https://github.com/apache/datafusion/blob/536bc4a6dec9901b005e36e42dde4014a57d52f2/datafusion/physical-plan/src/repartition/mod.rs#L959-L976) | [hash_partitioner_sends_row_to_hash_modulo_partitions](https://github.com/apache/datafusion/blob/536bc4a6dec9901b005e36e42dde4014a57d52f2/datafusion/physical-plan/src/repartition/mod.rs#L2920-L2955) | 以确定的桶号重分区，Kx 桶数来自布局，哈希固定。 | PL03 迁移工作进程不改桶。 |
| 4 | [try_grow](https://github.com/apache/datafusion/blob/536bc4a6dec9901b005e36e42dde4014a57d52f2/datafusion/physical-plan/src/repartition/mod.rs#L225-L241) | [repartition_with_spilling](https://github.com/apache/datafusion/blob/536bc4a6dec9901b005e36e42dde4014a57d52f2/datafusion/physical-plan/src/repartition/mod.rs#L4782-L4828) | 先申请内存并处理消费者退出。Kx 用不可变页和持久游标，禁依赖本地临时盘。 | PL06 读写背压和上界。 |
| 5 | [MutableAntichain::update_iter](https://github.com/TimelyDataflow/timely-dataflow/blob/7e81cdeeb1588f15707e9b210b3c32c4c4fabcc1/timely/src/progress/frontier.rs#L533-L554) | [mutable_matches_counted_set](https://github.com/TimelyDataflow/timely-dataflow/blob/7e81cdeeb1588f15707e9b210b3c32c4c4fabcc1/timely/src/progress/frontier.rs#L862-L891) | 从未结工作推导完成边界。Kx 只用有限树、连续区间和正向版本证据。 | PL08 到达乱序时水位不能跳洞。 |
| 6 | [consolidate_updates_slice_slow](https://github.com/TimelyDataflow/differential-dataflow/blob/f9ccd506f45f0802bebee17c806bcbba19c221d5/differential-dataflow/src/consolidation.rs#L116-L136) | [test_consolidate_updates](https://github.com/TimelyDataflow/differential-dataflow/blob/f9ccd506f45f0802bebee17c806bcbba19c221d5/differential-dataflow/src/consolidation.rs#L298-L327) | 同键同时间聚合并去掉抵消量。Kx 用整片替换表达撤回，无逆元也能重算。 | PL09 更正、删除和重放。 |
| 7 | [rollback_resolved_shuffles](https://github.com/apache/datafusion-ballista/blob/617a67c88a86c158f509efdfd7699934101a5c4a/ballista/scheduler/src/planner.rs#L875-L896) | [rollback_resolved_shuffles_preserves_broadcast](https://github.com/apache/datafusion-ballista/blob/617a67c88a86c158f509efdfd7699934101a5c4a/ballista/scheduler/src/planner.rs#L2087-L2112) | 上游撤回读者后保留分区信息。Kx 固定输入根与布局，不开放无界广播。 | PL10 旧代证据不能填新目录。 |
| 8 | [reset_stages_on_lost_executor](https://github.com/apache/datafusion-ballista/blob/617a67c88a86c158f509efdfd7699934101a5c4a/ballista/scheduler/src/state/execution_graph.rs#L1552-L1567) | [test_reset_completed_stage_executor_lost](https://github.com/apache/datafusion-ballista/blob/617a67c88a86c158f509efdfd7699934101a5c4a/ballista/scheduler/src/state/execution_graph.rs#L2519-L2563) | 依赖失效可向下游传播。Kx 逐块验明存活性，只有未发布部分可重建。 | PL11 失联与迟到报告不能重复生效。 |
