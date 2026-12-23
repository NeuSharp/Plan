# Streaming · 独立交付步骤

归属 `src/Kx.Streaming/` 与 `tests/Kx.Streaming.Tests/`，MSTest。只要求 Core 公共契约。以下均为待执行断言。协议层的 SSE 与 Hub 用例由各自模块维护。

## M1 合同与负例

1. `StreamEvent.cs`、`IRecoverableStream.cs`、`IStreamSink.cs`、`StreamPump.cs` 锁定 Design 同名公开面，只冻结签名与手工预期，无 Core 产物也能完成。M2 起使用真实 Core 编译 net10.0 和 net11.0 的无生成器调用者，禁止在测试项目另造 Core 同名类型。
2. `Fixtures/ScriptedSource.cs` 用可手动放行的异步边界记录 Get、Move、Current、Dispose、并发峰值。另建 RecordingSink、FakeClock、ReplayLog，只通过显式信号推进。编写 `ContractTests.cs`，断言空流写 0，序号 [1,2] 写 2，[0] 写 0 后失败，[1,1]、[1,3] 写 1 后失败。内部状态预置 MaxValue−1 验证最后一项可写，下一项报 streaming.sequence。
3. 参数化 Kind 长度 1/64/65、首字大写、换行和句点，Cursor 空串/null/1/512/513/含 CR、混用 null 与值、相邻重复值。越界项不得进入 sink，分别核对 streaming.kind 和 streaming.cursor。

## M2 拉取与资源所有权

* `GuardedEnumerator.cs` 先实现未开始、读取中、有值、收尾、关闭五态，再实现 `StreamPump.CopyAsync`。针对 `BackpressureTests.cs`，输入同步完成与异步完成交替的 10000 项，在第 2 项写入挂起时检查 Move=2、Write=2、并发写=1，放行后 Move=10001、Write=10000、Dispose=1。栈深保持有界。对应 [PublisherVerification](https://github.com/reactive-streams/reactive-streams-jvm/blob/a625d3aba756e9842ad1291a5b73f5db280b6168/tck/src/main/java/org/reactivestreams/tck/PublisherVerification.java) spec101、103、105、303 的拉取特化。spec309 的负需求量没有对应 API。
* `LifecycleTests.cs` 验证首次读取前取消 Get=0。分别挂起 Move 与 Write，触发父取消、枚举器取消、时钟等于 deadline、取消与 deadline 同时到达。枚举器取消单测直接枚举 Guard，写入中取消测 CopyAsync 的父 token。挂起 I/O 响应 token 后退出，预算路径先显式放行 I/O 再断言，取消优先于预算。重复取消、break、结束后再 Move、重复 Dispose 都无额外写入或释放，重入 Move / Dispose 报 streaming.busy。对应 spec107、307、312。
* `FaultTests.cs` 将异常逐点注入 Get、Move、Current、Write 和 Dispose。写第 3 项失败且 Dispose 也失败时主异常保持原始写错误，前两项不回放。仅清理失败不得报告成功。检查失败后 lease 的取消注册全部释放。

## M3 恢复与故障集成

`ReplayTests.cs` 通过契约双桩验证，真实存储运行由持久源对应模块重复执行。持久记录 41..45，c42 已确认。恢复时先捕获 H=44，再追加 45，故意丢掉一次唤醒。期待收到 43..45，Sequence=1..3。写出 44 后、确认前崩溃，再从 c43 读到 44、45。改变租户、主体、过滤条件、订阅 ID，均拒绝旧游标。移除保留窗口内所需记录应得到 streaming.expired。普通实时源带游标在订阅前失败。取消订阅后作业仍可完成。

`AdapterPressureTests.cs` 用不可暂停回调双桩填满 16 × 4096 字节，追加 1 字节立即断开并报 streaming.overflow。另测单项 65537 和 17 × 1 字节，覆盖两个上界。检查残留缓冲为零。以上测试禁止增加对宿主、持久化或 HTTP 包的引用。

M3 本地只验通用生命周期。F15 OneRead 联合项目另引 AI，按 AI-02 实现 `Kx.AI.IModelClient` 记录器，CompleteAsync 调用即失败。构造 `new Request("one",new Model("test","m",4096,true,false,false,false),[new Message(ChatRole.User,[new Part(PartKind.Text,"x")])],[],32)`。经接口调用一次 `IAsyncEnumerable<StreamEvent<Update>> source = client.StreamAsync(request,parent);`，捕获 Request 与 parent，首项为 `new StreamEvent<Update>(1,"ai.text",new Update(0,new Part(PartKind.Text,"x")))`。普通脚本绕过接口即使计数相同也拒绝。直接 `StreamPump.Guard(source,clock,parent).GetAsyncEnumerator(otherToken)` 并显式逐项 await 写入。用两个独立可取消源，挂起第二次 Move，在同一屏障取消两个 token 后放行。仅一次取消出口，Move=2、Write=1、源 Dispose=1，Guard 内部 lease 释放调用=1。F11 和 F26 在各自拥有模块复用缓冲与取消轨迹。

## M4 发布验收

以单独 nupkg 驱动三类源（编译器异步迭代器、显式枚举器、抛错枚举器），托管、NativeAOT、NetWasm/workerd分别复跑 M2，记录取消至释放、每项分配、峰值在途数、10000 项耗时与 gzip 增量。手写逐项 await 为同数据对照。提交工具链、实际 DLL、轨迹、发布摘要与失败分类，未通过的目标不声明支持。对比 1000 与 100000 项的保留缓冲，计数峰值均为 1；不可暂停双桩按 M3 单列。向 Http、Rpc、执行与模型消费者发布序号和游标向量，不引入反向依赖。

在 Plan 用 `python3 eng/ci/schedule.py --module streaming` 查看调度依赖。

### S-Bytes · 重放与容量对照

以下 Python 3.11+ 输入演示上次已确认 42，写出 43 和 44，仅确认到 43 后断线。重开后 44 需要再次交付，订阅序号从 1 开始。预期 stdout 为 `[43, 44, 44, 45] 65536`。

```python
history = [(n, f'c{n}') for n in range(41, 46)]
first = list(enumerate(history[2:4], 1))
resumed = list(enumerate(history[3:], 1))
assert first == [(1, (43, 'c43')), (2, (44, 'c44'))]
assert resumed == [(1, (44, 'c44')), (2, (45, 'c45'))]
writes = [n for _, (n, _) in first + resumed]
assert writes == [43, 44, 44, 45]
sizes = [len(('月' * 1365 + 'x').encode('utf-8'))] * 16
assert len(sizes) == 16 and sum(sizes) == 65536
assert sum(sizes + [1]) > 65536
print(writes, sum(sizes))
```

| 注入点 | 预期调用轨迹与持久位置 |
| --- | --- |
| S-Encode（F12）在 RecordingSink.WriteAsync 内编码 43 抛指定异常 | CopyAsync 保留原错，Move=1、WriteAsync 进入=1、内存宿主提交=0、写成功返回=0、源 Dispose=1。确认仍在 c42，恢复首项 (1,43) |
| 44 在宿主接受后断线，完成状态未知 | 不自动重发，位置为 c43，重开时容许 44 重复，重放仍用 c44。令 45 与 44 的值相同但游标 c45，业务应各应用一次。负控改为重放 44 发新游标，源验收须因换号失败 |
| 已确认 c44，随后清理失败 | 失败可见且确认不倒退，重开第一项为 Sequence=1、持久编号 45 |
| 事件 44 追随 43 却再次携带 c43 | 只写第一项，第二项 streaming.cursor。无游标源从第 2 项开始出现 c44 同样拒绝 |
| S-Pressure（F15）宿主专用循环，16 个 4096 字节块，第一个写仍挂起 | 峰值含挂起项为 65536，下一字节不得入队。挂起项结算后释放全部对象，无后续 Move |
| 同时触发父取消与独立枚举取消，再注入清理失败 | 仅一次取消出口，清理错误只记诊断，lease 已解除注册，禁止执行第二遍释放 |

### S-Ownership · 按实际调用顺序验证

* S-Cancel（M2，F15）父 token 有效，now=deadline=100，独立枚举 token 预取消，首次 Move 抛携该 token 的 OperationCanceledException；只去掉枚举取消则得 core.deadline_exceeded。两组底层 Get 和 lease 创建均为 0。
* OneRead 在 Streaming 内部只经 `ReleaseLease(KxContextLease lease)` 释放 Guard 的 lease。每次调用先通知本枚举器的测试观察器，再由 finally 调真实 Dispose。组合测试借助测试程序集的内部访问注入，公开面不变。分别核对源先释放、释放调用数和释放后读取 lease.Context 抛 ObjectDisposedException。负控在同一关闭分支连续调用此入口两次，虽活跃数归零，观察值 2 必须使断言失败。
* M2 在 LifecycleTests 中先 Get 后立刻 Dispose，源 Get、网络打开、取消注册均为 0，第二次 Get 抛 streaming.consumed。另用 getter 读取两次就抛的源，连读 Guard.Current 两次得同一条事件且 getter 次数为 1。令 getter 在返回时取消，外层 Move 抛取消、无 Current、源 Dispose=1、lease 活跃数=0。
* M3 在 ReplayTests 先读 H=44，登记前插入 45，复读即交付。再在登记后插入 47 并丢弃通知，46 被谓词过滤，推进脚本时钟 999 ms 无项，1000 ms 交付 47，Sequence 仍连续。下轮等待时取消，等待者和读事务均为 0。篡改租户且位置已过期仍得 streaming.cursor，正确归属已裁剪位置才得 streaming.expired。
* M3 在 AdapterPressureTests 实现共享终止状态、直接枚举 Guard 的宿主循环双桩，不用 CopyAsync。固定在途一项 4096 字节与 15 个等大待发项。第 17 个回调送 1 字节，不得复制，退订同步回调第 18 项也不入队。先释放 15 个未发缓冲，池归还即覆写。放行首写成功至 Dispose 前重读 Current 仍是原 4096 字节，额度仍占一项，Dispose 才释放最后一个，Move=1、Write=1、streaming.overflow 一次、退订一次、无尾部成功信号。去掉第 17 项并发送正常完成，必须先交付 16 项，第 17 次 Move 返回 false。

### S-Orders · 无预取的业务序列

1. M1 在 `tests/Kx.Streaming.Tests/EventProjectionTests.cs` 将订单仓库实现为带计数器的 IAsyncEnumerable。M2 在 StreamPump.Events 实现投影。调用、领取枚举器、未 Move 就 Dispose 均要求源 Get=0，二次领取拒绝。正常两项 Move=3、Current=2、Dispose=1，输出序号 1、2，空源首读为 false。用测试内部计数边界注入 long.MaxValue，不给发布 API 添加起始序号。
2. M3 先在本地按下列字节核对投影，F12、F14 的 web 切片分别走 HTTP 与 Hub 引用同一订单流，独立订阅。以 [J-Orders](serialization.md) 的 63 字节正文 D 原样代入 `event: item\ndata: {"sequence":"1","value":D}\n\n`，及 `{"type":2,"invocationId":"7","item":{"sequence":"1","kind":"item","value":D,"cursor":null}}` 加 RS。SDK 11.0.101 的 Encoding.UTF8.GetByteCount 分别实测 108、154，第二个限额计 153。LF 为单字节，未含 SSE 尾帧。该实验只验证字节构造。
3. 挂住首写要求源 Move=1，转换成缓冲数组的负例会多一次 Move。解除后在第二次读取时断开，等待取消，零第三次读取、源及 scope 各释放一次。普通流传游标报 streaming.unsupported，切换 ReadAfter 后按 S-Bytes 重放并复验身份漂移。F12、F15 联合时复跑实际组合，既有 StreamEvent 源不能出现第二层 value，未通过回退为原显式事件源。

### S-Product 有界预览与内存归属

1. M1 在 `tests/Kx.Streaming.Tests/CollectBytesTests.cs` 构造复用同一四字节数组的异步源，先后返回中间两字节 [1,2]、[3,4]，第三次 Move 返回 false，释放时覆写全数组。maxBytes=4 必须得到 [1,2,3,4]，源枚举 1 次、Move 3 次、Dispose 1 次。负例暂存 Memory 再拼接必须检出覆写。
2. M2 在 `src/Kx.Streaming/StreamPump.CollectBytes.cs` 接 Events 和 Guard，不另建每项取消链。maxBytes=3 在第二项失败，第三次 Move 不发生。恰满后再给一字节、4097 个空片都报 streaming.overflow。maxBytes=0 与 4096 个空片正常返回空数组。-1、1048577 在源打开前拒绝。加上源读失败且释放失败、仅释放失败、首片后取消三组，均无可观察的成功前缀。
3. M3 用本地小型回执预览，E16 再接 web 切片，分别以同步完成和挂起后完成的 Move 跑同一组，确认最多一个 Move 在途。M4 在托管和 N 归档有效数组容量峰值与片数。1 MiB 以内相同总字节拆成 1、64、4096 片，容量上界与片数无关。原长流基准的预读与缓冲数保持不变。

### S-Isolation · 无协议消费与外部确认

1. M1 在 `tests/Kx.Streaming.Tests/IsolationTests.cs` 先冻结调用清单，M2 开始编译仅 BCL 的异步序列，不见 StreamEvent。再加 Streaming，使用脚本时钟和内存 sink 传递 sequence 1、2，游标 c1、c2。断言只还原 Streaming 和 Core。不得要求网络、日志、存储或生成器初始化。
2. M2 sink 完成第一项并由应用确认 c1。第二项进入写操作后挂起，先取消再释放阻塞，重复取消无副作用。断言第三次 Move 为 0，枚举器和链接释放各 1 次，最后确认仍为 c1。以 c1 新建订阅，从 c2 继续。改为取到第二项即越权确认，使期望失败。按上游 PublisherVerification 的重复取消与需求量用例复验。
3. M3 在本地调用方分别采用 CopyAsync、Guard 后手动消费、外层传输编码三种路径，逐次记录源领取、令牌、首次拉取、终态和确认人。源再加一个只允许单次领取的探针，任一重复枚举都失败。HTTP、Hub 的实际帧留给各自组合门，纯流套件不加载传输。
4. M4 单独还原和发布后复验。SDK 11.0.101 下本地空壳包实测闭包为 Streaming、Core，引用 Http 类型失败。真实 nupkg 再核对公开签名、程序集引用和发布目录，新增网络、序列化或持久化包时阻止升级。

## 上游行为与实施映射

主参照为 Reactive Streams JVM，锁定提交 `a625d3aba756e9842ad1291a5b73f5db280b6168` 的 [AsyncIterablePublisher 源码](https://github.com/reactive-streams/reactive-streams-jvm/blob/a625d3aba756e9842ad1291a5b73f5db280b6168/examples/src/main/java/org/reactivestreams/example/unicast/AsyncIterablePublisher.java) 和 [PublisherVerification 测试](https://github.com/reactive-streams/reactive-streams-jvm/blob/a625d3aba756e9842ad1291a5b73f5db280b6168/tck/src/main/java/org/reactivestreams/tck/PublisherVerification.java)。以下 do 系列方法属于内部 SubscriptionImpl，测试名是该验证类的方法。采用需求量、顺序和终止语义，将 Executor 和 request(n) 转为 C# 枚举器逐项拉取。持久游标与字节上限采用 Kx 专用断言，不能从 JVM 测试合格推导恢复性。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [AsyncIterablePublisher.subscribe](https://github.com/reactive-streams/reactive-streams-jvm/blob/a625d3aba756e9842ad1291a5b73f5db280b6168/examples/src/main/java/org/reactivestreams/example/unicast/AsyncIterablePublisher.java#L45)、[SubscriptionImpl.doSubscribe](https://github.com/reactive-streams/reactive-streams-jvm/blob/a625d3aba756e9842ad1291a5b73f5db280b6168/examples/src/main/java/org/reactivestreams/example/unicast/AsyncIterablePublisher.java#L107) | [optional_spec105_emptyStreamMustTerminateBySignallingOnComplete](https://github.com/reactive-streams/reactive-streams-jvm/blob/a625d3aba756e9842ad1291a5b73f5db280b6168/tck/src/main/java/org/reactivestreams/tck/PublisherVerification.java#L404) | StreamPump.Guard 延迟到首次 Move 才打开源，一次 Guard 仅允许一次枚举。StreamEvent.cs 在此基础上增加连续序号与游标模式 | ContractTests.cs 空源写 0，序号 1、3 只写 1 项后报 streaming.sequence |
| 2 | [SubscriptionImpl.doRequest](https://github.com/reactive-streams/reactive-streams-jvm/blob/a625d3aba756e9842ad1291a5b73f5db280b6168/examples/src/main/java/org/reactivestreams/example/unicast/AsyncIterablePublisher.java#L86)、[doSend](https://github.com/reactive-streams/reactive-streams-jvm/blob/a625d3aba756e9842ad1291a5b73f5db280b6168/examples/src/main/java/org/reactivestreams/example/unicast/AsyncIterablePublisher.java#L150) | [required_spec101_subscriptionRequestMustResultInTheCorrectNumberOfProducedElements](https://github.com/reactive-streams/reactive-streams-jvm/blob/a625d3aba756e9842ad1291a5b73f5db280b6168/tck/src/main/java/org/reactivestreams/tck/PublisherVerification.java#L203) | StreamPump.CopyAsync 将写入成功视为下一次请求的许可，单项在途，禁用预取批次 | BackpressureTests.cs 第 2 项阻塞时 Move=2、Write=2，释放后 Move=10001 |
| 3 | [SubscriptionImpl.run](https://github.com/reactive-streams/reactive-streams-jvm/blob/a625d3aba756e9842ad1291a5b73f5db280b6168/examples/src/main/java/org/reactivestreams/example/unicast/AsyncIterablePublisher.java#L200)、[tryScheduleToExecute](https://github.com/reactive-streams/reactive-streams-jvm/blob/a625d3aba756e9842ad1291a5b73f5db280b6168/examples/src/main/java/org/reactivestreams/example/unicast/AsyncIterablePublisher.java#L226) | [stochastic_spec103_mustSignalOnMethodsSequentially](https://github.com/reactive-streams/reactive-streams-jvm/blob/a625d3aba756e9842ad1291a5b73f5db280b6168/tck/src/main/java/org/reactivestreams/tck/PublisherVerification.java#L244)、[required_spec303_mustNotAllowUnboundedRecursion](https://github.com/reactive-streams/reactive-streams-jvm/blob/a625d3aba756e9842ad1291a5b73f5db280b6168/tck/src/main/java/org/reactivestreams/tck/PublisherVerification.java#L742) | GuardedEnumerator.cs 用状态检查拒绝重入，串行 await 取代线程池调度，按确定性阻塞点复现竞争 | LifecycleTests.cs 重入报 streaming.busy，BackpressureTests.cs 并发写峰值=1 |
| 4 | [SubscriptionImpl.doCancel](https://github.com/reactive-streams/reactive-streams-jvm/blob/a625d3aba756e9842ad1291a5b73f5db280b6168/examples/src/main/java/org/reactivestreams/example/unicast/AsyncIterablePublisher.java#L100)、[doSend](https://github.com/reactive-streams/reactive-streams-jvm/blob/a625d3aba756e9842ad1291a5b73f5db280b6168/examples/src/main/java/org/reactivestreams/example/unicast/AsyncIterablePublisher.java#L150) | [required_spec307_afterSubscriptionIsCancelledAdditionalCancelationsMustBeNops](https://github.com/reactive-streams/reactive-streams-jvm/blob/a625d3aba756e9842ad1291a5b73f5db280b6168/tck/src/main/java/org/reactivestreams/tck/PublisherVerification.java#L869)、[required_spec312_cancelMustMakeThePublisherToEventuallyStopSignaling](https://github.com/reactive-streams/reactive-streams-jvm/blob/a625d3aba756e9842ad1291a5b73f5db280b6168/tck/src/main/java/org/reactivestreams/tck/PublisherVerification.java#L928) | GuardedEnumerator.cs 持有父令牌和枚举器令牌的 lease，收尾时先释放源再释放 lease | F15、S-Cancel 同时取消后无第 3 次读取，源与 lease 各释放 1 次 |
| 5 | [SubscriptionImpl.terminateDueTo](https://github.com/reactive-streams/reactive-streams-jvm/blob/a625d3aba756e9842ad1291a5b73f5db280b6168/examples/src/main/java/org/reactivestreams/example/unicast/AsyncIterablePublisher.java#L184)、[doSend](https://github.com/reactive-streams/reactive-streams-jvm/blob/a625d3aba756e9842ad1291a5b73f5db280b6168/examples/src/main/java/org/reactivestreams/example/unicast/AsyncIterablePublisher.java#L150) | [optional_spec104_mustSignalOnErrorWhenFails](https://github.com/reactive-streams/reactive-streams-jvm/blob/a625d3aba756e9842ad1291a5b73f5db280b6168/tck/src/main/java/org/reactivestreams/tck/PublisherVerification.java#L352)、[required_spec107_mustNotEmitFurtherSignalsOnceOnCompleteHasBeenSignalled](https://github.com/reactive-streams/reactive-streams-jvm/blob/a625d3aba756e9842ad1291a5b73f5db280b6168/tck/src/main/java/org/reactivestreams/tck/PublisherVerification.java#L422) | StreamPump.CopyAsync 以异常表达终止，主错误优先于 Dispose 错误，清理失败不能变成功 | FaultTests.cs 第 3 次写与 Dispose 同时失败时保留写错误，前两项不重放 |
| 6 | [SubscriptionImpl.signal](https://github.com/reactive-streams/reactive-streams-jvm/blob/a625d3aba756e9842ad1291a5b73f5db280b6168/examples/src/main/java/org/reactivestreams/example/unicast/AsyncIterablePublisher.java#L194)、[doCancel](https://github.com/reactive-streams/reactive-streams-jvm/blob/a625d3aba756e9842ad1291a5b73f5db280b6168/examples/src/main/java/org/reactivestreams/example/unicast/AsyncIterablePublisher.java#L100) | [required_spec313_cancelMustMakeThePublisherEventuallyDropAllReferencesToTheSubscriber](https://github.com/reactive-streams/reactive-streams-jvm/blob/a625d3aba756e9842ad1291a5b73f5db280b6168/tck/src/main/java/org/reactivestreams/tck/PublisherVerification.java#L990) | AdapterPressureTests.cs 以显式容量取代示例的无界信号队列，要求溢出停源且释放未交付值 | S-Pressure 的 16 × 4096 字节可容纳，再加 1 字节即 streaming.overflow，结算后残留 0 |
| 7 | [AsyncIterablePublisher.subscribe](https://github.com/reactive-streams/reactive-streams-jvm/blob/a625d3aba756e9842ad1291a5b73f5db280b6168/examples/src/main/java/org/reactivestreams/example/unicast/AsyncIterablePublisher.java#L45) | [optional_spec111_maySupportMultiSubscribe](https://github.com/reactive-streams/reactive-streams-jvm/blob/a625d3aba756e9842ad1291a5b73f5db280b6168/tck/src/main/java/org/reactivestreams/tck/PublisherVerification.java#L548) | IRecoverableStream.ReadAfter 每次重开独立枚举器，调用方提供已确认位置。上游多次订阅无持久性保证，ReplayTests.cs 另加断线与续读 | S-Bytes 写出顺序 43、44、44、45，重开序号从 1 开始。ReplayTests.cs 过期报 streaming.expired |
| 8 | [AsyncIterablePublisher.doSend](https://github.com/reactive-streams/reactive-streams-jvm/blob/a625d3aba756e9842ad1291a5b73f5db280b6168/examples/src/main/java/org/reactivestreams/example/unicast/AsyncIterablePublisher.java#L150-L175) | [PublisherVerification.required_spec101_subscriptionRequestMustResultInTheCorrectNumberOfProducedElements](https://github.com/reactive-streams/reactive-streams-jvm/blob/a625d3aba756e9842ad1291a5b73f5db280b6168/tck/src/main/java/org/reactivestreams/tck/PublisherVerification.java#L203-L225) | Events 保持一次 Move 一次需求，不照搬迭代器预探测 | S-Orders 首写阻塞时 Move=1 |
| 9 | [ServerSentEventHttpMessageWriter.write](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/main/java/org/springframework/http/codec/ServerSentEventHttpMessageWriter.java#L92-L129) | [ServerSentEventHttpMessageWriterTests.writePojo](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-web/src/test/java/org/springframework/http/codec/ServerSentEventHttpMessageWriterTests.java#L135-L150) | 从业务流逐项投影后交 SseWriter，Guard 只在出口建立 | S-Orders 108 字节首项与 Hub 还原出同一 DTO |
| 10 | [DataBufferUtils 的 LimitedDataBufferList](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-core/src/main/java/org/springframework/core/io/buffer/DataBufferUtils.java#L574-L586) | [DataBufferUtilsTests 的 joinWithLimitDoesNotOverRelease](https://github.com/spring-projects/spring-framework/blob/6774ccd8e29d35898ef2fa47073e86ade0fc0501/spring-core/src/test/java/org/springframework/core/io/buffer/DataBufferUtilsTests.java#L1332-L1347) | `CollectBytesAsync` 从借用片段受限收集，成功交付独占数组。 | S-Product 复用同一缓冲不改先前结果，超限即停并仅释放一次。 |

第 1 步冻结外部契约。第 2、3 步在同一记录双桩上并行开发，再按第 4、5 步组合取消和故障。第 6、7 步的双桩可自第 1 步后并行准备，最后运行 F15、E03、E05。若编译器迭代器失败，换同一接口的显式状态机重放全组；如恢复位置或授权检查回归，禁用该持久源并回退至上次通过的版本，只允许从原确认游标继续，不允许静默从头播放。

第 8 至 9 步在基础合同冻结后并行准备夹具，集成后复跑本页业务切片，任何权限、兼容或释放断言失败均阻止该入口发布。

第 10 步依赖 Guard 和 Events。内存上界、停止和清理各自独立失败。
