# Repositories · 用订单接口交付可验证的数据访问

按 Design 同名页实施。独占 `src/Kx.Repositories/`、`src/Kx.Generators/Features/Repositories/`、`tests/Kx.Repositories.Tests/`、`tests/Kx.Generators.Tests/Features/Repositories/`、`tests/consumers/Kx.Repositories.cs` 和可选 `tests/consumers/RepositoryProjection/`。驱动登记及诊断清单由 [Generators](generators.md) 汇合。保留 [Sqlite](sqlite.md) 全部 27 个节点与唯一的 schema 生成器。数据会话及写集由 Kx.Data 提供，见同目录 `data.md`。以下文件名相对各自测试目录。各分支按具名测试独立发现，固定原始输入及手写期望，禁止生成器产物反填基准。

## M1 冻结接口、迁移与反例

1. `Contracts.cs`、`Requests.cs`、`RepositoryCursor.cs` 与 `ContractTests.cs` 先锁公开签名、可空、默认值、同步和 Stage 重载、两个特性、Kx.Generation=1。RP01 取 SQLite S7 四份原件核对摘要，M1 只用预编译 Schema 签名与手写消费者冻结预期。M2 再以共享驱动编译带生成器的 Shop 与手写对照。SQL 的 (DTO,DAO) 分别取 (关,关)、(开,关)、(开,开)。先用同签名已编译夹具锁负例，M3 换真实包。断言仅一个 IOrderRepositoryImpl、零重复 Table/Record/Mapper，生成类不进入工厂签名。无标记、只用 DAO、同名假标记均零仓库输出。私有运行包版本 2 报 KXGEN001，单删 RequireSchema、RequireSession 或 Tables.Catalog 返回类型的 Fingerprint getter 分别在仓库标记报 KXGEN002 且撤销原输出，预占实现名报 KXGEN003。
2. RP02 `DiagnosticTests.cs` 将下列变异逐个应用，核对 Error、唯一主码和 Design 的标记位置。双基接口、换同轮才生成的表、Status 和 StatusIn 同时存在时 FindByStatusInAsync、Between 缺后界、OrderCard.Status 改 long、Scroll 按 Status 排序、显式谓词调用外部方法、Children 缺 ParentKey 依次为 KXREPOSITORIES001 至 008。涉及外部编译错误时分别收集 C# 原生诊断。StatusIn 歧义时显式 In 仍报 007，按 Design 的 names 只改 CLR 名和 DTO 后原集合方法通过，空集合零命中。失败根无文件，第二根正常。逐次恢复，结果与全新编译相同。
3. `Fixtures/Orders.sql` 取 Design 六列表。另建独立版本在建表时追加可空 deleted_ms INTEGER，索引换成 `(tenant_id,buyer_id,created_ms DESC,id ASC) WHERE deleted_ms IS NULL`。加 `lines(tenant_id TEXT NOT NULL,id TEXT NOT NULL,order_id TEXT NOT NULL,version INTEGER NOT NULL,PRIMARY KEY(tenant_id,id),FOREIGN KEY(tenant_id,order_id) REFERENCES orders(tenant_id,id)) STRICT`。开启 FK。软删版本给订单声明增加 DeletedAt="DeletedMs"，关系读指定 Children="Lines"、ParentKey="OrderId"、ChildType=typeof(Line)，子仓库声明 Parent="Orders"、ParentKey="OrderId"、ParentDeletedAt="DeletedMs"。固定每例重建，初始化如下，均为 u1、版本 1。

| 租户 | 订单 | 状态 | created_ms | deleted_ms | 明细 |
| --- | --- | --- | --- | --- | --- |
| A | o1 | paid | 30 | NULL | l1,l2,l3 |
| A | o2 | new | 30 | NULL | 无 |
| A | o3 | new | 20 | NULL | 无 |
| A | o4 | paid | 40 | 100 | 无 |
| B | o1 | new | 50 | NULL | l1 |

RP03 `SchemaTests.cs` 独立变换版本可空、同名列使用自定义命名、错误复合键次序、租户 NOCASE、全库唯一业务键、缺租户的外键、未知触发器和已过期快照。命名覆盖后按实际 CLR 字段可通过，旧字段拒绝。可证明的类型错误编译失败，仅目录可见的错误在首次绑定报 repositories.schema，过期未批准指纹报 data.schema，业务请求均零派发。另一个程序集仅声明 Line 只读仓库且省略 Parent，发布方按 roles.json 拒绝。补齐后删除 A/o1 不可见 A/l1，B/l1 仍见。手写绕过 EXISTS 必须被发布副本反例检出。迁移增加非必需列时，旧显式投影仅在部署批准兼容后继续工作。

## M2 生成、读写与本地差分

`Features/Repositories/Reader.cs` 把声明、引用及显式谓词检查结果压成值模型。`Grammar.cs`、`Binding.cs` 只消费不可变模型。`Emitter.cs` 对接 KxOutputs，输出对实际 SQL API 的直接调用。并行实现运行库 `DirectoryPolicy.cs`、`ReadBounds.cs`、`Changes.cs` 和游标。每例比较手写同一 DSL 与生成结果的投影、绑定顺序、返回值及派发次数，M2 先对可记录执行器再用显式安装 Sqlite.Local 与驱动的单测工程运行 RP04–10 真实文件库，M3 复测桥与故障。

| 编号与文件 | 刺激 | 必须观察到 |
| --- | --- | --- |
| RP04 IsolationTests.cs | 按 Design 的 Top3 方法传 paid,u1,20,50。另用相同谓词的 Count 与 Exists。负控仅去掉业务组外括号，在无限制计数夹具执行。按 A、B、A 换 scope，A 删除 o1 后重查。 | A 依次 o1,o2,o3，总数 3，存在。负控总数 5，额外 A/o4、B/o1。删除后 A 查 o1、明细 l1 均空，B 不变。缺主体、租户、错误逻辑库和已关 scope 零派发。 |
| RP05 GrammarTests.cs | 分别取 0、1、2 个匹配测试 Find、FindFirst，Exists、Count。扩展可空 Note 为 NULL、空串、a%_b、axyb，传 null、空集合、重复键和字面 %_。 | Find 为 null、对象、data.non_unique，上限 2。First 和 Exists 最多 1。Equals(null) 仅 NULL，Not(null) 三项，In([]) 0、NotIn([]) 全部。Containing("%_") 仅第三项。FindAllById([o3,o1,o1,x]) 一次读取，返回 o3,o1，空集合无读。补齐每个运算符边界和 Top 0/1/100/101。 |
| RP06 PageTests.cs | 过滤 BuyerId=u1，显式 CreatedMsDescIdAsc，Page 和 Slice 每页 2，页号 0、1、2，再换空租户数据。 | Page 总数 3，分别 o1,o2、o3、空。最后页物理返回一条 (3,NULL)，空数据为 (0,NULL)。每页一次读取。Slice 分别探测 3、1、0 条，HasNext 为真、假、假，无 COUNT。伪造重复总数不等或混合占位行时不交付部分结果。 |
| RP07 ScrollTests.cs | 同 RP06 混合顺序，Size 先 1 再 2。另测 Size 2、重建同身份会话、删除锚点、在锚点前插入。 | 首轮 o1 后为 o2,o3，Next=null。Size 2 用 o2 作锚，下一页 o3。锚点被删仍能继续。隐式 Id Desc 同分先 o2。换身份、条件、顺序、库、指纹，插入坏长度、尾字节、非法 UTF-8、嵌套集合均零派发。 |
| RP08 ProjectionTests.cs | InboxAsync(u1,new,new(0,1))，检查 OrderCard 和 SQL 列。另测单向 codec、NULL、零字节 BLOB、00ff、2^53+1、两个 Int64 端点和十进制文本。 | 返回 o2/new，HasNext=true，业务投影只有 Id、Status。显式谓词被统一作用域包围。转换器只按指定方向调用，文本整数逐位一致，失真数值 PrecisionLoss，未登记类型不能写。 |
| RP09 AggregateTests.cs | 按 RP06 顺序取两根及探测根，改变明细插入次序。负控将 LIMIT 2 移到连接后。再删去子租户条件、加第 33 个子项、伪造重复子键。 | 正例单查询，o1 有 l1,l2,l3，o2 为空，HasNext=true。负控只见 o1 的 l1,l2。漏租户的变异被隔离断言截获。超量或重复不交付整页。读取属性没有隐式 I/O。 |
| RP10 WriteTests.cs | 空库 u@100 插入 Version=0，带错误审计值。两个读者取得版本 1，v@110 更新，旧版本及未来版本各试一次更新与删除，再以 2 删除。 | 首次存 1、u、100，更新后为 2、创建值不变、修改为 v/110。失配均 data.optimistic_lock，版本 2 的软删写 3、DeletedMs=110。重删失配。硬删分支目标无子项且复读缺失。输入对象未被改变，long.MaxValue 更新零派发。在扩展夹具新增 created_by、updated_by 非空 TEXT 及 updated_ms 非空 INTEGER，映射审计属性，UpdatedAt 与 UpdatedBy 在插入时也为 100、u。 |

## M3 原子提交、宿主与故障恢复

* RP11 `IncrementalTests.cs` 用实际插件在同一 driver 改注释、移动诊断两行、改一个 DTO 字段类型、撤销一接口、换引用程序集顺序与路径、取消读取和发射。比对 Read/Bind/Emit、hint 与字节，无关实现不重发，位置随动，移除后旧 hint 消失。将显式谓词体改为非法调用，必须重新验证。恢复后的输出等于清洁构建。两插件次序互换不能消除同轮 schema 依赖错误。
* RP12 `AtomicTests.cs` 在 M1 软删库读 o1/l1。每轮以独立 DataOperation 和写集依次 StageUpdate 订单、StageUpdate 明细、Publish 一个唯一意图，预期版本分别 (1,2)、(1,1)、(1,1)，每轮独立操作键和意图键，新会话读回。第一轮第二项未命中，根、子、操作、意图和守卫计数为 (1,1,0,0,0)，前两项 1 表示版本。第二轮 (2,2,1,1,0)。第三轮首项未命中，维持第二轮。另以第二轮原键原请求重投，取得已存响应，版本与意图不变。换请求拒绝。故意只去掉失败项守卫，必须能观察到先前更新与孤儿意图。另在成功登记根更新后捕获外会话明细 Stage 异常并正常返回，仍须 data.foreign_session、一次查重零写，重开根版本不变。子改父、跨会话 Stage、交叠调用、17 项超限分别失败，不得有部分提交。区分查重读与写派发，重复提交 Stage 0 次，跨会话 Stage 与 17 项各一次查重、零写。另以新库先 StageUpdate 根再 StageInsert l4，确认子项 INSERT SELECT 只写明细、同库 EXISTS 只读父表。将父键换成不可见父键，直接计数为零的守卫撤销同组根更新与意图。B/o1 与 B/l1 始终版本 1。
* RP13 `OutcomeTests.cs` 在派发前取消、已发断线、确认提交后打乱计数别名、回调写完抛异常、父事务随后失败、DO 事件结束六处切断。按 Data 结果表分别核对零写、Unknown、Committed 且零计数交付、回滚、子成功仍回滚、旧租约零调用。保留首次观察，未知时只核对，自动重放数 0。Local 和 DO 以同步子会话读写，捕获父仓库时失败。D1 Transaction 体执行 0 次。禁止多个 D1 请求模拟一批。由 [Analyzers](analyzers.md) 的 N10 联合消费者重放仓库页的 CommitAsync 和 Transaction 原样同步 lambda，KXDATA001 均为 0 条。各自仅改成先存局部委托再传，均须在实参位置报一条 001。独立 RP13 不等待分析器。
* F31 `tests/framework/F31/OrderRepositoryTests.cs` 调用 DA08/09 的三端付款向量并用候选 Sqlite、Data、Generators 和 Repositories 实包及真实组合根跑 RP01、RP04、RP07、RP10、RP12、RP13、RP14、RP17。Local 用新连接，D1 用新 first-primary 会话，DO 用新事件。实际 Worker 记录每次派发、绑定资源和最终状态。受控故障端口只补无法直接切断的时序。单独用六列表核对 A 的 01、02、03 创建于 100，o1 创建于 99，B 的 04 创建于 101，均属 u1。按示例默认降序每页 2，依次 03、02 和 01、o1，B 看不见 A。隐藏主键排序项不可删除。

### RP14 · 独立消费和可选引用

把 RP01 的手写和生成模式各运行两次。隔离源移走 Projection、Routing、Sharding、Migrations、Boot 和 Cloudflare 包，只用 Core、Data、Sqlite、Repositories 及传递闭包，生成方式另加私有 Generators。编译映射为 OrderCard 的 RP08 和普通 CRUD，使用手写会话桩。核对 nupkg 依赖组、恢复图、元数据直接引用、公开签名、生成文件和发布目录，六类可选功能不得出现。再在同一项目只添加 Projection 引用，不登记任何角色，前后 SQL、生成字节、派发和表名完全相同，跨库类型不会自动生成。把 ProjectedRepository 移回主包或默认注册查询角色，两种改动都要让本例失败。

### RP17 · 付款回执、列表水位和只读投影

1. **M1 用手写期望约束查询。** 在独立 `tests/consumers/RepositoryProjection/` 工程增加软删 IOrderRepository、付款命令与仅读订单摘要的服务。命令只注入来源端仓库、IDataSession、来源 ProjectionStore。查询只注入 ProjectedRepository<OrderCard>，不得接触发布器、Queue、DO Stub 或数据库原始绑定。错把查询端导出为可写接口必须编译失败。用签名夹具复核命令在手写和生成仓库上都可编译。
2. **M2 独立实现。** 在组合工程 `Shop.ReadModels/ProjectedRepository.cs` 实现 Design 的查询包装、命中记录和分页记录，独立签名夹具使用与 `Kx.Data.Projection` 同形的公开契约，实际包仅装入 F31 组合。此处只使用公开签名，不封装底层实现。本节两个测试类均归组合工程，单包项目无投影测试依赖。对每个返回映射先完成数据和作用域检查，再按 PJ07 通过 canReadAll 批量授权，失败零解码、零交付、无新锚点。使用只读副本与传入顺序。列表上界 32+1，Item 2048 字节，取所有既有限额最小值。读取 pending、墓碑及无记录时解码次数为零。第 2 项映射失败则整页交付零项和零新游标。用 `ProjectionReadTests.cs` 对照直接调用 ProjectionStore 的派发次数、桥字节和物化行数。代码生成、普通仓库和直接使用 SQL 的基线不变。
3. **M3 共用订单样本。** `ProjectionCommandTests.cs` 从 A/o1、u1、created_ms=100、v1 new 开始。用 `c1.2.o1.01` 绑定订单 Id，把付款命令的主体分区、期望版本 1 和新状态 paid 冻结于操作请求。先查原键，再加载付款前行。用 StageUpdate 及同写集 Stage 提交。仅当结果确证时把原始响应的版本与代际交给查询方。手写期望为 `00000000000000070000000000000002`，两个大端 i64。另验递增时钟的新单，用 w.AuditUnixMs 同时写入订单 CreatedMs 与投影 Sort。预存 o2=100，新插 o1 的冻结值为 101，两端降序翻页均 o1、o2。改为投影预取 100 应产生 o2、o1。重复键无新增票。错误示范为在提交后另起一次发布，注入进程退出必须看到永久缺失事件。正例恢复后同一键行、操作、发布意图均只有一份。禁止回源后直接改写查询索引以绕开接收去重。
4. **F31 联合产品消费。** PK.Data.Projection 就绪后在独立组合工程替换签名夹具，E14 再接真实跨对象投递。 使用同一份 DAO 与仓库模型，对照 [DA14](data.md) 与 [PJ03–05](projection.md) 运行带水位与无水位两种读取。在目标空库时，允许最终一致的无水位查询拿不到结果。带水位详情仅一次目标读和一次权威回源即得 paid。带水位列表返回 Pending、空 Items、无 Next、零回源，付款调用不增加。投影满足后，详情仅一次点读。带水位列表两次目标读、无水位列表一次。再插 o2，两个创建时间均 100，按一项翻页先 o2 后 o1。将 A/o1 和 B/o1 同时写入后串换主体、tenant、组、代、锚点与水位，必须拒绝错误复用。对同键删除后再送旧事件，查询不复活，关闭租约后所有读零派发。另跑 32/33、2048/2049 的正负边界。

5. **RP16 联合升级。** 在上一通过组合的副本中用指向旧包装的编译夹具模拟旧提案。只替换主包，预检应在切流前发现缺失类型。按 Design 改应用命名空间、重编并跑第 4 项与原版本回执。选错代、未装 Projection、错误角色和重复读角色四次均不得打开数据库。移除整个组合工程后重跑 RP14，旧键及未确认记录均保留。

**2026-12-24 组合对照。** 另用下述同版环境编译并运行 RepositoryCompositionUnitTests，JUnit 8 个通过，零跳过。调换两个同签名片段顺序，上游分别返回 foo 和 bar。Kx 的付款与查询角色必须单独注册。加入同一角色的第二项时验证应用拒绝启动。

**拆分后独立签名实验。** 另取本轮的 Data 两段声明及 Generation、DataRoute，编译成独立签名程序集。只引用它和 net11.0 引用集，各自编译最小仓库签名与含 Stage、GetAsync、ListAsync、ApplyAsync、ConfirmAsync 的 Projection 签名。最后单独编译本页对应的 RP17 付款消费者。SDK 11.0.101、C# 14/15、可空和警告即错误，两组均通过。只从付款消费者移除投影引用，两组均按预期报 CS0234 和 CS0246，仓库声明仍独立通过。仅使用声明及空依赖桩，未执行产品方法。

**2026-12-24 对照。** 用 RP04 同一批 JAR 和工具链额外编译 Spring Data Commons 4.1.4 事件代理原测试及同包 DummyRepositoryInformation。JUnit 报告 23 个通过，无跳过和失败。特别核对 save、delete(entity)、deleteById、非写方法和重复事件。Kx 要求发布显式进入受控写集，不在方法名匹配后隐式触发。 同日从 Data 公开签名、ProjectionStore 的五个签名、RP17 付款调用和最小依赖桩构造独立可编译声明，补入正文单列的 DataRoute record。SDK 11.0.101、Roslyn 5.12、net11.0 引用，nullable 与警告即错误，C# 14、15 编译均通过。仅验证签名可用性，未运行产品生成器或数据桥。

2026-12-24 用 SDK 11.0.101、C# 14/15 分程序集编译 S7 目录及其消费者，读取 Tables.Catalog.Fingerprint 通过，仅删除该 getter 的消费者报 CS1061。KXGEN002 仍需产品驱动复测。SQLite 3.55.0 以 o1=101、o2=100 验双降序为 o1、o2，将投影时间预取成 100 即变为 o2、o1。此次只对照排序原语和公开签名。

### 已运行的参考实验

2026-12-23，macOS arm64，GraalVM JDK 25.0.5.1。以末节两个 4.1.4 提交的测试原文件和 Maven Central 的同版 commons、relational、jdbc JAR，用 Spring 7.0.12、JUnit Console 6.0.3、Mockito 5.23.0、AssertJ 3.27.7，`javac -parameters` 编译下列五类和同包 QueryAssert，加载 mockito-core javaagent 后按测试输出目录 scan-classpath。JUnit XML 分别为 PartTreeUnitTests 77、PageableExecutionUtilsUnitTests 6、WindowIteratorUnitTests 7、JdbcQueryLookupStrategyUnitTests 6、PartTreeJdbcQueryUnitTests 53，合计 149 通过，跳过与失败均为 0。编译提示 javax.annotation.meta.When 缺失，运行有 SLF4J 空实现及 Byte Buddy 弃用警告。这里没有运行 Spring JDBC 数据库集成测试。

另以 Order record 交给 PartTree，RP04 的 Java 对应方法得到两组参数数目 [1]、[1,2]，上限 3，排序 createdMs DESC、id ASC。重复 OrderBy 抛 IllegalArgumentException，未知字段抛 PropertyReferenceException。PageableExecutionUtils 用 Size=2、计数供应值 3，输入 (页号,内容数)=(0,1),(0,2),(1,1),(2,0)，总数依次 1,3,3,3，供应器调用 0,1,0,1。

签名探针使用 .NET SDK 11.0.101 的 csc、Microsoft.NETCore.App.Ref 11.0.1，先将只含表、列及 Condition 签名的 Shop.Schema.dll 编译为引用，再将 Design 的四段 C# 连同最小手写桩一起编译。两段调用分别放在有对应参数和 using 的异步方法体中。C# 14 与 15 均在启用可空检查与警告即错误时通过。这里只证明调用形状和跨程序集名称可绑定，尚未验证生成器、完整方法集、运行行为或 net10.0。

Python 3.15.3、SQLite 3.55.0 双连接文件库按 M1 软删夹具实测 RP04 的 3 对 5、RP06 三个偏移的 (3,o1)+(3,o2)、(3,o3)、(3,NULL)，RP07 从 o1 或 o2 继续得到 o2,o3 或 o3，查询计划使用 orders_seek 覆盖索引。RP09 先限两根再连接得四行，先连接后限行只得 l1,l2。RP12 原语试验每个 UPDATE 后读取 changes() 并插入 CHECK(ok=1) 守卫，直接计数依次 [1,0]、[1,1]、[0]，独立读回 (根版本,子版本,意图数,守卫数,B 根版本) 为 (1,1,0,0,1)、(2,2,1,0,1)、(2,2,1,0,1)。只试验一个 intent 表，未包含操作去重和 Kx 执行器。上述结果均不构成产品或云端通过证据。

## M4 包消费与发布

RP14 `PackageTests.cs` 从隔离 NuGet 源安装，分手写、只装 SQL、加仓库及插件、完整应用四套，C# 14/15 对 net10.0、net11.0 编译。复查程序集引用、实际加载的 analyzer 与生成树，运行时不含 Roslyn，Worker 不含本机数据库驱动，可移植包不强制引入宿主。按 [WASM](wasm.md) 分列托管、NativeAOT 和当前 NetWasm 目标 N，D1、DO 另记认证环境。执行真实 data 切片及 F31，查空根可裁剪、工厂绑定及每请求一次作用域。无目标证据不声明兼容。

RP15 `BudgetTests.cs` 分别在 Size=100/101、offset=10000/10001、IN=64/65、物理参数=96/97、列=64/65、SQL=65536/65537、载荷=524288/524289、游标=4096/4097 取边界。每维只改变该值。不可达边界用底层预算单测并另留实际 DSL 路径。已知超限零派发，超大返回关闭租约、交付 0。各宿主对照手写同形 DSL，在 0、1、32、100 根、每根 0/1/32 子项的适用组合预热 20 次再取 200 次原始样本。派发、桥字节和物化行数不得多于同形基准，列出分配、冷启动、p50/p95、峰值及发布压缩增量，不把查询计划字符串作为跨版本断言。

RP16 `UpgradeTests.cs` 以相同 schema 及新版本分别恢复旧程序集、旧游标、未知回执。升级后未授权的旧指纹、旧排序和旧租户游标必须失败，已批准旧投影仍可读。回退只恢复通过验证的运行包、生成器与 schema 绑定，保留未决操作和读回水位，不反向运行迁移。按候选提交归档 `artifacts/framework/<sha>/repositories/M4/` 内的 API、负例、生成摘要、宿主、TRX、清单、原始测量和结算轨迹。在 Plan 根执行 `python3 eng/ci/schedule.py --module repositories` 只验证调度。

## 上游行为与实施映射

唯一主参照为 Spring Data JDBC 4.1.4，固定 spring-data-relational 的 202cbdc1 和配套 spring-data-commons 的 6bfff26f。Commons 定义语法、窗口和审计行为。表中版本与关联集成测试只读源码作差分输入，实际运行范围以上节清单为准。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [resolveQuery](https://github.com/spring-projects/spring-data-relational/blob/202cbdc160af6a3ef1f6d2feff395a001c7e11e5/spring-data-jdbc/src/main/java/org/springframework/data/jdbc/repository/support/JdbcQueryLookupStrategy.java#L167-L174) | [prefersDeclaredQuery 与缺失分支](https://github.com/spring-projects/spring-data-relational/blob/202cbdc160af6a3ef1f6d2feff395a001c7e11e5/spring-data-jdbc/src/test/java/org/springframework/data/jdbc/repository/support/JdbcQueryLookupStrategyUnitTests.java#L107-L132) | Reader.cs 先选显式标记，禁止失效后退回方法名。 | RP02 越界 DSL 仅 007。 |
| 2 | [Predicate](https://github.com/spring-projects/spring-data-commons/blob/6bfff26f7be27cb2a09ce750f07eb36f3eb0b6d9/src/main/java/org/springframework/data/repository/query/parser/PartTree.java#L380-L395) | [重复排序和 And/Or 分组](https://github.com/spring-projects/spring-data-commons/blob/6bfff26f7be27cb2a09ce750f07eb36f3eb0b6d9/src/test/java/org/springframework/data/repository/query/parser/PartTreeUnitTests.java#L67-L100) | Grammar.cs 先解析组，再合并作用域，歧义拒绝。 | RP04 共三项，漏括号出现五项。 |
| 3 | [validateProperty](https://github.com/spring-projects/spring-data-relational/blob/202cbdc160af6a3ef1f6d2feff395a001c7e11e5/spring-data-jdbc/src/main/java/org/springframework/data/jdbc/repository/query/JdbcQueryCreator.java#L158-L192) | [shouldFailForQueryByList](https://github.com/spring-projects/spring-data-relational/blob/202cbdc160af6a3ef1f6d2feff395a001c7e11e5/spring-data-jdbc/src/test/java/org/springframework/data/jdbc/repository/query/PartTreeJdbcQueryUnitTests.java#L180-L190) | Binding.cs 在生成前拒绝隐式集合路径，检查参数角色。 | RP05 验证所有后缀参数数目。 |
| 4 | [getSelection](https://github.com/spring-projects/spring-data-relational/blob/202cbdc160af6a3ef1f6d2feff395a001c7e11e5/spring-data-jdbc/src/main/java/org/springframework/data/jdbc/repository/query/JdbcQueryCreator.java#L229-L253) | [投影、空值与存在查询](https://github.com/spring-projects/spring-data-relational/blob/202cbdc160af6a3ef1f6d2feff395a001c7e11e5/spring-data-jdbc/src/test/java/org/springframework/data/jdbc/repository/query/PartTreeJdbcQueryUnitTests.java#L237-L269) | Emitter.cs 选择闭合 DTO 列、空值分支与存在上界。 | RP08 只读取两列。 |
| 5 | [convertToJdbcValue 调用](https://github.com/spring-projects/spring-data-relational/blob/202cbdc160af6a3ef1f6d2feff395a001c7e11e5/spring-data-jdbc/src/main/java/org/springframework/data/jdbc/core/convert/QueryMapper.java#L368-L383) | [considersConvertersForQueryArguments](https://github.com/spring-projects/spring-data-relational/blob/202cbdc160af6a3ef1f6d2feff395a001c7e11e5/spring-data-jdbc/src/test/java/org/springframework/data/jdbc/repository/query/PartTreeJdbcQueryUnitTests.java#L760-L778) | Binding.cs 复用列转换器，额外验证 Worker 精度。 | RP08 读回 9007199254740993。 |
| 6 | [getPage](https://github.com/spring-projects/spring-data-commons/blob/6bfff26f7be27cb2a09ce750f07eb36f3eb0b6d9/src/main/java/org/springframework/data/support/PageableExecutionUtils.java#L52-L71) | [空尾页计数](https://github.com/spring-projects/spring-data-commons/blob/6bfff26f7be27cb2a09ce750f07eb36f3eb0b6d9/src/test/java/org/springframework/data/support/PageableExecutionUtilsUnitTests.java#L108-L116) | Emitter.cs 同语句左连接总数和当前页，保留空页总数。 | RP06 空尾页仍为 3。 |
| 7 | [SliceQueryExecution.execute](https://github.com/spring-projects/spring-data-relational/blob/202cbdc160af6a3ef1f6d2feff395a001c7e11e5/spring-data-jdbc/src/main/java/org/springframework/data/jdbc/repository/query/PartTreeJdbcQuery.java#L277-L292) | [createsPagedQuery](https://github.com/spring-projects/spring-data-relational/blob/202cbdc160af6a3ef1f6d2feff395a001c7e11e5/spring-data-jdbc/src/test/java/org/springframework/data/jdbc/repository/query/PartTreeJdbcQueryUnitTests.java#L633-L645) | ReadBounds.cs 区分普通分页参数与多取一条的切片，后者独立验证。 | RP06 探测行不交付。 |
| 8 | [getNextPosition](https://github.com/spring-projects/spring-data-commons/blob/6bfff26f7be27cb2a09ce750f07eb36f3eb0b6d9/src/main/java/org/springframework/data/support/WindowIterator.java#L94-L124) | [allowsToIterateAllWindows](https://github.com/spring-projects/spring-data-commons/blob/6bfff26f7be27cb2a09ce750f07eb36f3eb0b6d9/src/test/java/org/springframework/data/domain/WindowIteratorUnitTests.java#L114-L132) | RepositoryCursor.cs 只保留向前位置，绑定租户和完整排序。 | RP07 并列无漏项。 |
| 9 | [applyJoins](https://github.com/spring-projects/spring-data-relational/blob/202cbdc160af6a3ef1f6d2feff395a001c7e11e5/spring-data-relational/src/main/java/org/springframework/data/relational/core/sqlgeneration/SingleQuerySqlGenerator.java#L260-L274) | [单个子集合与根子查询](https://github.com/spring-projects/spring-data-relational/blob/202cbdc160af6a3ef1f6d2feff395a001c7e11e5/spring-data-relational/src/test/java/org/springframework/data/relational/core/sqlgeneration/SingleQuerySqlGeneratorUnitTests.java#L138-L183) | Emitter.cs 先限根再按复合键关联，禁止多层展开。 | RP09 三条明细完整。 |
| 10 | [touchAuditor 和 touchDate](https://github.com/spring-projects/spring-data-commons/blob/6bfff26f7be27cb2a09ce750f07eb36f3eb0b6d9/src/main/java/org/springframework/data/auditing/AuditingHandlerSupport.java#L155-L185) | [onlySetsModificationDataOnNotNewEntities](https://github.com/spring-projects/spring-data-commons/blob/6bfff26f7be27cb2a09ce750f07eb36f3eb0b6d9/src/test/java/org/springframework/data/auditing/AuditingHandlerUnitTests.java#L121-L136) | Changes.cs 用会话主体和时钟，仅创建时写创建审计。 | RP10 保持 u/100。 |
| 11 | [prepareVersionForUpdate](https://github.com/spring-projects/spring-data-relational/blob/202cbdc160af6a3ef1f6d2feff395a001c7e11e5/spring-data-jdbc/src/main/java/org/springframework/data/jdbc/core/JdbcAggregateTemplate.java#L655-L684) | [版本前后失配](https://github.com/spring-projects/spring-data-relational/blob/202cbdc160af6a3ef1f6d2feff395a001c7e11e5/spring-data-jdbc/src/test/java/org/springframework/data/jdbc/core/AbstractJdbcAggregateTemplateIntegrationTests.java#L1637-L1662) | Changes.cs 固定版本 1 和受检递增，拒绝溢出。 | RP10 两类过期写均拒绝。 |
| 12 | [按版本选择更新和删除](https://github.com/spring-projects/spring-data-relational/blob/202cbdc160af6a3ef1f6d2feff395a001c7e11e5/spring-data-jdbc/src/main/java/org/springframework/data/jdbc/core/JdbcAggregateChangeExecutionContext.java#L137-L151) | [deleteAggregateWithVersion](https://github.com/spring-projects/spring-data-relational/blob/202cbdc160af6a3ef1f6d2feff395a001c7e11e5/spring-data-jdbc/src/test/java/org/springframework/data/jdbc/core/AbstractJdbcAggregateTemplateIntegrationTests.java#L1274-L1300) | Changes.cs 所有删除带版本，分阶段写统一交 Data 守卫。 | RP12 第二项失败撤销根和意图。 |
| 13 | [EventPublishingMethodInterceptor.invoke](https://github.com/spring-projects/spring-data-commons/blob/6bfff26f7be27cb2a09ce750f07eb36f3eb0b6d9/src/main/java/org/springframework/data/repository/core/support/EventPublishingRepositoryProxyPostProcessor.java#L107-L129) | [保存、删除与按键删除](https://github.com/spring-projects/spring-data-commons/blob/6bfff26f7be27cb2a09ce750f07eb36f3eb0b6d9/src/test/java/org/springframework/data/repository/core/support/EventPublishingRepositoryProxyPostProcessorUnitTests.java#L108-L156) | 仓库服务把聚合写与完整投影放入一次显式 stage。查询及回放不触发隐式发布。 | RP17 付款后详情水位与列表等待。 |
| 14 | [RepositoryComposition.append](https://github.com/spring-projects/spring-data-commons/blob/6bfff26f7be27cb2a09ce750f07eb36f3eb0b6d9/src/main/java/org/springframework/data/repository/core/support/RepositoryComposition.java#L205-L224) | [片段分派次序与实现检查](https://github.com/spring-projects/spring-data-commons/blob/6bfff26f7be27cb2a09ce750f07eb36f3eb0b6d9/src/test/java/org/springframework/data/repository/core/support/RepositoryCompositionUnitTests.java#L97-L151) | 组合消费者静态绑定两个角色，主程序集和生成器没有投影类型。 | RP14 无可选包仍可构建，RP17 重复角色在第一次读前拒绝。 |

第 1–3 步先冻结声明和诊断。第 4–9 步与 10–12 步可并行，在 RP11 合并生成器，在 F31 复验同一安装候选。任一宿主丢失原子性时关闭对应能力，保留已验证的旧组合。
