# Migrations · 在应用外部署经审核的数据库版本

PRD35 / F35 / E22 的主路径为 MG01。发布工程师单装 `Kx.Data.Migrations`，用两份迁移先读历史、审计划，再升级并核对。旧脚本哪怕只改一个注释，也不得派发下一条语句。进程重启后原计划能解释每个已完成步骤和每个未决步骤。工具在桌面或部署作业运行，不进入 Worker。应用只看已批准的版本和准入状态。

## M1 冻结文件、操作和失败样本

独占 `src/Kx.Data.Migrations/`、`tests/Kx.Data.Migrations.Tests/` 与 `tests/consumers/Migrations/`。工具项目设 `net11.0`、`OutputType=Exe`、`PackAsTool=true`、`ToolCommandName=kx-db`，不引用其他 Kx 项目或应用程序集。Local 与 SQ-BUILD 同锁 Microsoft.Data.Sqlite 11.0.1、SQLitePCLRaw 3.0.5、SQLite 3.53.4，逐 RID 验证 native 文件和实际 version。所有 JSON 使用显式 JsonSerializerContext。由 Design 同名页固定 CLI、JSONL、目录、历史与恢复清单。用例和期望均手写，独立算摘要，禁止用待测工具录制期望。

1. **MG01 / ContractTests.cs。** 在 `Fixtures/orders/` 固定逻辑库 orders、驱动 local、代际 7、绑定版本 3、槽 orders_a、orders_b（下文 A/B 为展示名，C 同理为 orders_c，九槽用 orders_01 至 orders_09）。另给非法 Orders_A，plan 退出 2，定位 resources[0].resource，驱动零调用。`migrations/001.sql` 为 `CREATE TABLE item(id INTEGER PRIMARY KEY,v INTEGER NOT NULL);`，`002.sql` 为 `ALTER TABLE item ADD COLUMN rev INTEGER NOT NULL DEFAULT 1;`，各一行带 LF。两个前缀按同一离线 Tool 锁产生，复制 `schema/prefix/2/orders.kxsqlite.json` 为 `schema/orders.kxsqlite.json`。M1 用手写等价文件，M4 用已安装的真实 Tool 重验。检查清单按 0、1、2 分别设空列表、`SELECT count(*)=0 FROM item WHERE v IS NULL`、`SELECT count(*)=0 FROM item WHERE v IS NULL OR rev<1`。目录与证据在目标库外。先用 target=1 的独立工件建空历史再应用 001，各写入 (1,7)，冻结完整副本。主例用 current=1、target=2 的新清单。以独立 SQLite 新连接核对结果。
2. **黄金文件。** 保存空库 head=−1、空历史 0、前缀 1、完整 2 的 inspect 行与 plan 文件。前两者均用 Design 的零字节摘要且 head 不同，对应步骤分别为 0/1/2、1/2、2、空。改 head=−1 的 fingerprint 为 null 或缺空库证明均不得生成 plan。连续两次 plan 原字节相同，与工作区语言、时钟、进程调度无关。各步骤逐项对照文件摘要和前缀摘要。拒绝缺文件、替换原始 LF、漏首行、改编号、同序异文、含数据但无历史、重复 JSON 键、未知版本与字段、摘要大写、降级、路径越界、驱动替换、物理别名、目录换代及空 sources。前缀或清单变化即使只在末资源发现也必须让首资源零派发。
3. **MG04 / ToolContractTests.cs。** 清单只有本工具，逐条执行 Design 五个命令，记录 stdout、stderr、退出码与驱动调用。未知动作、缺参、重复参数、未登记资源、`apply` 无原摘要、`restore-plan` 缺 UTC 时间均退出 2。改 plan 一字节仍传审核摘要、替换目录只改 checks、伪造同名 driver 三例 execute 均为 0。inspect、plan、verify、restore-plan 的 DDL 和日志变更次数均为 0。对外输出只许白名单字段。单行超限、额外一行、截断和 30 秒超时分别在写前和发送后测试。

## M2 并行实现工具与受信驱动

M1 冻结即可并行。仅按文件和驱动协议联调，不等待 Boot、Data、Repositories 或 Worker 完成。

| 归属 | 实施步骤 | 独立负控 |
| --- | --- | --- |
| `Cli/Arguments.cs`、`Artifacts/Plan.cs` | 严格解析，独立校验清单、快照和受信目录。对有序资源做全量只读预检，再生成紧凑 JSON 与摘要。外部驱动启动用 ProcessStartInfo.ArgumentList，直接绑定标准流，禁止 shell。 | 计划加一空格、替换已审程序、写到已有异文文件，均不得执行或覆盖。 |
| `Driver/Protocol.cs`、`Ledger/Attempts.cs` | 先实现 inspect 与 verify，再实现 reserve、execute、reconcile 和只读 check-candidate。Local 使用部署侧专用的 control.sqlite，设置 synchronous=FULL，通过 BEGIN IMMEDIATE 和部分唯一索引按稳定物理身份约束活动尝试，代际和绑定只作为校验字段。所有权用事务内条件更新并检查影响恰为一行，提交持久确认才可继续。 | 两个进程同时 reserve 只能一个成功。直接改 ownerEpoch、重复 execute、旧进程补记结果均拒绝。 |
| `Driver/Local.cs`、`Driver/Process.cs` | Local 历史与文件操作共用连接和事务，日志用独立文件，登记驱动以同一协议处理部署端资源。重读审核工件，按 SQLite 语句边界枚举，核对数量和宿主限制，先保存可恢复副本。 | DDL 后历史插入冲突必须整笔回滚。单独提交 DDL 的负控会残留 rev。 |
| `Fleet/Coordinator.cs`、`Recovery/Planner.cs` | 固定资源顺序分批，进度和故障分别登记。恢复规划只消费独立证明，逐项比较身份、代际、保留窗口、回执与授权，输出有序清单。 | 只比较最新版本、只看目标库中的去重表或对未知结果补发均应失败。 |

**驱动交付。** 在 `tests/consumers/Migrations/Drivers/` 交付可复用的部署进程示例和安装说明，固定一个 Local 子进程与 D1、DO 两个登记 profile。已审核操作从只读部署目录按摘要取原件。进程接收清单中的槽名，按受信登记选择对应资源，通过独立的受权部署入口执行预置步骤。该入口与业务入口分离，禁止从业务请求接收 SQL 或取得部署凭证。执行前检查仍有唯一发送权，提交后新会话强读。缺少外部日志、存档或独占保证的驱动一律不能 apply。契约桩、实装工具与真实平台资格分列。未登记实际云端时不得以桩通过云端列。

## M3 重启、分批与还原

**MG02 / TakeoverTests.cs。** 先用含步骤 1、2 的同一原计划跑两次独立断电。一次 1 提交未记账，另一次 1 已记账、2 已发未提交。重启两者均 head=1、Pending、Unknown，inspect 必须分别返回 pendingN=1、2。取原计划对应两摘要核对，前者 Applied，后者无回滚证据保持 Pending，本轮新增 execute 均为 0。漏号或把两次号对调都不得接管。另以 A、B、C 同批从 1 升 2，两个并发槽。B 占权并已发，阻塞回复，A/C 各自通过 verify。B 两次核对分别读旧前缀、读失败，原尝试累计一次发送，未决退出 3，A/C 不重跑。放行原提交后，独立读出 [1,2] 和 (1,7,1)，原尝试 Applied、首次观察 Unknown，新增发送 0。立即以旧进程回写、用其他绑定接管及企图修改原计划均拒绝。另在 n=0、reserve 回复丢失、reserve 成功但尚未占权、占权后首次发送前和提交后应答前逐个中断。不能证明同次回滚或新状态时继续 Pending。取得明确回滚证明且原结构完整，当前调用退出 4，下一次显式 apply 使用全新 attemptId。不同资源同时 Pending 和失败时退出 3。

**MG05 / AtomicityTests.cs。** Local 用实际文件，D1 只用单资源单个原子 batch，DO 用同对象同步事务。各在第二步历史写前注入主键冲突和外键错误，强读前缀仍为 1、没有 rev。恢复正常后历史与 rev 一起出现。在独立升级副本运行旧二列映射。显式 id、v 得 (1,7)，SELECT * 实得三列必须记录 passed=false。固定目标与 checks，替换应用摘要后重出 compatibility.json，catalogHash 必变，失败、错应用、删一证明或换目标摘要均须预检拦截，reserve=0。再验带引号分号和触发器体的语句边界，显式 BEGIN、跨库、修改历史表、超出批次上限和依赖中间读回决策均在派发前拒绝。对账须能发现手改约束、缺唯一索引、错误默认值和数据断言为假。不得用历史行伪装结构一致。

**MG06 / FleetTests.cs。** 用 9 个资源记录每次开始、完成、当前并发、批号和外部目录检查点。先完成 8 个，在接纳第 9 个前终止进程。重开只对最后一个发送。并发峰值 ≤2，单资源峰值 1。记录 `(generation,resource)` 最后已登记位置和待核表，恢复时从权威完整目录重新对照已处理前缀，不跨过故障槽。不完整目录不能宣布整批完成。新 DO 独立按目标版本供应，休眠旧 DO 唤醒先验准入，落后资源由单独授权作业处理，普通请求的 DDL 次数始终为 0。

**MG03 / RestoreTests.cs。** 以代际 7、前缀 1、业务键 k 已提交为恢复点。版本 2 已提交，外部已确认事件 e 但本地尚未标记，另有已发未知 q 和入站已确认而恢复点缺失的订单 r。隔离所有写者与 Relay，封存原始操作摘要和独立证据，按 Design 运行 restore-plan。将 B 有效候选填入 A、保留 JSON 但删归档、归档到期同毫秒、只读驱动超时、缺快照、时间越界、缺停写证明、未决列表不空分别输出 Blocked、退出 4。证明齐全则清单 Ready，所有路径目标写入、控制日志变更及真实回档调用均为 0。

1. 另行授权后在隔离副本演练恢复，代际升为 8，前缀回到 1。原部署成功历史在外部仍为 Applied。禁止自动补跑 2，按新代重新审核。两次重开都拒绝旧租约、书签、缓存和旧游标。
2. k 不再次提交。e 有独立终局后只修复去重，新增投递 0。q 没有终局、r 缺业务结果时继续隔离。删除外部索引、修改请求摘要、撤销授权，逐一断言无法放行。补全独立终局、业务水位和授权证明，核对控制面、双读兼容、索引与去重，逐次开放读、写、Relay，提前一步必须拒绝。平台时间点恢复只能由另列的实际平台证明签收。

### 本地研究记录

2026-12-24 在项目内以独立样本验证。SDK 11.0.101 将仅回显参数的临时工具打成 nupkg，从本地源安装命令 kx-db。`dotnet tool run kx-db --` 后跟含空格的中文路径、字面量美元符号与双横线，子进程逐项收到原值，四次返回 0、2、3、4 均由父进程原样返回。实际工具仍需验证协议、审计与超时。

Python sqlite3 的 SQLite 3.55.0 用独立控制库和目标文件，在父进程持久登记 Pending。发送前停下、子进程 ALTER 后以 81 退出、提交后以 82 退出，父进程分别接管两次，旧代条件更新均为零。前两组为 (1,7)、前缀 1、Pending，发送数 0 与 1。末组为 (1,7,1)、前缀 2、Applied，发送数 1。用旧副本替换目标文件后外部 Applied 与 e 均保留。另以重复主键使历史插入失败，分开提交留下 rev，同事务则无 rev。该实验只证明本地原语，未覆盖锁定驱动、远端副本与平台恢复。

**D1 和 DO 本地复验。** 同日用 Node 24.23.0、Wrangler 4.176.0、Miniflare 5.20261216.0、workerd 1.20261216.1、compatibility_date 2026-12-01 在空目录离线运行，未使用远端绑定。D1 每次请求新建 first-primary session，DO 每次经同对象的独立事件调用 transactionSync。依次建历史表、建 item 并写历史 1、插入 (1,7)。第 4 次请求同批执行 002 和重复历史 1，两端均报主键约束失败。第 5 次读回 (1,7)、历史 [1]，均无 rev。第 6 次用正确编号 2 提交，第 7 次两端读得 (1,7,1)、历史 [1,2]。两次 PRAGMA foreign_key_check 均无行。摘要位置用定长占位值，未跑产品解析器、驱动日志、平台时间点恢复或跨区副本。

同日 SQLite 3.55.0 另建两个未决记录，两者 head=1，原步骤分别为 1、2，读取 pendingN 可区分。001→002 之后显式投影列宽 2，星号列宽 3，旧两列映射不再成立。空字节摘要独立复算一致。未运行产品驱动与受信发布作业。

## M4 独立安装、换版与旧验收交接

* **独立安装。** 在无应用、无 Boot、无 Data 的空目录仅装候选 nupkg，先用固定工件跑 MG01–MG06。以独立进程的 net10.0、net11.0 消费者及 linux-x64 NativeAOT 发布后的消费者调用同一 net11.0 工具，逐项比较原字节、退出码、强读与日志。A 列验证发布后的调用方。
* **F35 / E22。** `tests/framework/F35/MigrationLedgerTests.cs` 调用上述消费者，在另一个工作区只安装 `Kx.Sqlite.Tool` 产生同名输入，将文件带回原工作区重验，联合 [S8](sqlite.md) 的隔离副本。无工具引用的主包和生成器都要单独恢复、构建和运行。删除任一工具后，另一个工具用已有输入仍能独立工作。
* **换版拒绝。** 原计划配新工具，协议、快照格式或登记摘要有变立即拒绝执行。不能读旧日志时冻结资源，用原已通过版本结算所有未决，再审核新版本，禁止丢日志、改原摘要或自动降级数据库。移除摘要判断的负控必须被篡改用例检出。
* **组合入口。** [Boot BT12](boot.md) 另测已安装时 argv、标准流和退出码原样转发，未安装不下载、退出 2。SDK 会吞掉的 `--allow-roll-forward` 由转发层按完整参数拒绝。原 [Data DA10–DA12](data.md) 分别接收 MG01 的版本许可、MG02 的隔离与 MG03 的恢复证明。MG06 补 DO 供应目录。交换记录按 (database,resource,engine,generation,bindingVersion) 与受信发布清单逐项核对。把 action 换成 inspect、head 降一级、刚好使代际落后一次、把 Ready 改为 Pending 均须在首次连接前拒绝。原 S5/S6 对应 MG05 原子性，S8 对应 MG01–03 的命令、核对与恢复。E12 将同一失败夹具交给数据库应用、投递及宿主重放，不给任何运行包增加工具依赖。
* 候选证据按 `artifacts/framework/<sha>/migrations/M4/` 保存包与锁摘要、安装路径、宿主版本、清单和计划摘要、各步骤脱敏观察、原始测试及峰值并发。凭证、数据库原件、恢复标识和原始回执只留在隔离部署环境。在 Plan 根执行 `python3 eng/ci/schedule.py --module migrations` 仅验证调度。

## 上游行为与实施映射

主参照为 Flyway 的版本验证与执行次序。所选 Flyway 提交的公开源码树没有对应 Java 测试，使用 Liquibase 的可定位测试与 workerd 的事务测试对照实际断言。上游不覆盖 Kx 的旧代失联和外部回执，必须另跑 MG02 和 MG03。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [Flyway 检查类型与摘要](https://github.com/flyway/flyway/blob/97a7cee037a4ad1a2a5579bbf53ad091f408b242/flyway-core/src/main/java/org/flywaydb/core/internal/info/MigrationInfoImpl.java#L301-L332) | [Liquibase 按原版本校验](https://github.com/liquibase/liquibase/blob/977f2075679bbf9b89dc07f309a067f504118fd6/liquibase-standard/src/test/groovy/liquibase/changelog/ChangeSetTest.groovy#L127-L143) | Plan 固定每份原件和快照摘要，不接受忽略校验或自动修补。 | MG01 注释变动拒绝，旧协议不能自动升级。 |
| 2 | [Liquibase 获取变更锁](https://github.com/liquibase/liquibase/blob/977f2075679bbf9b89dc07f309a067f504118fd6/liquibase-standard/src/main/java/liquibase/lockservice/StandardLockService.java#L302-L352) | [锁定者和时间的读取](https://github.com/liquibase/liquibase/blob/977f2075679bbf9b89dc07f309a067f504118fd6/liquibase-standard/src/test/java/liquibase/lockservice/StandardLockServiceTest.java#L55-L76) | 外部登记按稳定物理身份排他，锁时间不作为重新发送依据。 | MG02 旧 ownerEpoch 无法发送和回写。 |
| 3 | [Flyway 事务与不确定回滚](https://github.com/flyway/flyway/blob/97a7cee037a4ad1a2a5579bbf53ad091f408b242/flyway-core/src/main/java/org/flywaydb/core/internal/command/DbMigrate.java#L319-L351) | [workerd 同步事务建表失败](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/tests/sql-test.js#L792-L829) | 驱动仅在同一次回滚得到证明后允许新申请。 | MG05 新事件强读无残留。 |
| 4 | [Liquibase 标记失败时回滚](https://github.com/liquibase/liquibase/blob/977f2075679bbf9b89dc07f309a067f504118fd6/liquibase-standard/src/main/java/liquibase/changelog/visitor/UpdateVisitor.java#L141-L155) | [历史与 DDL 同事务及拆分对照](https://github.com/liquibase/liquibase/blob/977f2075679bbf9b89dc07f309a067f504118fd6/liquibase-integration-tests/src/test/groovy/liquibase/command/update/AtomicHistoryUpdatesPostgresIntegrationTest.groovy#L43-L109) | 历史写入不可独立提交，实际 SQLite、DO、D1 逐端重验。 | MG05 分开提交的反例应留下孤立列并被拦截。 |
| 5 | [Liquibase 存放成功历史](https://github.com/liquibase/liquibase/blob/977f2075679bbf9b89dc07f309a067f504118fd6/liquibase-standard/src/main/java/liquibase/changelog/StandardChangeLogHistoryService.java#L399-L423) | [持久行与缓存内容](https://github.com/liquibase/liquibase/blob/977f2075679bbf9b89dc07f309a067f504118fd6/liquibase-standard/src/test/java/liquibase/changelog/StandardChangeLogHistoryServiceTest.java#L50-L83) | 单独检验成功历史和外部尝试，两边的代际不能互相替代。 | MG03 恢复后旧终局不触发外部重放。 |
| 6 | [Spring Boot 选择迁移策略](https://github.com/spring-projects/spring-boot/blob/4f153f065644f55e201867b43911c63b482cc8ea/module/spring-boot-flyway/src/main/java/org/springframework/boot/flyway/autoconfigure/FlywayMigrationInitializer.java#L50-L57) | [显式策略](https://github.com/spring-projects/spring-boot/blob/4f153f065644f55e201867b43911c63b482cc8ea/module/spring-boot-flyway/src/test/java/org/springframework/boot/flyway/autoconfigure/FlywayAutoConfigurationTests.java#L441-L449) | 策略从受信目录显式选择，部署工具独立启动。 | MG04 没有 Boot 也可操作，应用启动零 DDL。 |
