# Kx.Diagnostics · 实施与 TestSpec

对应锁定的 Design `docs/framework/diagnostics.md`。只等 Core 的公开上下文、时钟与 ID。Usage 另行推进。以下命令在 Plan 查阅依赖和跨模块验收，不运行产品。

```sh
python3 eng/ci/schedule.py --module diagnostics
```

## M1 · 公开面和传播语料

DG-12、DG-13、DG-14 在现有主包 Contracts.cs 锁定 LatencyRow、Latency.Summarize 和现有父子传播面，测试目录增加 BranchTests.cs、LatencyTests.cs、ExportPolicyTests.cs。M1 仅用声明桩与手排 Entry，不等待平台、权限、并行、限流、Usage 或商业包。

**DG-08 / DG-09 宿主入口** 主包固定 Observe.RunAsync，探针包固定 Availability、Probes、IReadinessCheck 和 Health。只依赖 Core。用应用夹具映射 Boot 状态、私有 HTTP 入口及授权，测试导出器不向网络发送。

在 `src/Kx.Diagnostics/Contracts.cs` 锁定接口，在 `tests/Kx.Diagnostics.Tests/Fixtures/` 放合成时钟、静态清单、假导出器和以下原始向量。建立 `tests/consumers/Kx.Diagnostics.cs` 只引主包。桥用独立 `src/Kx.Diagnostics.OpenTelemetry/`、同名 .Tests 测试目录及单包消费者。消费者借用同一 IClock 装配 Observation 和 `TelemetryExporter(meter,new OtlpEndpoint(transport),clock)`。冻结 IOtlpEndpoint、IOtlpTransport、OtlpReply、IOtlpBody，测试传输只回放原始状态、媒体类型和可分片正文。

* DG-01 输入 `00-0123456789abcdef0123456789abcdef-0000000000000001-03`，格式化后仅 flags 变为 01。全零 trace/span、大写、多个头、ff 版本、少一位、尾空格都拒绝。换用另一上下文 TraceId 不沿用原 Parent。采样 500 时尾部 7fff 采样、8000 不采样。父级未采样不得提升。采样 0 不产生 Span 或 Log，仍有 Count 和 Duration。
* DG-02 使用登记好的 32 个操作名，分别执行一次后重放第一个。预期 31 个常规组合，一个溢出组合，首项计数 2，合计 33。修改同一操作 Outcome 构成新组合，未知动态名称只记 other。未登记错误码被替换，未知日志不落库。

### DG-11 · 三种独立消费者

1. M1 在 `src/Kx.Diagnostics.Health/Contracts.cs`、`tests/Kx.Diagnostics.Health.Tests/`、`tests/consumers/Kx.Diagnostics.Health.cs` 冻结探针及内部报告，独立只引 Core。Kx.Diagnostics 不再编译 Probes.cs。两者按 Design 保留原命名空间。重放 [Spring Boot 探针组](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/module/spring-boot-health/src/main/java/org/springframework/boot/health/autoconfigure/actuate/endpoint/AvailabilityProbesHealthEndpointGroups.java#L61-L79) 与 [显式成员及默认成员测试](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/module/spring-boot-health/src/test/java/org/springframework/boot/health/autoconfigure/actuate/endpoint/AvailabilityProbesHealthEndpointGroupsTests.java#L70-L85)，Live 不调用任何依赖。
2. M2 探针独立执行 DG-09、DG-10。DG-01 至 DG-04、DG-08 及 DG-07 的队列和并发部分只用手写 exporter，DG-05 至 DG-07 的传输部分仅在 OpenTelemetry 工程运行。M3 第三个消费者加入该桥，需显式提供 transport，禁止自动发现或全局注册。
3. M3 用可控传输阻塞 exporter，独立探针仍能在预算内返回 Up。进入 Draining 时仍 Live=Up、Ready=Down，释放 exporter 并返回部分拒绝，Flush 仍按原批次 Unknown 计数。令检查器抛错时返回 Unknown，不额外创建 span 或调用 exporter。反向变异为 Live 调检查器或探针等待 Flush，分别以调用计数和屏障未到达检出。M4 检查引用、签名、裁剪与发布清单，单装探针时无法编译 IObservation，单装观测时无法编译 Probes，两份都不能访问 IOtlpTransport。

**2026-12-24 本地签名隔离。** 从 Design 抽取探针、观测与 OTLP 传输三个声明块，仅给方法签名补抛错体，Core 使用最小类型桩。SDK 11.0.101 的 Roslyn 和 net11.0 引用程序集按直接边分别编译通过。单装探针访问 IObservation、单装观测访问 Probes 均报 CS0234。实验只覆盖上述签名，无产品运行结论。

## M2 · 并行实现

* DG-12 用两个租户交错开启会话，父 [0,8]，子 [1,7]、[2,7]，断言相同 TraceId、独立子 SpanId、同一父 SpanId，实际墙钟分别 8、6、5。倒序释放不丢项，父耗时不能误报 11。换成未采样可信父仅保留六项指标，公共伪造父在宿主重建，混租户合批另起根。分别翻查入口、传输体和异常，业务键、工具参数与标记 canary 命中 0 次。
* DG-13 在 `src/Kx.Diagnostics/Latency.cs` 用整数上界逐项分桶。0、1、2、10、100、101、1000、1001 得 (2,2,1,2,1)、Samples=8、TotalMs=2215。分为两批再相加结果不变。单标签 Int64.MaxValue 和 1 得 null、(1,0,0,0,1)。空批零行，33 条、负值、伪 overflow 各自拒绝。只有 Count 的批不得生成耗时。以同一未知字符串作为两个名称都只回 other，变更原列表不能污染已返回行。
* DG-14 手写出口屏障，64 条分两批，第一批成功，第二批进入 exporter 前由宿主撤权，在 exporter 内复核并抛静态拒绝。外发一次，报告 Failed、Sent=32、Unknown=32，业务只运行一次。两批接收时刻 59999 和 60000 分窗。首次会话封存后不重试，下一会话选禁用。

DG-08 在本地消费项目用等价手写工厂，直接传空配置、仅 span、仅 exporter、二者齐备四组参数。前两种返回 DisabledObservation.Instance，NewId 和导出次数均为 0。仅有 exporter 时即使另有无键 IIdSource 也在 App.Telemetry(scope) 报 diagnostics.missing_ids，业务和导出次数为 0。齐备时验证指定源与导出器各被调用。M2 只用声明夹具，生成诊断和实际应用绑定在下文独立消费者验。

Observe.cs 跑 DG-08。两个嵌套操作 cart.ask 和 model.call，采样 1000，假时钟依次 1000、1001、1003、1005，无 Log。核对内层先结束，六项中两条 Duration 为 2、5，内层父 ID 指向外层。采样 0 只有四项指标，禁用后 ID 消费为 0。内层业务抛错且首批导出失败时原异常不变、业务只调用一次。提前 Flush 使活动调用落 unfinished 的变异必须失败。另让同一个 KxException(Error.Code=ai.rate_limited) 分别经两份全采样会话抛出，第一份登记该码，另一份为空。Span.Code 分别为原码和 diagnostics.redacted，指标均 null，异常对象和原码不变。

1. 在 `Propagation.cs`、`Observation.cs` 做 DG-01，显式传父句柄。以两租户交错 A1、B1、A2、B2 验证各自父链接，活动上下文不依赖调用线程。假时钟 103→100，Duration 保持 0；重复 End 再 Dispose 只发一组指标。超过第 64 个句柄返回空操作，非法 ID 不污染输出。
2. 独立写 `EntryBuffer.cs`、`FlushSession.cs`，做 DG-02、DG-03。先让单 span 发 254 条合法日志再 End，入队 256，丢弃最后一个 Duration，8 批各 32，报告 Sent=256、Dropped=1、Unknown=0。第二批抛错时 Sent=32、Unknown=32、Dropped=193。取消发生在第二批开始前改为 Sent=32、Unknown=0、Dropped=225；消费顺序与序号逐条比对。
3. 桥组先冻结下列验证输入，M3 再写 `TelemetryExporter.cs`、`OtlpWriter.cs`、`OtlpEndpoint.cs`。DG-05 用 MeterListener 读取单位和标签，重复构造测试不增加 per-request instrument。用独立 OTLP 接收器解析，核对 1001 毫秒编码为 1001000000 的字符串、父子 ID 一致、Error severityNumber=17。注入部分成功、HTTP 429、异常时当前批标 Unknown，禁止重放已投指标。

## M3 · 故障、竞态与跨模块

Probes.cs 跑 DG-09。Starting、Ready、Draining、Stopped、Failed 在空检查表时依次返回存活与就绪 HTTP 码 (200,503)、(200,200)、(200,503)、(503,503)、(503,503)。注入暂停检查，Ready 切 Draining 后放行，最终必须 503。独立情形推进 100ms 到截止，报告 unknown，后一检查调用 0 次。检查抛错不泄露文本，Live 永不调用检查。未启用映射不匹配路由，权限拒绝零次探测。模拟把模型纳入存活检测的实现必须失败。

* DG-04 让 Flush 与 End 由两个可控屏障分别先到。End 先到时得到真实结果，Flush 先到时得到一次 unfinished，绝无双重终止。两个 Flush 同时等待，验证一组导出、两个相同报告。流在首项断开时只记录一次取消，落后到达的回调不追加记录。
* 在 workerd 重建两个实例，验证未 Flush 的内存数据不被计为持久记录。模拟不支持 Metrics 的目标，主包与手写 exporter 仍独立运行，只有桥的支持位关闭。

### DG-06 · OTLP 逐字节对照

固定采样 1000、根操作 read，时间 1000 开始、1001 记事件 done、1002 结束。两行分别是向 /v1/traces 和 /v1/logs 发送的完整 UTF-8 请求体，无尾换行。

```jsonl
{"resourceSpans":[{"scopeSpans":[{"scope":{"name":"Kx.Diagnostics"},"spans":[{"traceId":"0123456789abcdef0123456789abcdef","spanId":"0000000000000001","name":"read","kind":1,"startTimeUnixNano":"1000000000","endTimeUnixNano":"1002000000","attributes":[{"key":"outcome","value":{"stringValue":"ok"}}],"status":{"code":0}}]}]}]}
{"resourceLogs":[{"scopeLogs":[{"scope":{"name":"Kx.Diagnostics"},"logRecords":[{"timeUnixNano":"1001000000","severityNumber":9,"body":{"stringValue":"done"},"attributes":[{"key":"outcome","value":{"stringValue":"ok"}}],"traceId":"0123456789abcdef0123456789abcdef","spanId":"0000000000000001"}]}]}]}
```

请求体分别为 326、299 字节。先观测 Meter 得 Count=1、Duration=2。两个响应均为 200 JSON `{}` 时，报告 Sent=4。若第二个返回 `{"partialSuccess":{"rejectedLogRecords":"1","errorMessage":"canary"}}`，整批报告 Sent=0、Unknown=4，计数器仍为 1，不补投，报告不含 canary。首个响应给 204 或畸形 JSON 时，日志请求次数为 0。旧实例等首个请求时启动新会话，验证其消息与旧快照隔离且不重发历史批次。

DG-06 另在 1003 启动 Flush，截止 1004。计数装饰器等待生产 OtlpEndpoint 对 trace 的 200 JSON `{}` 确认并释放响应后，在返回桥之前推进到 1004。要求日志 endpoint 调用数与传输调用数都为 0，总计 1 次 POST，Count=1、Duration=2，报告 (Expired,0,0,4)。在同一屏障同时取消清理令牌则为 (Cancelled,0,0,4)。重复 Flush 均不补投。用计数装饰器转发给生产 OtlpEndpoint，不能让装饰器代判成功。

### DG-07 · 丢弃、异常与确认的精确边界

* `ObservationTests.cs` 在同会话采样 1000，先建根 SpanId=1，再以其 Current 作父，ID 源第二次也给 1（均左补零至 16 位）。子 Current=null，记录日志后结束子、根。ID 源恰 2 次，队列含 1 个 Span、2 个 Count、2 个 Duration，无 Log，报告 (Sent,5,1,0)。将第二次改为抛异常，结果相同。独立未采样且 ID 合法的单根得到 (Sent,2,0,0)，禁用得到 (Sent,0,0,0)。
* `FlushSessionTests.cs` 先用另一主体 Flush 得 (Failed,0,0,0)，原会话仍可写。合法会话队列 33 项，无先前丢弃，批一进行中同时取消和到期且传输失败，结果 (Cancelled,0,1,32)。仅截止到达且首批已经成功，第二批不发，结果 (Expired,32,1,0)。完成后重复 Flush 报告相同，Start 不增加发送或丢弃。
* `OtlpEndpointTests.cs` 沿用 DG-06，只替换 IOtlpTransport。首个响应为 200 application/json，`partialSuccess.rejectedSpans` 依次取 0、"0"、"01"、-1、1.0、超 Int64 或重复两个值均为 0 的同名键。另测 204 空体、错误媒体类型、非法 UTF-8、截断 JSON、`{}` 加空格至 65536 和 65537 字节。前两个零及 65536 字节合法对象继续发日志，日志 200 `{}`，报告 (Sent,4,0,0)。其余只发 trace 一次，生产解析报 diagnostics.otlp_rejected，报告 (Failed,0,0,4)。逐字节和按每次最大可读长度分块均验证限读、各响应释放一次。绕过生产校验直接返回成功的变体必须使负例失败。
* `OtlpWriterTests.cs` 时间取 18446744073709，输出 "18446744073709000000"，再加 1 时不产生 trace 请求，绝不截断。

DG-07 共用同一 Meter、TelemetryExporter、OtlpEndpoint 与传输。A 以 30 条日志加 Span、Count、Duration 形成 33 项，阻塞首批的 trace 请求。B 单根三项可在 A 释放前完成，Sent=3。共享端峰值 2，每会话峰值 1，A 第二批在首批所有子请求确认前为零。放行后 A 的 Sent=33。把串行限制放在 exporter 实例上的变体会卡住 B，必须以有界屏障检出。

### DG-10 · 故障定位与单次探测

1. M1 在 `tests/Kx.Diagnostics.Health.Tests/ReadinessReportTests.cs` 冻结四个固定名称 cache、model、schema、store。故意倒序登记，按 Ordinal 读取。内部观察分别得到 Up、Unknown、Down、null，聚合 Down，HostReady=true，BudgetExpired=false，调用数 1、1、1、0。外部正文保持 `{"status":"down"}`，不得包含任一名称。以反射检查公开 DTO 仅在桌面测试执行，N 直接静态访问所有字段。
2. M2 在 `src/Kx.Diagnostics.Health/Probes.cs` 将 DG-09 的状态判断、停止检查、短路和检查循环合并成单个私有方法，以可空的有界收集器写入已运行项。预算 100 ms、起点 1000、model 结束时到 1100，预期检查为 Up、Unknown、null、null，聚合 Unknown。若此时宿主进入 Draining，改判 Down、HostReady=false。再使父取消同时发生，必须保持原取消且不交报告。
3. M3 用两个相同 trace 的独立探针交错检查，记录不同结果，先返回者的列表不能被后一轮修改。无权限时拒绝且调用数全零。以返回未定义枚举的桩和含哨兵的异常复验 Unknown 与日志脱敏。将内部调用错误接成先 ReadyAsync 再 InspectReadyAsync 作为负例，首项计数 2 即阻断。F21 关闭导出并再次运行，不得改变任何探针状态。

**2026-12-24 本地对照。** 在隔离的 net11.0 控制台项目使用 SDK 11.0.101，清空 NuGet 源，以 `dotnet build -p:UseAppHost=true -c Release` 构建，直接运行宿主三次，逐字节比较输出一致。将 model、schema、cache、store 按 Ordinal 排序，逐项写入直到 Down，只得到 cache=Up、model=Unknown、schema=Down。该实验只检验手写对照的区分能力，产品实现和 NetWasm 仍按本页验收。

### M3 后独立验证 F21

US-01 使用真实 Kx.Usage 存储，每次场景新建。以下 RecordingSink 只放在引用 Core 和 Usage 的联合夹具，业务仅注入该实例，计数发生在转发之前。

```csharp
using Kx.Core;
using Kx.Usage;

internal sealed class RecordingSink(IClock clock) : IUsageSink {
    internal MemoryUsageStore Store { get; } = new(2, clock);
    internal int Attempts { get; private set; }
    public Task<Receipt> RecordAsync(Observation value, KxContext context) {
        Attempts++;
        return Store.RecordAsync(value, context);
    }
}
```

* DG-04 / F21 在独立夹具中全采样一个根，业务开始时让 US-01 的新存储写一次 `new Kx.Usage.Observation(new Kx.Usage.Meter("p","a","s","global","request","count"),"e1",1000,1,Kx.Usage.Source.Measured)`，用 `await sink.RecordAsync(value, business)` 得 Inserted。收尾后另用有效独立上下文 `await foreach (var row in sink.Store.ReadAsync(value.Meter,new Kx.Usage.Period(0,2000),audit))` 查回与 value 相等的唯一行，另验 Attempts=1。双写变体即使第二次 Duplicate 仍以 Attempts=2 判失败。写入后取消业务令牌并抛出预先保存的 `new OperationCanceledException(canary, businessToken)`，在 catch 内显式 End(Cancelled, 未登记码)。把不同 canary 放入业务异常消息、动态 URL、租户、工具参数、未登记码与导出器异常。主例不调用 Log，队列为 Span、Count、Duration 三项。另起会话用 canary 作未知日志名，验证增加一次 Dropped。
* F21 首次 Flush 用同 TraceId、同已核验身份和独立清理令牌另建 KxContext，时钟 1002、清理截止 1004。屏障确认 exporter 已接到三项后才取消清理令牌，放行使其抛带 canary 的异常。等待 Flush 得 (Cancelled,0,0,3)，导出尝试一次，随后原样重抛业务取消。分别检查异常对象引用未变和 CancellationToken 等于 businessToken，所有导出字段和二次诊断无 canary，递归日志数 0。新会话改用已取消业务上下文 Flush，导出 0 次、(Cancelled,0,3,0)。该对照不能代替在途故障。采样 0、禁用观察、恢复全采样各用独立存储重跑，采样 0 的屏障改等两项指标，禁用时不等屏障且无导出，Usage 始终只发同一键一次。产品包不互相引用。

**DG-12 至 DG-14 组合。** M3 用真实 OTLP 桥和 BCL MeterListener，在一次清理中以 0、1000 两档采样重放相同业务。捕获的正常 Duration 分布相等，Span 数不同。将第二批 OTLP 置为部分拒绝，不得重复通知第一批或把异常详情写入 Meter。独立 M4 分别只装 Diagnostics、Health、OpenTelemetry 及各自直接引用，后两者不能替代主包声明。F21 实际装配，F22 再验证 US-15 的 CPU 归属在采样切换后不变。E25 核对商业终局，E26 用真实业务宿主核对拒绝、重投、恢复的跨度、物理行与终局，仅在具备导出授权时联验，撤权后切回禁用并按保留期限清理索引。

**2026-12-24 本地。** SDK 11.0.101 创建独立 net11.0 控制台，清空 NuGet 源，仅用 Compile Include 链入下表第 13 行同提交 HistogramExplicitBounds.cs，`dotnet run -c Release`。用 BCL 的 `Histogram<long>`、MeterListener 把上述 8 值经 operation 与 outcome 两标签送入 FindBucketIndex，实得 8、2215、2/2/1/2/1。对 0..9999 与独立整数上界逐个比较全等。把 1 的上界改成不含等号从桶 0 误入 1。只测该源码和本地监听器，未跑上游完整测试程序集、产品或跨网传输。对照的 OpenTelemetry .NET 仓库许可 Apache-2.0，仅借鉴行为，实验文件不进入分发。

## M4 · 证据与发布

DG-08 的生成应用独立于三个 PK 消费者。沿用 [Boot](boot.md) minimal 的 net11.0 控制台项目、锁定版本与隐式 using，显式引用 Kx.Core、Kx.Boot、Kx.Diagnostics、PrivateAssets=all 的 Kx.Generators 和 Kx.Analyzers。替换 Program.cs 如下。另将 Design 的第一个 C# 块原样放入 Telemetry.cs，前置 `using Kx.Core;`、`using Kx.Diagnostics;`、`namespace Kx.Generated;`。KxLife 和装配特性由单个生成器驱动提供。

```csharp
using Kx.Boot;
using Kx.Core;
using Kx.Diagnostics;
using Kx.Generated;

var context = new KxContext("11111111111111111111111111111111");
await using var host = await App.StartAsync(context);
await using var scope = host.OpenScope(context);
var telemetry = App.Telemetry(scope);
await Observe.RunAsync(telemetry, "cart.ask", null, context, _ => Task.FromResult(1));
await telemetry.FlushAsync(context);

namespace Kx.Generated {
    [KxApplication, KxComposition("default"), UseStarter(typeof(StandardStarter))]
    internal static partial class App {
#if SPAN
        [KxProvide("ids", KxLife.Scoped, Key = "span")]
        internal static IIdSource Ids() => new IdSource();
#endif
#if EXPORT
        [KxProvide("exporter", KxLife.Scoped)]
        internal static IExporter Exporter() => new Recorder();
#endif
    }
    internal sealed class IdSource : IIdSource {
        public string NewId() { Console.WriteLine("id"); return "0000000000000001"; }
    }
    internal sealed class Recorder : IExporter {
        public Task ExportAsync(IReadOnlyList<Entry> batch, KxContext context) {
            Console.WriteLine(batch.Count);
            return Task.CompletedTask;
        }
    }
}
```

独立构建无常量、SPAN、EXPORT、二者齐备四版。前两版无输出，第三版解析时 diagnostics.missing_ids，末版输出 id 和 3。负例将 BuildTelemetry 的 exporter 参数移至可选 ids 前并删除其 `= null`，空配置定位该参数 KXDI001。只删末项默认值会先报 CS1737，缺少生成特性也不算通过。F21 的 BT03 在两项齐备时另加无键 Singleton IClock 工厂返回固定 1000 的 LocalClock，核对 host.Clock 与 Recorder 收到的 Span.StartUnixMs 都对应 1000，重排声明不变，去掉覆盖恢复标准时钟。联合门只等各方 M3，复用源码自行编译，不以 M4 产物为前提。

2026-12-24 使用 SDK 11.0.101 的 Roslyn 和 net11.0 引用程序集，将上述四组入口、Design 的工厂与 RecordingSink 分别接入手写公开类型和生成成员签名桩，五组均可编译。只去掉最后一个可选参数的默认值，实报 CS1737。该对照只验证 C# 调用和反例选择，实际生成器 KXDI001、BT03 与观测结果仍须独立取证。

DG-08 导出启用与禁用各跑一次。DG-09 同时保留宿主状态轨迹、探针响应原文和实际检查次数。计时中断未验证的目标关闭外部检查。

归档 DG-01..11 与 F21 的断言、去敏 OTLP 解析记录、包依赖、API 快照、独立 NuGet 消费、NativeAOT、当前 NetWasm 的结果。比较关闭、未采样、全采样的同一 10,000 次空调用，记录分配、峰值、延迟和发布体积。空句柄热路径分配必须为 0，每会话导出并发为 1，队列从不超过 256，关闭桥后不得根化 OTel SDK 或日志服务。任何未运行目标单独标记。

## 上游行为与实施映射

唯一主参照为 [OpenTelemetry .NET core-1.22.0](https://github.com/open-telemetry/opentelemetry-dotnet/tree/2563321301c8ddaed308a00add77ecfaaa341bf5)。从 [BatchExportProcessor.TryExport](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/src/OpenTelemetry/BatchExportProcessor.cs#L131) 与 [CheckIfBatchIsExportingOnQueueLimit](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/test/OpenTelemetry.Tests/Trace/BatchExportActivityProcessorTests.cs#L29) 提取容量和丢弃边界。复用宿主的 Meter 体系，将常驻导出线程换成调用显式终止时的有界 Flush。协议输出单独核验 JSON，不能把上游二进制传输测试算成已验证的 JSON 互通。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
|---|---|---|---|---|
| 1 | [TraceContextPropagator.TryExtractTraceparent](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/src/OpenTelemetry.Api/Context/Propagation/TraceContextPropagator.cs#L229) | [CanParseExampleFromSpec](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/test/OpenTelemetry.Tests/Trace/Propagation/TraceContextPropagatorTests.cs#L28) | `Propagation.Parse/Format` 仅实现 v00 的非零十六进制 ID 与 sampled 位，拒绝拼接头。 | DG-01 输入 flags=03 写出 01，全零、多个头、ff 均返回 null。 |
| 2 | [TraceIdRatioBasedSampler.ShouldSample](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/src/OpenTelemetry/Trace/Sampler/TraceIdRatioBasedSampler.cs#L53) | [SampleBasedOnTraceId](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/test/OpenTelemetry.Tests/Trace/TraceIdRatioBasedSamplerTests.cs#L21) | `Observation.Start` 保留同 trace 一致选择，改用末四位整数阈值，父级未采样不提升。 | DG-01 千分之 500 时尾部 7fff 保留、8000 丢弃，0 时仍发两个指标。 |
| 3 | [LogRecord.Buffer](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/src/OpenTelemetry/Logs/LogRecord.cs#L485) | [CheckStateForExceptionLogged](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/test/OpenTelemetry.Tests/Logs/LogRecordTests.cs#L291) | `ISpan.Log` 在写入 `EntryBuffer.cs` 前只提取受信目录字段，不捕获整个 Exception、Scope 或任意属性字典。 | DG-02、F21 未登记码变为 diagnostics.redacted，所有输出中 canary 出现 0 次。 |
| 4 | [AggregatorStore.InitializeOverflowTagPointIfNotInitialized](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/src/OpenTelemetry/Metrics/AggregatorStore.cs#L667) | [ConcurrentMeasurementsForLastAvailableMetricPointAreNotSentToOverflow](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/test/OpenTelemetry.Tests/Metrics/MetricPointReclaimTests.cs#L217) | `EntryBuffer.cs` 采用独立 overflow 桶，容量固定，临界区内分配标签，保留既有组合。 | DG-02 32 个操作再重复首项，总数 33，首项 2，溢出 1。 |
| 5 | [BatchExportProcessor.OnForceFlush](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/src/OpenTelemetry/BatchExportProcessor.cs#L169) | [CheckForceFlushWaitsForExportInProgress](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/test/OpenTelemetry.Tests/Trace/BatchExportActivityProcessorTests.cs#L119) | `FlushSession.cs` 首次封存快照并串行投递，所有 Flush 调用共享同一结果。 | DG-03 256 个入队项目仅 8 批，单会话并发导出峰值 1。 |
| 6 | [BatchExportProcessor.OnShutdown](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/src/OpenTelemetry/BatchExportProcessor.cs#L173) | [CheckOnEndRacingShutdownIsAlwaysRejectedOrWaitedFor](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/test/OpenTelemetry.Tests/Trace/BatchExportActivityProcessorTests.cs#L274) | `Observation.cs` 的 End 与 Flush 同一线性化点，未关闭句柄按创建顺序强制收尾。 | DG-04 两种屏障顺序都只有一个终态，Flush 先到仅一次 unfinished。 |
| 7 | [OtlpTraceExporter.Export](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/src/OpenTelemetry.Exporter.OpenTelemetryProtocol/OtlpTraceExporter.cs#L73) | [ToOtlpResourceSpansTest](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/test/OpenTelemetry.Exporter.OpenTelemetryProtocol.Tests/OtlpTraceExporterTests.cs#L144) | `OtlpWriter.cs` 采用资源和 scope 层次，改写成静态 OTLP JSON；`TelemetryExporter.cs` 分开计数与时长。 | DG-05、DG-06 1001 ms 写成十进制字符串 1001000000，两个请求体 326、299 字节。 |
| 8 | [OtlpHttpExportClient.SendExportRequest](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/src/OpenTelemetry.Exporter.OpenTelemetryProtocol/Implementation/ExportClient/OtlpHttpExportClient.cs#L26) | [SendExportRequest_Timeout_ReturnsRetryableFailureResponse](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/test/OpenTelemetry.Exporter.OpenTelemetryProtocol.Tests/OtlpHttpExportClientTests.cs#L219) | `OtlpEndpoint.PostAsync` 从传输原始回复校验状态与拒绝数；与上游重试提示分离，本会话不重发部分成功批次。 | DG-03、DG-06 第二个子组拒绝 1 条时整批 Unknown=4、Sent=0，Count 保持 1。 |
| 9 | [SimpleObservation](https://github.com/micrometer-metrics/micrometer/blob/7febb8c35d04f729f22a222a84af172e6aa3bf0d/micrometer-observation/src/main/java/io/micrometer/observation/SimpleObservation.java#L149) | [ObservationTests](https://github.com/micrometer-metrics/micrometer/blob/7febb8c35d04f729f22a222a84af172e6aa3bf0d/micrometer-observation/src/test/java/io/micrometer/observation/ObservationTests.java#L54) | Observe.RunAsync 显式传父句柄。 | DG-08 禁用无 ID，未采样有指标。 |
| 10 | [AvailabilityProbesHealthEndpointGroups](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/module/spring-boot-health/src/main/java/org/springframework/boot/health/autoconfigure/actuate/endpoint/AvailabilityProbesHealthEndpointGroups.java#L59) | [AvailabilityProbesHealthEndpointGroupsTests](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/module/spring-boot-health/src/test/java/org/springframework/boot/health/autoconfigure/actuate/endpoint/AvailabilityProbesHealthEndpointGroupsTests.java#L76) | Probes.cs 分离本地存活与有界就绪。 | DG-09 排空时只拒绝就绪。 |
| 11 | [HealthEndpointSupport](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/module/spring-boot-health/src/main/java/org/springframework/boot/health/actuate/endpoint/HealthEndpointSupport.java#L97) | [HealthEndpointSupportTests](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/module/spring-boot-health/src/test/java/org/springframework/boot/health/actuate/endpoint/HealthEndpointSupportTests.java#L143) | 就绪检查只执行一次，内部报告保留有序组件，公共响应只含状态。 | DG-10 确认短路后未执行的检查没有被判为健康。 |
| 12 | [ParentBasedSampler](https://github.com/open-telemetry/opentelemetry-dotnet/blob/4401900eb36acf667129ba82bebe8b70181c8105/src/OpenTelemetry/Trace/Sampler/ParentBasedSampler.cs#L94-L112) | [SampledParent](https://github.com/open-telemetry/opentelemetry-dotnet/blob/4401900eb36acf667129ba82bebe8b70181c8105/test/OpenTelemetry.Tests/Trace/ParentBasedSamplerTests.cs#L14-L52) | 尊重已验证的未采样父级。Kx 对采样父级仍施加本地上限。 | DG-12 不升级父级。 |
| 13 | [FindBucketIndex](https://github.com/open-telemetry/opentelemetry-dotnet/blob/4401900eb36acf667129ba82bebe8b70181c8105/src/OpenTelemetry/Metrics/HistogramExplicitBounds.cs#L44-L77) | [MatchesScalarBaseline](https://github.com/open-telemetry/opentelemetry-dotnet/blob/4401900eb36acf667129ba82bebe8b70181c8105/test/OpenTelemetry.FuzzTests/Metrics/HistogramExplicitBoundsFuzzTests.cs#L43-L61) | 固定整数上界，保留未知总量和受限标签。 | DG-13 临界 1 命中首桶。 |

第 1–2 项冻结 ID 与采样规则，第 3、4 项可并行。第 5–6 项共享竞态夹具，第 7–8 项对照固定字节独立推进，最后运行 F21。升级先排空旧会话并保存原指标单位。若网关不兼容则切回上一版 exporter，保持原采样设置，绝不补发 Unknown 批次；目标无 Metrics 支持时只保留主包和显式 exporter。
