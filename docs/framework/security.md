# Kx.Security · 实施与 TestSpec

F05 的跨模块样本由本模块在 M3 定义，先用受控替身跑通。实际联合验证独立按 [联合用例表](gates.tsv) 和调度图执行，不给主包增加其他参与方的运行时依赖。

模块只依赖 Core。宿主提供 IIdentityVerifier，业务策略实现 IPermissionEvaluator，组合入口依赖关系留在测试或应用。全程使用合成凭据引用、隔离测试主体和脱敏报告。

## M1 合同与拒绝优先

- `src/Kx.Security/{Contracts,Attributes,RuleIndex}.cs` 定义 Design 签名。建立匿名 trace、固定时钟 now=100、身份 u/A、ExpiresUnixMs=120 和资源 r。规则为 `document.read`、TenantRequired 与 ResourceRequired 均 true、权限 `read` 和 `owner`、Match=All。另设公开 `status` 路径。
M1 只冻结签名、手工矩阵和编译样本，以下运行断言、生成及跨库消费在 M2 执行。

- SEC01 在 `tests/Kx.Security.Tests/RuleIndexTests.cs` 验证未注册与大小写不符的 operation 拒绝，公开入口保持匿名，所需资源不可省略。手写规则表非法时启动失败。生成器负样本覆盖 `KXSECURITY001` 至 `004`，包括公开/受保护双标、17 项权限、非法 Match、声明类型错误、可持久化模型引用凭据。无效模型不能发射静态入口，定位诊断至用户声明。

SEC01 / SEC08 先编译带 AccessSurface 的独立库 A，Read 声明 document.read，缺宿主表仍生成一条规则。宿主 B 的 v7 正确装配，v8 改绑 document.list 或替换资源选择器，均 ArgumentException，候选工厂调用 0 次，v7 仍生效。手写清单同测。删去 A 的访问声明再编译，方法处 KXSECURITY001，不发射该表。

SEC08 增加双入口对照。A 只直接引 Core、Security 与私有 Generators，库内直调 IDocumentsAccessRules.EnterReadAsync。B 通过 A 的公开 Export 取得同一资源引用，按 Read 与 http、hub 形成 expected，再从实际注册的分发项生成 actual，调用 AccessManifest.Check。用两个不同签名的读取器替身绑定同一个 Read 和同一资源描述符，v7 发布一次，规则数为 1。v8 依次只替换第二个入口的同值描述符引用、漏登第二个读端、重复登记第一个读端、互换两个委托。每次均在分发表比对时抛 ArgumentException，读取器与候选工厂调用均 0，旧版两端仍可用。修复后 v9 两端再各调用一次。2026-12-24 的 SDK 11.0.101 对照用两个独立程序集，公开静态导出编译成功，改回 internal 后消费方 CS0122。克隆的 record 通过值比较，ReferenceEquals 可检出替换。此对照未调用产品生成器。F13 的 R-Resource 用真实 RPC 两桥，以 find(7) 同取规范 7，再换等值描述符，断言原版仍可用、候选业务构造零次。
- SEC02 以 `tests/Kx.Security.Tests/DecisionTests.cs` 枚举 Permit/Deny/Abstain 的全部 9 对。All 仅 Permit/Permit 通过，Any 恰好 5 对通过。记录短路后 evaluator 的实际调用次数，确保没有额外 I/O。未知值、抛错转 unavailable，检查未执行业务。空受保护权限表在启动期拒绝。

## M2 运行时与静态组合

1. 在 `src/Kx.Security/SecurityGate.cs` 实现清单查询、匿名入口限制、身份核验、预算收紧和授权。CredentialRef 只按对象身份在测试适配器内解析，finally 移除引用。测试组合根先取得匿名入口资源，验证成功后才为用户处理器建 scope。
2. SEC03 在 `IdentityTests.cs`、`BudgetTests.cs` 验证 A/u 与 B/u 交错 100 次，租户缺失、租户不符、资源不属 A、跨请求引用、已绑定 Context 均被拒绝。未到期成功时原 context 匿名、返回 u/A。父预算 105 时返回 105，父预算 200 时返回 120。now=120 的入站认证失败，父截止与撤销同时到达以父截止为先，调用方同时取消以取消为先。暂停在最后一项授权时到期，恢复后不放行。
   - F01 用真实 Security 复测 [Core 的 C02/C03](core.md)。SEC03 固定匿名父截止 105、时钟 100、document.read、r、All(read,owner)。先对 A/u 到期 120 放行，只派生截止 200（结果 105），重绑 B 报 core.identity_bound，105 不执行业务。另组时钟重置 100，每次建全新父上下文、CredentialBinding 和凭据引用。首路宿主无认证结果；次路先使原会话撤销，重读当前状态返回 null；第三路换租户 B，验证 u/B 到期 120、RequestedTenant=B、r 归属 B 且两个 Permit，104 调用。三路 verifier 和 release 各 1 次，前两路均 unauthenticated 且 evaluator=0，末路 evaluator=2、截止 105，业务增量 0/0/1。负控复用撤销前授权应检出额外调用。
3. 在 `src/Kx.Generators/Features/Security/` 解析声明、检查冲突并生成规则表，测试放 `tests/Kx.Generators.Tests/Features/Security/`。静态和手写清单排序后比较所有规则字段、全部 SEC01–03 的决定及调用顺序。重排无关源码后字节一致，不引用运行时反射。

## M3 入口故障与恢复

- SEC04 在 `tests/Kx.Security.Tests/Composition/` 先跑 HTTP、AOP、工具入口替身。真实入口归联合验收，宿主身份组件按官方公开验收样本验证受众、时间、撤销及合法轮换。只断言验证结果和映射，报告不含凭据。缺失、无效、权限不足、验证服务停止及重复认证输入分别得 401、401、403、503、400。校验 Bearer challenge，无效凭据与无凭据响应区分。验证器、缓存、处理器、工具分发均计数，拒绝后的下游计数全为 0。嵌套工具恢复不同租户被拒绝，父上下文保持原值。
- SEC05 在独立验收使用明确受控的恢复入口替身，核对身份查询及回调次数。真实 SignalR、Execution 与以下宿主实验纳入 F05。先认证并入组，令 DO 休眠，同时挂起一个待恢复步骤；撤销身份，重建实例，以同一关联 ID 触发 Hub 与步骤恢复。两者都查询当前身份且无副作用，任务状态按 IJobAccess 拒绝约定转为 Paused。另测身份有效但成员关系撤销、无恢复能力、Origin 不在清单、流第一帧后撤销、重建时 verifier 抛错和再次连接成功。流不发第二项，旧作用域只释放一次，队列不得把拒绝记为已执行业务。workerd 与隔离 Cloudflare 各保留报告；无法实际触发休眠仅算重建样本。
- SEC06 在授权错误、日志、指标标签、序列化声明、DO 附件、任务快照和生成文件检查合成标记零泄露。credential.ToString() 恒为 [redacted]。验证拒绝、取消、请求结束后映射条目数均为 0。

### SEC07 防止身份从序列化边界恢复

1. 以 Design 的 document.read 样本复制一组目标、主体和决策计数器。先断言两次策略评估后拒绝，安全事件的字段集合与值精确匹配。将 owner 改 Permit，命中 u/A，DeadlineUnixMs=105，原匿名对象不变。改 RequestedTenant 为 B 时 verifier 一次，evaluator 与处理器均为 0。将 credential 替换为同样打印 [redacted] 的新对象，必须返回 unauthenticated。
2. 显式入口 DTO 依次嵌套 CredentialRef、VerifiedIdentity[]、包含 AccessRequest 的封闭泛型、深层 KxContext，固定 KXSECURITY004 诊断位置，程序不得发射该入口的安全清单。末位调用参数 KxContext 正常通过。断言事件列名恰为 Design 列出的五个，trace、错误响应、缓存载荷和快照中不存在合成凭据原文。
3. 同一匿名上下文分别处理仅含主体和权限字符串的普通 DTO、仅有既往成功日志的恢复事件。若无当前关联，均不得调用 WithIdentity 或执行处理器。受控恢复关联仍有效但当前权限撤销时重验失败，禁止发出第二个流项、任务副作用或工具调用。将普通请求、休眠恢复、队列恢复及嵌套调用的期望与实际决定分别归档。

4. SEC07 对同一闭合泛型 DTO 分别使用普通 string 属性、带 `[property: SecuritySensitive]` 的 string 和标记类型的宿主会话，首例生成，后两例在首次引入处各得 KXSECURITY004，均无入口表。再逐项覆盖 Design 禁传表中的合法字段形状及带标记的调用参数。
5. SEC03 / SEC07 用相同 trace、document.read、105 父截止，末项等待 5ms 后同时取消与到期、仅到期。分别断言原令牌取消与 Core 截止异常，事件均 cancelled，码依次 security.cancelled、core.deadline_exceeded。改截止 110，让末项在 105 自抛无关取消，异常为 security.unavailable，事件 unavailable 与同码。每例仅一条五字段事件，耗时 5，release 一次，残余映射、业务 scope 及处理器均为 0。

### SEC08 调用租约与策略切换

- M1 在 `src/Kx.Security/CredentialBinding.cs` 冻结签名，M2 在 `tests/Kx.Security.Tests/CredentialBindingTests.cs` 以屏障挂起首个 verify。跨引用先调用返回 null，正确引用第一次调用暂停，第二次立即 null。两个 DisposeAsync 同时到来，均须等待，恢复 verify 后丢弃身份，release 运行 1 次。另测验证通过后 release 抛错为 unavailable、验证已拒绝再释放失败保留 unauthenticated，两例作用域创建数均为 0。验证器主动抛无关取消异常且父预算充足为 unavailable。
- M3 在 `Composition/BearerChallengeTests.cs` 仅用合成字段，大小写变化及两个 ASCII 空格分别进入一次宿主验证。逗号合并、仅有 Bearer、混合两种渠道分别得 400，验证次数 0。未带凭据为 401 与 Bearer，验证器返回 null 为 401 与 `Bearer error="invalid_token"`，不可判定为 503，禁止在报告中记录原输入。
- `Composition/PolicySwapTests.cs` 捕获版本 7 后篡改输入数组，仍按 read、owner 依次求值。在末项 Permit 返回前、release 等待中分别发布 8，均得 unavailable、处理器运行 0 次。下一请求按 8 拒绝，发布 9 恢复旧规则并重新核验后才允许。模拟入场时资源属 A，在提交前改为 B，条件写入受影响行数 0，事件发布 0 次。另在确认提交后切换版本，先前成功仍保留。各场景的租约释放数与创建数相等。

### SEC09 与 F05 续接时规则已改变

在 `Composition/PolicySwapTests.cs` 另设无资源操作，v7 为 u/A 授权并发送首帧，登记待执行步骤。在下一项入场前发布 v8 Public，等切换完成才开始两次续接。均须 security.forbidden，Gate、验证器、第二帧与任务处理器增量均为 0，旧流清理一次，任务 Paused。真实休眠另跑一轮，首帧后结束旧流并清理，在空闲 Open 状态休眠。切版后用受控关联和已确认的业务游标申请续接，同样在 Gate 前拒绝，不从附件恢复运行中的流。全新 v8 公开请求匿名放行且不验证。v9 恢复保护，以有效关联重连并显式 Resume，连接、Resume 和随后 run 每次入场各重新核验。独立复跑 SEC05 原撤权分支，保护规则不变时两路各查一次当前身份，业务 0 次，不能以本例的提前拒绝替代。

### SEC10 方法授权切片

独立阶段使用本地入口与受控宿主。联合验收从 [Boot](boot.md) 的 minimal 工程开始，将本切片放入 `tests/app/Program.cs`。按需加入领域包与受控替身，使用 `dotnet kx build`、`dotnet kx explain --format json`、`dotnet kx test-slice app` 检查实际注册、覆盖和运行结果。仅切片构建启用测试替身，单独验证生产构建不含替身。

1. M1 在 `src/Kx.Security/{Attributes,AccessEntry}.cs` 固定 ResourceMember、AccessResource、AccessDeclaration、AccessBinding、AccessManifest.Check 与一次入场签名。下列诊断在 M2 用源码与绑定签名夹具验收，真实桥在联合验收复测。空业务项目仅含 IDocuments、实现、根和一个宿主替身。以同一 public 方法分别删去许可、重复标注、改错线名，断言 KXSECURITY001。RPC 两处线名冲突单测 KXRPC006，缺少受保护能力不得开路由。HTTP 与 Hub 控制器各用一次按值末参 CancellationToken，核对只从已准入上下文注入且不进 schema。把令牌移进请求字段、响应字段或在该末参添加 SecuritySensitive，分别由安全读取器报 KXSECURITY004。移除违规字段后恢复。
2. M2 在 `src/Kx.Generators/Features/Security/AccessRules.cs` 同一 AccessRules 单元一次发射静态选择器、Create、Export、EnterReadAsync。无 Boot 也能调用，加入 Boot 签名夹具后仍只有一份、无 KXGEN003，组合根只消费。`tests/Kx.Security.Tests/Composition/DocumentEntryTests.cs` 对 Read 传入 u/A、Id=r。两个 Permit 时依次记录 verify、read、owner、release、scope、target 各一次，任一 Abstain 均无后两项。Public 路径身份访问 0。拒绝时不允许从缓存命中、校验或构造目标。
3. M3 用释放屏障夹在允许和开 scope 之间切换清单，预期 unavailable、release=1、scope=0。已拒绝又释放失败保留 forbidden。改正后新租约重新验证成功；复用旧引用仍失败。HTTP 与 Hub 两种读取器替身分别从路由和顶层字段抽取同一规范 ID，替换描述符引用在发布前失败。逐项对照手写 AccessEntry，记录脱敏事件一次。
4. M4 在下述独立矩阵保存 SEC10 生成方法与计数。另跑 [五次调用](validation.md#五个模块的本地对照实验)，第一轮拒绝仍归还一次、作用域为零。该替身不作为真实验证器或撤权证据。

### SEC11 一次入场只记录一次最终拒绝

1. M1 在 `tests/Kx.Security.Tests/EntryRejectionTests.cs` 固定五个公开字段，直接构造四参、五参 AccessEntry。输入 document.read、已核验 A/u、资源 r、两项许可。verify、evaluate、release、sink、scope、target 共用一次有序计数。未安装 sink 不增加观察调用，成功场景 scope 和 target 各 1，其他测试中两者始终 0。
2. M2 在 `src/Kx.Security/AccessEntry.cs` 的最外层完成终态分流，内层始终等短租约释放。只按已定的三种静态码构造 AccessRejection。两项许可为 Permit、Abstain，时钟 101 入场、106 清理完成，预期按序 verify、read、owner、release、sink，事件为原 TraceId、document.read、Forbidden、security.forbidden、5。改为过期、provider 抛错和最终版本改变，分别得到 Unauthenticated、Unavailable、Unavailable。未登记操作仅传 null，禁止把外部字符串回显到记录中。
3. M3 先让释放也失败，原拒绝与一次事件必须保留。仅释放失败则记 Unavailable。让 sink 返回 false 或抛出带哨兵的异常，确认业务错误引用与字段不变，无二次验权、二次通知或泄露。时钟倒退时 ElapsedMs 为 0。拒绝前父令牌已取消和仅截止分别维持原停止条件，sink=0。另在 owner 弃权、Gate 已抛出 forbidden 后挂起 release，取消父令牌后允许释放正常完成。保留原 forbidden，释放及 sink 各 1 次，scope=0。仅改 owner 为 Permit，释放窗口同样取消则为原令牌取消，sink=0。F05 中仍受保护的恢复调用进入 AccessEntry 后撤权，预期一次拒绝，后续处理与缓存均为零。受保护入口降为 Public 时在 Gate 前拒绝，AccessEntry 未运行，sink=0。把 AccessRejection 及 KxException 的测试派生类分别加入恢复 DTO，均须报 KXSECURITY004。负控将通知提到 release 之前，逐步序列必须能发现。

**2026-12-24 本地对照。** 在隔离的 net11.0 控制台项目使用 SDK 11.0.101，清空 NuGet 源，以 `dotnet build -p:UseAppHost=true -c Release` 构建，直接运行宿主三次，逐字节比较输出一致。在 finally 先追加释放标记再通知失败，令观察者抛出异常。已登记和未知两种分支都先见释放，捕获的拒绝仍是原引用。该实验只检验手写对照的区分能力，产品实现和 NetWasm 仍按本页验收。

### SEC12 · 身份来源与执行入口独立替换

1. M1 `tests/consumers/Security/Detached/` 仅引 Security，按 SEC01 的 document.read 规则手写清单。以两个可计数的身份、权限端口手写合法、无凭据、过期三次的预期，M2 实测，业务次数依次为 1、0、0。
2. M2 一个端口一次只改一项决定，重跑 SEC02 的 9 对结果。保留声明表只换身份实现，核对拒绝分类和顺序。撤掉必需端口，处理器构造次数和凭据读取次数为零。
3. M3 在不同消费者给同一入口分别配请求和恢复适配器。首调成功后撤销，再恢复时重新核验且零业务调用。只导出 SEC11 静态拒绝码，调用方独立映射外壳。
4. M4 直接校验主程序集无具体身份 SDK、HTTP、Hub、Job 及日志后端。断开传输仍跑全部决定表。将旧授权放入重放夹具，必须能检出额外业务调用。

## M4 放行和迁移

在 Plan 运行 `python3 eng/ci/schedule.py --module security` 查阅任务和依赖。以下均为将来的验收要求。独立包消费者在普通 .NET、NativeAOT、当前 NetWasm 上分别执行 SEC01–11，记录纯决策耗时、宿主等待、1/16 项最坏路径、拒绝短路次数、常驻映射条目与压缩体积。无真实 verifier 证据时只认便携包，平台不得宣传受保护入口。证据放 `artifacts/framework/<sha>/security/M4/`，包含诊断位置、规则表版本、决定矩阵、跨租户与恢复时序、脱敏扫描结果及依赖闭包。新入口无策略、旧权限删改或策略放宽都触发跨模块回归，先部署包含新旧操作的显式审核清单再迁移调用方，未知操作始终关闭。

## 上游行为与实施映射

运行时主参照为 Spring Security 7.2.1。由 [RequestMatcherDelegatingAuthorizationManager.authorize](https://github.com/spring-projects/spring-security/blob/b21fb6d69a1392ed3b0d83ebd8e931bf2670faee/web/src/main/java/org/springframework/security/web/access/intercept/RequestMatcherDelegatingAuthorizationManager.java#L67) 与 [RequestMatcherDelegatingAuthorizationManagerTests.checkWhenMultipleMappingsConfiguredThenDelegatesMatchingManager](https://github.com/spring-projects/spring-security/blob/b21fb6d69a1392ed3b0d83ebd8e931bf2670faee/web/src/test/java/org/springframework/security/web/access/intercept/RequestMatcherDelegatingAuthorizationManagerTests.java#L71) 确认未注册入口不能默认放行。Kx 保留入口分派、组合决策、逐消息授权与 HTTP 挑战，使用静态操作清单与每次调用核验的上下文，收紧空规则和弃权语义。

方法与装配入口另核对[Spring Security 方法授权](https://docs.spring.io/spring-security/reference/servlet/authorization/method-security.html)，对应 SEC10。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [RequestMatcherDelegatingAuthorizationManager.authorize](https://github.com/spring-projects/spring-security/blob/b21fb6d69a1392ed3b0d83ebd8e931bf2670faee/web/src/main/java/org/springframework/security/web/access/intercept/RequestMatcherDelegatingAuthorizationManager.java#L67) | [RequestMatcherDelegatingAuthorizationManagerTests.checkWhenMultipleMappingsConfiguredThenDelegatesMatchingManager](https://github.com/spring-projects/spring-security/blob/b21fb6d69a1392ed3b0d83ebd8e931bf2670faee/web/src/test/java/org/springframework/security/web/access/intercept/RequestMatcherDelegatingAuthorizationManagerTests.java#L71) | `RuleIndex.cs` 按 operation 精确匹配，`Features/Security/Rules.cs` 生成唯一索引。未匹配即拒绝，不做路径通配。 | SEC01 未注册和大小写不符均拒绝，公开 status 保持匿名。 |
| 2 | [AuthorizationManagers.allOf](https://github.com/spring-projects/spring-security/blob/b21fb6d69a1392ed3b0d83ebd8e931bf2670faee/core/src/main/java/org/springframework/security/authorization/AuthorizationManagers.java#L92) | [AuthorizationManagersTests.checkAllOfWhenEmptyThenGrantedDecision](https://github.com/spring-projects/spring-security/blob/b21fb6d69a1392ed3b0d83ebd8e931bf2670faee/core/src/test/java/org/springframework/security/authorization/AuthorizationManagersTests.java#L168) | `RuleIndex.cs` 改为空权限表装配失败。`SecurityGate.EnterAsync` 的 All 要求每项明确 Permit。 | SEC02 空保护表启动失败，9 对中仅 Permit/Permit 通过。 |
| 3 | [AuthorizationManagers.anyOf](https://github.com/spring-projects/spring-security/blob/b21fb6d69a1392ed3b0d83ebd8e931bf2670faee/core/src/main/java/org/springframework/security/authorization/AuthorizationManagers.java#L45) | [AuthorizationManagersTests.checkAnyOfWhenOneGrantedThenGrantedDecision](https://github.com/spring-projects/spring-security/blob/b21fb6d69a1392ed3b0d83ebd8e931bf2670faee/core/src/test/java/org/springframework/security/authorization/AuthorizationManagersTests.java#L31) | `SecurityGate.EnterAsync` 的 Any 保留首个允许即短路，全部弃权或拒绝均关闭，不可用单独返回错误。 | SEC02 9 对中 5 对通过。首项 Permit 时第二项调用次数 0。 |
| 4 | [AuthorizationChannelInterceptor.getAuthentication](https://github.com/spring-projects/spring-security/blob/b21fb6d69a1392ed3b0d83ebd8e931bf2670faee/messaging/src/main/java/org/springframework/security/messaging/access/intercept/AuthorizationChannelInterceptor.java#L99) | [AuthorizationChannelInterceptorTests.preSendWhenAllowThenSameMessage](https://github.com/spring-projects/spring-security/blob/b21fb6d69a1392ed3b0d83ebd8e931bf2670faee/messaging/src/test/java/org/springframework/security/messaging/access/intercept/AuthorizationChannelInterceptorTests.java#L83) | `SecurityGate.cs` 将上下文查询改为请求级 IIdentityVerifier，按可信主体、租户和截止时间建立新上下文。 | SEC03 父预算 105 保持 105，父预算 200 缩至 120，跨请求引用被拒绝。SEC08 关闭与验证重叠时归还一次、处理器零次。 |
| 5 | [BearerTokenAuthenticationEntryPoint.commence](https://github.com/spring-projects/spring-security/blob/b21fb6d69a1392ed3b0d83ebd8e931bf2670faee/oauth2/oauth2-resource-server/src/main/java/org/springframework/security/oauth2/server/resource/web/BearerTokenAuthenticationEntryPoint.java#L68) | [BearerTokenAuthenticationEntryPointTests.commenceWhenInvalidTokenErrorThenStatus401AndHeaderWithError](https://github.com/spring-projects/spring-security/blob/b21fb6d69a1392ed3b0d83ebd8e931bf2670faee/oauth2/oauth2-resource-server/src/test/java/org/springframework/security/oauth2/server/resource/web/BearerTokenAuthenticationEntryPointTests.java#L130) | `Composition/BearerChallengeTests.cs` 锁定错误码到挑战头的映射。HTTP 适配器保留状态码，剔除内部错误信息。 | SEC04 无效凭据为 401 与 invalid_token，权限不足为 403，不可用为 503。 |
| 6 | [AuthorizationChannelInterceptor.preSend](https://github.com/spring-projects/spring-security/blob/b21fb6d69a1392ed3b0d83ebd8e931bf2670faee/messaging/src/main/java/org/springframework/security/messaging/access/intercept/AuthorizationChannelInterceptor.java#L68) | [AuthorizationChannelInterceptorTests.preSendWhenDenyThenException](https://github.com/spring-projects/spring-security/blob/b21fb6d69a1392ed3b0d83ebd8e931bf2670faee/messaging/src/test/java/org/springframework/security/messaging/access/intercept/AuthorizationChannelInterceptorTests.java#L89) | `HubAdmission` 与 `IJobAccess` 在仍受保护的恢复事件中重新调用 `ISecurityGate.EnterAsync`，拒绝后阻止受保护帧和副作用。 | SEC05 撤权后无第二个流项。SEC09 / F05 重建时任务转 Paused，执行次数 0，已改公开的受保护续接在 Gate 前拒绝。 |
| 7 | [AuthorizationChannelInterceptor.setAuthorizationEventPublisher](https://github.com/spring-projects/spring-security/blob/b21fb6d69a1392ed3b0d83ebd8e931bf2670faee/messaging/src/main/java/org/springframework/security/messaging/access/intercept/AuthorizationChannelInterceptor.java#L94) | [AuthorizationChannelInterceptorTests.preSendWhenAuthorizationEventPublisherThenPublishes](https://github.com/spring-projects/spring-security/blob/b21fb6d69a1392ed3b0d83ebd8e931bf2670faee/messaging/src/test/java/org/springframework/security/messaging/access/intercept/AuthorizationChannelInterceptorTests.java#L102) | `Features/Security/Rules.cs` 检查禁用的线类型。组合根保留事件通知，仅投影五个安全字段，不发布凭据和原始消息。 | SEC06 映射条目归零。SEC07 禁止类型报 KXSECURITY004，历史事件无法恢复身份。 |
| 8 | [AuthorizationManagerBeforeMethodInterceptor.attemptAuthorization](https://github.com/spring-projects/spring-security/blob/b21fb6d69a1392ed3b0d83ebd8e931bf2670faee/core/src/main/java/org/springframework/security/authorization/method/AuthorizationManagerBeforeMethodInterceptor.java#L248-L266) | [AuthorizationManagerBeforeMethodInterceptorTests.invokeWhenCustomAuthorizationDeniedExceptionThenThrows](https://github.com/spring-projects/spring-security/blob/b21fb6d69a1392ed3b0d83ebd8e931bf2670faee/core/src/test/java/org/springframework/security/authorization/method/AuthorizationManagerBeforeMethodInterceptorTests.java#L142-L149) | AccessEntry 在分发前检查，受保护操作须明确许可，拒绝或释放失败均不建业务作用域。 | SEC10 两项许可才进入目标，版本切换时释放一次且不开 scope。 |
| 9 | [AuthorizationManagerBeforeMethodInterceptor](https://github.com/spring-projects/spring-security/blob/b21fb6d69a1392ed3b0d83ebd8e931bf2670faee/core/src/main/java/org/springframework/security/authorization/method/AuthorizationManagerBeforeMethodInterceptor.java#L258) | [AuthorizationManagerBeforeMethodInterceptorTests](https://github.com/spring-projects/spring-security/blob/b21fb6d69a1392ed3b0d83ebd8e931bf2670faee/core/src/test/java/org/springframework/security/authorization/method/AuthorizationManagerBeforeMethodInterceptorTests.java#L122) | 授权事件限定在 AccessEntry 已归还租约的最终拒绝分支。 | SEC11 按序查释放和通知，注入失败的 sink 再查原异常。 |
| 10 | [AuthorizationManagers.allOf](https://github.com/spring-projects/spring-security/blob/b21fb6d69a1392ed3b0d83ebd8e931bf2670faee/core/src/main/java/org/springframework/security/authorization/AuthorizationManagers.java#L92) | [AuthorizationManagersTests.checkAllOfWhenEmptyThenGrantedDecision](https://github.com/spring-projects/spring-security/blob/b21fb6d69a1392ed3b0d83ebd8e931bf2670faee/core/src/test/java/org/springframework/security/authorization/AuthorizationManagersTests.java#L168) | 组合授权决定时保持同一拒绝规则，独立替换身份端口 | SEC12 |

并行顺序为 1 先验收操作清单，2–3 组成策略分支，4 和 5 分别完成身份与挑战映射，7 先验证声明。三路汇合后跑 6 和 7 的真实调用样本。回退时整组恢复已审核的规则版本、资源映射与身份适配器，重新验证现有连接和任务关联，未通过的操作保持关闭。
