# Messaging · 派发与验收

Kx 的模块目录为 `src/Kx.Messaging/`、`src/Kx.Messaging.Cloudflare/`，测试分别在 `tests/Kx.Messaging.Tests/`、`tests/Kx.Messaging.Cloudflare.Tests/`。先按锁定 Design 的 `docs/framework/messaging.md` 和 Core 构造端口。M1/M2 用脚本化 provider，Cloudflare.Runtime 只阻塞对应适配验收。测试批次每个宿主回执附源、条目序号、处理次数和决定，屏蔽正文。以下均为待实现 TestSpec。

## M1 合同与负例

- MSG21 在 `SequenceCodec.cs` 手写 SequencedBody、SequenceCodec 消费声明和 x.2 完整帧，冻结 Number 的 1..9007199254740991 与大端布局。只装 Messaging 的消费者无需持久端口或生成器。

- MSG20 独立消费者只装 Messaging，先禁用生成器，按 Design 的 Counted 发送，输出一份长度为 1 的正文 07，提交 1 次，IIdSource 1 次，核对 Kind、Version、目标、UTC 和回执。M1 手录输出，M2 再开生成器对比同一固定输入的逐字节帧。用会在构造时抛错的隔离器、接收者与持久端口做负控，三者均不触达。缺目标和错误版本零提交。接单确认丢失只回原 Id 的 SubmittedUnknown。M2 在 `MessageSender.cs` 实现，不从云叶包取工厂。M3 只装本地事件且无 transport 仍可通知，反向只装 sender 无 IQuarantine 仍可提交。M4 对比发布依赖与 AOT 引用，禁止传递引入可靠、集成、SQL 和作业模块。
- 本地取固定提交 6774ccd8e29d35898ef2fa47073e86ade0fc0501 的 MessageSendingTemplateTests 和 TestMessagePostProcessor，以 spring-messaging 7.1.1 运行 JUnit。最初 10/11，失败项缺 tools.jackson.core.JacksonException。补齐测试类路径的 Jackson core/databind 3.1.3、annotations 2.21 后 11/11。这里只验证 Spring 参照，不能据此为 Kx 引入 JSON 依赖。

- `Contracts.cs`、`Frame.cs` 先冻结 public API 与独立消费快照。MSG01 手写参照帧 `4b5801` 应失败。正例 Id=A、Kind=k、v1、两个空引用、时刻 0、body=ff，完整十六进制 `4b584d01 0141 016b 0001 00 00 0000000000000000 00000001 ff`。逐字节截断、超长前缀、版本 0 和追加尾字节，处理器计数全零。
- `src/Kx.Generators/Features/Messaging/` 及 `tests/Kx.Generators.Tests/Features/Messaging/` 开 MSG02。重复三元组、错误 codec 分别锁定 KXMESSAGING001/002，旧新版本各注册一次编译成功。同一 ID 重投两次不被本层去重；将结果发成新事件，断言新 ID、父 ID 与原关联 ID。

- MSG14 在 `ListenerGenerationTests.cs` 按 Design 的 Counted 和 Stock 固定三份源。第一份删去 Destination 命名实参和 Receive 上的 MessageListener，保留 EventListener。第二份只恢复 Destination，第三份再恢复 MessageListener。M1 手录快照，M2 分别编译运行。应得 0/1/1 个发送绑定，0/0/1 个接收绑定，事件始终只登记一次。打乱 partial 顺序应逐字节相同。多加 Again 与改 When 为字符串表达式分别只报 KXMESSAGING001、002。移走 Reliability 引用后仍编译。首份误留 Destination 必须被输出多一项的断言捕获。单独只调 CreateEvents(root.OpenScope,clock,resolve0)，不用 Bind、Boot 或 transport，装配时解析 0 次，发布后才解析 Stock，独立域释放一次。

## M2 主实现

- MSG21 `SequenceCodecTests.cs` 使用时刻 0、k/v1、x.2、Data=ff，整帧必须为 `4b584d0103782e32016b00010000000000000000000000000010010178000000000000000200000001ff`。测试零长数据、最大合法编号、点分逻辑名与不同正文快照。逐字节截断、尾随 00、序号 0、超安全整数、空流、超长流、非法 ASCII、长度 ffffffff 均走坏帧隔离，零业务调用。相同封套交两次 MessageBus 得同一字节，新的 receipt 不修改原帧。无持久端口时按 2、1、3 交付仍依到达次序调用。

- `MessageBus.cs` 先整批预编码再提交。MSG03 两条 body 为切片与空数组，SendBatchAsync 返回未完成任务后修改原数组，provider 仍收到原值。空批次 0 次提交，重复 ID、101 条、最后一条超限均 0 次；恰好 120000 字节两帧 1 次，返回顺序与输入一致。
- `ManualDispatch.cs` 分版本派发，`QueueConsumer.cs` 与 `QueueBus.cs` 放适配包。MSG04 配置 503 有/无错误头、提交后断线、已确认后取消，分别保存可证明的提交状态。无证据均 SubmittedUnknown，无自动重投。MSG05 模拟 A 成功 B 异常 C 未知版本且隔离成功 D 请求 17 秒，按 A/Ack、B/Retry(5)、C/Ack、D/Retry(17) 逐条断言，无重复决定。取消 B 时阻止 C/D 进入处理器，批次失败，A 保留 Ack。

- MSG15 在 `TypedSenderTests.cs` 脚本 ID=A、时钟=10，以 Counted(7) 对照手写 Envelope 和原始十六进制。完整 35 字节为 `4b584d0101410b62696e2e636f756e74656400010000000000000000000a0000000107`。时钟改为 20 后复发同一 Envelope，两个提交的字节完全一致。第二次模拟断线只见 SubmittedUnknown 和两次总提交。覆写同闭合发送器后只命中替代实现。缺 transport 只阻断外发。
- MSG16 在 `EventListenerTests.cs` 让顺序值为 20、10、10 的 C、B、A 监听同类型。锁住 A 的 Task，B、C 和发布返回均须等待，放行后记录 A/B/C。同序按签名。令 B 条件为 false 时 A/C，令 B 抛错时 A/B，调用者收到原异常。无订阅正常完成。连续两次发布的域分离，域内共享，异常路径也释放。

## M3 集成故障

- MSG21 `tests/Kx.Messaging.Cloudflare.Tests/ReplayTests.cs` 模拟 QueueConsumer 收 2、1、3，2 持久接管，1 短暂失败，3 持久接管，断言 Ack/Retry(5)/Ack。再用原始 1 的字节和维护回执走 DispatchAsync，确认处理器只收到原业务 Id。拒绝伪造源、跨租户和旧读者丢失。隔离器确认时即使 Ack，业务恢复单仍未完成。负控把 Ack 当作业务确认并关闭恢复单，必须检测到账本缺 1。M3 由脚本接收端给出决定，真实有序收件留 F16。

- MSG06 给隔离端口注入保存失败和回执丢失，两次都 Retry，随后同一来源及回执重入只存一份并 Ack。换来源同回执应独立。覆盖伪造租户正文、跨调用作用域残留和注册缺失。
- MSG07 以 workerd 真实队列绑定运行 MSG01/04/05。分别记录绑定能直接注入的故障和测试桥模拟故障。以同一消息 ID、不同 ReceiptId 倒序投递，断言两次处理；组合 Reliability 时额外断言持久写一次。人为使 Ack 抛错，批次失败且不再调用 Retry 同一条。
- F16 与 REL17 用私有 Generators、Messaging、Reliability 与云消费桥，移去 Stock.Receive 标记，编译 Inventory.Audit 的 InboxListener，外层登记冲突码，Bind 传入 CountCodec、Inventory 与 store 的域工厂，禁止另加手写 Inbox 包装或 Boot。测试变体以独立流水号累加业务写入，B 在 stage 内抛错。以同一已验证租户、同一消费者接收 A、B、C 三条不同 ReceiptId。A 的业务写入与 Inbox 已提交，B 回滚，C 为 A 的完整原帧重投。验证决定依次为 Ack、Retry(5)、Ack，只有 B 再投，重开数据库仅一条 A 的业务效果。换成不查重的普通订阅后 A 与 C 都执行，计数必须为 2。再以同 ID 异帧触发冲突，确认隔离后才 Ack。
- MSG08 在受控 Cloudflare 环境验证实际批处理、过大请求、重试后死信接收以及缺失队列指标不改变决定。以每条稳定 ID 比对源、消费者与死信，测试期间禁依靠到达顺序。队列未配置或无真实投递记录不能签发云验收。

### 版本与真实字节

MSG09 在 M1 冻结 ByteArrayCodec 无参签名，M2 仅用主包按 Input/Output 注册，验证 ff 子切片与空正文，修改输入或解码结果后原编码和原帧不变。M3 将 Design 两个帧分别交原始 codec，以及装配了应用静态 JSON codec 的另一 Kind。原始 ff 和空字节均合法；JSON 目标必须隔离相同原始正文。核对第二个帧中两个 ID 都是 A，修改外层版本或未注册的内层版本只产生一条隔离记录。恢复旧 handler 后原帧重放，Id、父 ID、时间与版本全部不变。MSG10 同一条消息第 1 次保存原帧成功但隔离回执丢失，第 2 次消费原始 Host Receipt，不能出现两个隔离对象。

### 主机与协议边界

- MSG11 在 `MessageBusTests.cs` 输入 A/B/C，假传输依次返回 B/Accepted、A/Accepted、B/Accepted、X/Accepted。结果为 A/Accepted、B/SubmittedUnknown、C/SubmittedUnknown，调用一次。Cloudflare 绑定整批抛带 NotSubmitted 的 CfPortException 时三项均 NotSubmitted，普通断线三项均未知。单条仅命中单发方法。
- MSG12 `QueueConsumerTests.cs` 将第二条 Attempts 设 0、重复第一条宿主 ID、换到未经核验的共享队列，三次整批均零处理零结算。将 MSG01 最后五字节换成 00000000，长度 24、空 Body 可读。换未知 Kind 或坏 DTO 分别核对 unknown_kind 与 malformed。使隔离端遇同一来源同一回执不同原帧，期望只保留首份、第二次 Retry(5)。释放第一条作用域时抛异常不允许 Ack。

- MSG17 驱动 QueueConsumer 输入 Bin=0、7、坏长度、7。第 1 条过滤并 Ack，第 2 条发布 1 次后 Ack，第 3 条隔离确认后 Ack，第 4 条通知故障 Retry(5)。验证拒绝来源不会先执行谓词，取消后不访问剩余项。将第 2 条原帧换回执重投，非持久计数增至 2，另跑 REL17 对照。

### MSG19 · 同队列滚动升级

1. M1 在 `tests/Kx.Messaging.Tests/MessageRolloutTests.cs` 手列 `stock.out → stock`，Kind=bin.counted，required 含 2、1、2 及另一目标的 3。M2 在主包 MessageTable.cs 收尾时冻结输入输出行，MessageRollout.cs 先校验全表再比较。手写与生成结果逐行一致，构造处理器、读写 codec、提交次数均为 0。调换顺序、版本 10 与 2、重复 required、缺目标均覆盖。
2. M3 用 v1 接收器、双读接收器、只读 v2 接收器逐一检查，缺项依次为 `stock/bin.counted/2`、空、`stock/bin.counted/1`。另一个源有 v2 不得填补 stock。重复注册 stock/v1 仍报 KXMESSAGING001。负控去掉版本比较，第一组必须检出漏报。
3. M4 回放原 v1、v2 帧各一次，切回 v1 写端再读旧帧一次。预期三个逐条 Ack。冻结一条历史待重放 v1，尝试仅启用 v2 读者须失败，原双读实例继续服务。清完历史、撤销可回退 v1 写端并提供保留期已过证明，再以仅 v2 的 required 重跑，缺项为空。

## M4 发布验收

- MSG21 在主包独立发布后复读固定帧，云桥另发消费者验证逐项结果。F16 合装已发布的 REL25 和实库，使用真实队列重放每次投递及死信记录。缺 1 时不出现 2 的业务写，补回原帧后仅见 1/2/3，按原 receipt 再送也无重复提交。保留旧版本输入，撤掉维护权限后禁止补投。E17 由消息所有者提供原封套及各自 Ack 证据，业务确认取收件账本。F40 的 execution.start 沿用原 01 正文，只复用本例的原帧重投与业务查证，不加 SequencedBody。没有真实来源、死信和重启记录时不标记云端已验。
- 本机在下表锁定的 Temporal Server 用 Go 1.27.4 跑 `go test -count=1 ./service/worker/dlq -run 'TestModule/merge_add_tasks_non-retryable_error$'`，单次 AddTasks 失败且不可重试的断言通过。Python 3.15.3 使用 `struct.pack(">BBcqIB",1,1,b"x",2,1,255)` 拼正文，再接上述固定头与 u32 长度 16 得到 42 字节；仅改变末字节比较不等。此为编码和上游错误分类对照，不能替 Kx 队列发布验收。

独立恢复两份包，纯 Messaging 消费者不得引用 Cloudflare、数据库或生成器程序集。手写与生成分发重放同一帧。当前 NetWasm（N）独立发布，比较 1/10/100 条每条 256 字节的手写直连对照、编码分配峰值、每批提交次数、每秒消息数和失败批 p99。门槛为每批 1 次提交，最多 1 个在处理条目，结束无挂起作用域，未使用的 codec 不进入最小 Worker。

- MSG18 由 E13 用 `dotnet kx test-slice worker` 编译 `tests/worker/Slice.csproj`，只替换外层宿主、时钟和 ID。通过 App.StartAsync、host.OpenScope、App.Counts(scope) 完成一次收发。生产 explain 仅对照绑定来源和依赖。输入键从冻结后的测试登记轨迹核对，过滤和隔离计数从本次测试执行核对，三处均不得包含消息原文。另用 Stock 在接收时发布本地事件，无显式导出 Stock 也能编译，接收域和订阅域各构造一次，两个域均完成释放。单独裁剪本地事件例，产物没有云和数据库程序集。

## 文档校验

在 Plan 仓运行 `python3 eng/ci/schedule.py --module messaging` 查阅模块依赖与派发状态。产品测试按阶段保留用例 ID、宿主、上游快照、输入、期望、实际、计数与失败原始证据。文档检查不能替代宿主验收。

### MSG13 构造、原始字节与绑定边界

在 `MessageTableTests.cs` 以同一 codec C 绑定两个版本及一个输出，处理器 H 由 slot 解析。编译 `MessageTable.Create(b => { b.Reason("reliability.conflict"); Kx.Generated.MessageDispatch.Bind(b,c,s => s.Get(slot)); })`，颠倒特性次序，仍只传一次 C、一次 H 工厂。手写表对照。让 codec 篡改收到的解码缓冲、调用方改写原数组、业务改写 Original 副本，后续两次读取均等于首帧。

在 `MessageBusTests.cs` 绑定 (25,2,49)，25 字节一帧通过，两帧合计 50 被拒。26 字节单帧、3 帧、未绑定目标都零提交。`QueueConsumerTests.cs` 启动上限 4 失败，17 时 Retry(17) 保留、18 变 5。未登记的 Quarantine 码零落库且 Retry(5)，登记的 reliability.conflict 持久化确认后 Ack。

## 上游行为与实施映射

Temporal Server 固定在 `3d5633b060526deb3c357ed5158a7518b1004c45`，[MIT 许可](https://github.com/temporalio/temporal/blob/3d5633b060526deb3c357ed5158a7518b1004c45/LICENSE#L1-L23) 列明 Temporal 和 Uber 的版权及副本声明要求。仅对照行为与测试，不引入服务端、SDK 或 Go 依赖。

唯一主参照为 Spring Framework 的 Spring Messaging，稳定版 7.1.1，研究锁定 main `6774ccd8e29d35898ef2fa47073e86ade0fc0501` 的 [MessageBuilder.java · build](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-messaging/src/main/java/org/springframework/messaging/support/MessageBuilder.java#L141) 和 [MessageBuilderTests.java · createIdRegenerated](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-messaging/src/test/java/org/springframework/messaging/support/MessageBuilderTests.java#L114)。采用消息头不可覆盖和显式目标转换，重投时保留原始逻辑 ID。workerd 的代码与测试仅用于核对宿主提交、交付和确认边界，不决定可移植层的 API。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [MessageHeaders.java · getId](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-messaging/src/main/java/org/springframework/messaging/MessageHeaders.java#L174) | [MessageBuilderTests.java · idHeaderValueReadOnly](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-messaging/src/test/java/org/springframework/messaging/support/MessageBuilderTests.java#L66) | `Frame.cs` 固定逻辑 ID、版本、时间与正文长度。ReceiptId 独立于帧。 | MSG01 正例 25 字节逐位一致，截断与尾随数据均 0 次处理。 |
| 2 | [DefaultMessageHandlerMethodFactory.java · createInvocableHandlerMethod](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-messaging/src/main/java/org/springframework/messaging/handler/annotation/support/DefaultMessageHandlerMethodFactory.java#L138) | [DefaultMessageHandlerMethodFactoryTests.java · customMessageConverterFailure](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-messaging/src/test/java/org/springframework/messaging/handler/annotation/support/DefaultMessageHandlerMethodFactoryTests.java#L77) | `MessageDispatch` 改用源码生成的三元组分发表，`ManualDispatch.cs` 保持同一 codec 约束，禁反射。 | MSG02 重复登记和类型错分别触发两个诊断，MSG09 错误版本只隔离一次。 |
| 3 | [AbstractMessageSendingTemplate.java · convertAndSend](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-messaging/src/main/java/org/springframework/messaging/core/AbstractMessageSendingTemplate.java#L101) | [MessageSendingTemplateTests.java · convertAndSendNoMatchingConverter](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-messaging/src/test/java/org/springframework/messaging/core/MessageSendingTemplateTests.java#L161) | `MessageBus.SendBatchAsync` 把逐条转换改为整批预演，冻结底层切片，在首个提交前统一拒绝。 | MSG03 最后一条非法时整批 0 次提交，两个边界帧只提交 1 次。 |
| 4 | [queue.c++ · sendBatch](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/queue.c%2B%2B#L341) | [queue-error-codes-test.js · test](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/tests/queue-error-codes-test.js#L79) | `QueueBus.cs` 对有无错误头均只依据可证明的提交状态生成回执，不从 HTTP 状态猜测是否发送。 | MSG04 断线返回 SubmittedUnknown，零自动重投。 |
| 5 | [queue.c++ · retry](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/queue.c%2B%2B#L480) | [queue-test.js · queue](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/tests/queue-test.js#L80) | `QueueConsumer.RunAsync` 采用逐条延时决定，舍弃示例的批量 Ack，防止后续异常改写既有决定。 | MSG05 A/B/C/D 的结果为 Ack、Retry(5)、Ack、Retry(17)，MSG07 确认异常不二次决定。 |
| 6 | [queue.c++ · ack](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/queue.c%2B%2B#L505) | [queue-test.js · test](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/tests/queue-test.js#L109) | `QueueConsumer.cs` 在确认前增加隔离持久化与来源去重，接收方效果由 Inbox 保证。 | MSG06 与 MSG10 同源丢回执只保存一份，F16 重开后仅一条 A 的业务效果。 |
| 7 | [queue.c++ · QueueEvent](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/queue.c%2B%2B#L528) | [queue-metadata-test.js · queue](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/tests/queue-metadata-test.js#L8) | `QueueConsumer.cs` 把队列指标与确认状态分离，死信回放由原帧和来源重新判定。 | MSG08 缺指标与正常路径决定相同，死信记录能按 ID 对回原消息。 |
| 8 | [ApplicationListenerMethodAdapter.java · processEvent](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-context/src/main/java/org/springframework/context/event/ApplicationListenerMethodAdapter.java#L256) | [AnnotationDrivenEventListenerTests.java · conditionDoesNotMatch](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-context/src/test/java/org/springframework/context/event/AnnotationDrivenEventListenerTests.java#L588) | MessageDispatch 用静态谓词控制单个调用，队列过滤项显式确认。 | MSG17 未命中 0 次业务调用，已确认 1 次。 |
| 9 | [ApplicationListenerMethodAdapter.java · resolveOrder](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-context/src/main/java/org/springframework/context/event/ApplicationListenerMethodAdapter.java#L142) | [AnnotationDrivenEventListenerTests.java · orderedListeners](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-context/src/test/java/org/springframework/context/event/AnnotationDrivenEventListenerTests.java#L613) | LocalEvents 在作用域内依序等待，显式比较同序签名。 | MSG16 A 完成前 B 调用次数为 0。 |
| 10 | [JmsListenerEndpointRegistry.getListenerContainerIds](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-jms/src/main/java/org/springframework/jms/config/JmsListenerEndpointRegistry.java#L87-L105) | [createWithDuplicateEndpointId](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-jms/src/test/java/org/springframework/jms/config/JmsListenerEndpointRegistryTests.java#L41-L47) | 沿用 Spring JMS 的唯一登记和可枚举端点，Kx 按静态线路和版本审查升级。 | MSG19 旧读者拒绝新发送版本，双读才放行。 |
| 11 | [mergeTasks](https://github.com/temporalio/temporal/blob/3d5633b060526deb3c357ed5158a7518b1004c45/service/worker/dlq/workflow.go#L308-L338) | [merge_add_tasks_non-retryable_error](https://github.com/temporalio/temporal/blob/3d5633b060526deb3c357ed5158a7518b1004c45/service/worker/dlq/workflow_test.go#L268-L310) | 保留原始死信，重入队失败后不能默认结案或更换键。 | MSG21 重投失败保留原件。 |
| 12 | [priTaskReader 连续推进](https://github.com/temporalio/temporal/blob/3d5633b060526deb3c357ed5158a7518b1004c45/service/matching/pri_task_reader.go#L483-L511) | [TestCompleteTask_OutOfOrder](https://github.com/temporalio/temporal/blob/3d5633b060526deb3c357ed5158a7518b1004c45/service/matching/backlog_manager_test.go#L706-L735) | 消息层保留原号到达顺序，连续前缀的持久推进归收件端。 | MSG21 重放原 1 后重核业务进度。 |

第 1 步先冻结帧，2/3 并行，4 接 3，5 接 2，6 与 7 再用同一真实绑定复核。回退时若宿主结果不匹配，停用该绑定，不降级为自动确认；恢复双读消费者后才切回既有发布版本，保留隔离库与 Inbox 的原始键。
