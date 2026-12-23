# Kx.Diagnostics · 实施与 TestSpec

对应锁定的 Design `docs/framework/diagnostics.md`。只等 Core 的公开上下文、时钟与 ID。Usage 另行推进。以下命令在 Plan 查阅依赖和跨模块验收，不运行产品。

```sh
python3 eng/ci/schedule.py --module diagnostics
```

## M1 · 公开面和传播语料

在 `src/Kx.Diagnostics/Contracts.cs` 锁定接口，在 `tests/Kx.Diagnostics.Tests/Fixtures/` 放合成时钟、静态清单、假导出器和以下原始向量。建立 `tests/consumers/Kx.Diagnostics.cs` 只引主包。桥用独立 `src/Kx.Diagnostics.OpenTelemetry/`、同名 .Tests 测试目录及单包消费者。

* DG-01 输入 `00-0123456789abcdef0123456789abcdef-0000000000000001-03`，格式化后仅 flags 变为 01。全零 trace/span、大写、多个头、ff 版本、少一位、尾空格都拒绝。换用另一上下文 TraceId 不沿用原 Parent。采样 500 时尾部 7fff 采样、8000 不采样。父级未采样不得提升。采样 0 不产生 Span 或 Log，仍有 Count 和 Duration。
* DG-02 使用登记好的 32 个操作名，分别执行一次后重放第一个。预期 31 个常规组合，一个溢出组合，首项计数 2，合计 33。修改同一操作 Outcome 构成新组合，未知动态名称只记 other。未登记错误码被替换，未知日志不落库。

## M2 · 并行实现

1. 在 `Propagation.cs`、`Observation.cs` 做 DG-01，显式传父句柄。以两租户交错 A1、B1、A2、B2 验证各自父链接，活动上下文不依赖调用线程。假时钟 103→100，Duration 保持 0；重复 End 再 Dispose 只发一组指标。超过第 64 个句柄返回空操作，非法 ID 不污染输出。
2. 独立写 `EntryBuffer.cs`、`FlushSession.cs`，做 DG-02、DG-03。先让单 span 发 254 条合法日志再 End，入队 256，丢弃最后一个 Duration，8 批各 32，报告 Sent=256、Dropped=1、Unknown=0。第二批抛错时 Sent=32、Unknown=32、Dropped=193。取消发生在第二批开始前改为 Sent=32、Unknown=0、Dropped=225；消费顺序与序号逐条比对。
3. 桥组写 `TelemetryExporter.cs`、`OtlpWriter.cs`。DG-05 用 MeterListener 读取单位和标签，重复构造测试不增加 per-request instrument。用独立 OTLP 接收器解析，核对 1001 毫秒编码为 1001000000 的字符串、父子 ID 一致、Error severityNumber=17。注入部分成功、HTTP 429、异常时当前批标 Unknown，禁止重放已投指标。

## M3 · 故障、竞态与跨模块

* DG-04 让 Flush 与 End 由两个可控屏障分别先到。End 先到时得到真实结果，Flush 先到时得到一次 unfinished，绝无双重终止。两个 Flush 同时等待，验证一组导出、两个相同报告。流在首项断开时只记录一次取消，落后到达的回调不追加记录。
* F21 在错误消息、日志名、动态 URL、租户、工具参数、导出器异常里放唯一 canary，调用先取消且在途导出失败。检查输出和二次诊断均不含 canary，递归日志数为 0，调用者仍观察原取消。关掉采样、禁用 exporter、再开启，Usage 的写入键和次数始终一致。组合验证在夹具中完成，产品不互相引用。
* 在 workerd 重建两个实例，验证未 Flush 的内存数据不被计为持久记录。模拟不支持 Metrics 的目标，主包与手写 exporter 仍独立运行，只有桥的支持位关闭。

### DG-06 · OTLP 逐字节对照

固定采样 1000、根操作 read，时间 1000 开始、1001 记事件 done、1002 结束。两行分别是向 /v1/traces 和 /v1/logs 发送的完整 UTF-8 请求体，无尾换行。

```jsonl
{"resourceSpans":[{"scopeSpans":[{"scope":{"name":"Kx.Diagnostics"},"spans":[{"traceId":"0123456789abcdef0123456789abcdef","spanId":"0000000000000001","name":"read","kind":1,"startTimeUnixNano":"1000000000","endTimeUnixNano":"1002000000","attributes":[{"key":"outcome","value":{"stringValue":"ok"}}],"status":{"code":0}}]}]}]}
{"resourceLogs":[{"scopeLogs":[{"scope":{"name":"Kx.Diagnostics"},"logRecords":[{"timeUnixNano":"1001000000","severityNumber":9,"body":{"stringValue":"done"},"attributes":[{"key":"outcome","value":{"stringValue":"ok"}}],"traceId":"0123456789abcdef0123456789abcdef","spanId":"0000000000000001"}]}]}]}
```

请求体分别为 326、299 字节。先观测 Meter 得 Count=1、Duration=2。两个响应均为 200 JSON `{}` 时，报告 Sent=4。若第二个返回 `{"partialSuccess":{"rejectedLogRecords":"1","errorMessage":"canary"}}`，整批报告 Sent=0、Unknown=4，计数器仍为 1，不补投，报告不含 canary。首个响应给 204 或畸形 JSON 时，日志请求次数为 0。旧实例等首个请求时启动新会话，验证其消息与旧快照隔离且不重发历史批次。

### DG-07 · 丢弃、异常与确认的精确边界

* `ObservationTests.cs` 在同会话采样 1000，先建根 SpanId=1，再以其 Current 作父，ID 源第二次也给 1（均左补零至 16 位）。子 Current=null，记录日志后结束子、根。ID 源恰 2 次，队列含 1 个 Span、2 个 Count、2 个 Duration，无 Log，报告 (Sent,5,1,0)。将第二次改为抛异常，结果相同。独立未采样且 ID 合法的单根得到 (Sent,2,0,0)，禁用得到 (Sent,0,0,0)。
* `FlushSessionTests.cs` 先用另一主体 Flush 得 (Failed,0,0,0)，原会话仍可写。合法会话队列 33 项，无先前丢弃，批一进行中同时取消和到期且传输失败，结果 (Cancelled,0,1,32)。仅截止到达且首批已经成功，第二批不发，结果 (Expired,32,1,0)。完成后重复 Flush 报告相同，Start 不增加发送或丢弃。
* `OtlpWriterTests.cs` 把 DG-06 首个响应的 rejectedSpans 依次改为 0、"0"、"01"、-1、1.0、重复键、超出 65536 字节，前两项继续发日志，其余均只发一次 trace 且 Unknown=4。时间取 18446744073709，输出 "18446744073709000000"，再加 1 时不产生 trace 请求，绝不截断。

## M4 · 证据与发布

归档 DG-01..07 与 F21 的断言、去敏 OTLP 解析记录、包依赖、API 快照、独立 NuGet 消费、NativeAOT、NetWasm、.NET 12 WASI 的结果。比较关闭、未采样、全采样的同一 10,000 次空调用，记录分配、峰值、延迟和发布体积。空句柄热路径分配必须为 0，导出并发为 1，队列从不超过 256，关闭桥后不得根化 OTel SDK 或日志服务。任何未运行目标单独标记。

## 上游行为与实施映射

唯一主参照为 [OpenTelemetry .NET core-1.22.0](https://github.com/open-telemetry/opentelemetry-dotnet/tree/2563321301c8ddaed308a00add77ecfaaa341bf5)。从 [BatchExportProcessor.TryExport](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/src/OpenTelemetry/BatchExportProcessor.cs#L131) 与 [CheckIfBatchIsExportingOnQueueLimit](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/test/OpenTelemetry.Tests/Trace/BatchExportActivityProcessorTests.cs#L29) 提取容量和丢弃边界。复用宿主的 Meter 体系，将常驻导出线程换成调用显式终止时的有界 Flush。协议输出单独核验 JSON，不能把上游二进制传输测试算成已验证的 JSON 互通。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
|---|---|---|---|---|
| 1 | [TraceContextPropagator.TryExtractTraceparent](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/src/OpenTelemetry.Api/Context/Propagation/TraceContextPropagator.cs#L229) | [CanParseExampleFromSpec](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/test/OpenTelemetry.Tests/Trace/Propagation/TraceContextPropagatorTests.cs#L28) | `Propagation.Parse/Format` 仅实现 v00 的非零十六进制 ID 与 sampled 位，拒绝拼接头。 | DG-01 输入 flags=03 写出 01，全零、多个头、ff 均返回 null。 |
| 2 | [TraceIdRatioBasedSampler.ShouldSample](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/src/OpenTelemetry/Trace/Sampler/TraceIdRatioBasedSampler.cs#L53) | [SampleBasedOnTraceId](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/test/OpenTelemetry.Tests/Trace/TraceIdRatioBasedSamplerTests.cs#L21) | `Observation.Start` 保留同 trace 一致选择，改用末四位整数阈值，父级未采样不提升。 | DG-01 千分之 500 时尾部 7fff 保留、8000 丢弃，0 时仍发两个指标。 |
| 3 | [LogRecord.Buffer](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/src/OpenTelemetry/Logs/LogRecord.cs#L485) | [CheckStateForExceptionLogged](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/test/OpenTelemetry.Tests/Logs/LogRecordTests.cs#L291) | `ISpan.Log` 在写入 `EntryBuffer.cs` 前只提取受信目录字段，不捕获整个 Exception、Scope 或任意属性字典。 | DG-02、F21 未登记码变为 diagnostics.redacted，所有输出中 canary 出现 0 次。 |
| 4 | [AggregatorStore.InitializeOverflowTagPointIfNotInitialized](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/src/OpenTelemetry/Metrics/AggregatorStore.cs#L667) | [ConcurrentMeasurementsForLastAvailableMetricPointAreNotSentToOverflow](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/test/OpenTelemetry.Tests/Metrics/MetricPointReclaimTests.cs#L217) | `EntryBuffer.cs` 采用独立 overflow 桶，容量固定，临界区内分配标签，保留既有组合。 | DG-02 32 个操作再重复首项，总数 33，首项 2，溢出 1。 |
| 5 | [BatchExportProcessor.OnForceFlush](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/src/OpenTelemetry/BatchExportProcessor.cs#L169) | [CheckForceFlushWaitsForExportInProgress](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/test/OpenTelemetry.Tests/Trace/BatchExportActivityProcessorTests.cs#L119) | `FlushSession.cs` 首次封存快照并串行投递，所有 Flush 调用共享同一结果。 | DG-03 256 个入队项目仅 8 批，并发导出峰值 1。 |
| 6 | [BatchExportProcessor.OnShutdown](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/src/OpenTelemetry/BatchExportProcessor.cs#L173) | [CheckOnEndRacingShutdownIsAlwaysRejectedOrWaitedFor](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/test/OpenTelemetry.Tests/Trace/BatchExportActivityProcessorTests.cs#L274) | `Observation.cs` 的 End 与 Flush 同一线性化点，未关闭句柄按创建顺序强制收尾。 | DG-04 两种屏障顺序都只有一个终态，Flush 先到仅一次 unfinished。 |
| 7 | [OtlpTraceExporter.Export](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/src/OpenTelemetry.Exporter.OpenTelemetryProtocol/OtlpTraceExporter.cs#L73) | [ToOtlpResourceSpansTest](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/test/OpenTelemetry.Exporter.OpenTelemetryProtocol.Tests/OtlpTraceExporterTests.cs#L144) | `OtlpWriter.cs` 采用资源和 scope 层次，改写成静态 OTLP JSON；`TelemetryExporter.cs` 分开计数与时长。 | DG-05、DG-06 1001 ms 写成十进制字符串 1001000000，两个请求体 326、299 字节。 |
| 8 | [OtlpHttpExportClient.SendExportRequest](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/src/OpenTelemetry.Exporter.OpenTelemetryProtocol/Implementation/ExportClient/OtlpHttpExportClient.cs#L26) | [SendExportRequest_Timeout_ReturnsRetryableFailureResponse](https://github.com/open-telemetry/opentelemetry-dotnet/blob/2563321301c8ddaed308a00add77ecfaaa341bf5/test/OpenTelemetry.Exporter.OpenTelemetryProtocol.Tests/OtlpHttpExportClientTests.cs#L219) | `IOtlpEndpoint.PostAsync` 校验状态与拒绝数；与上游重试提示分离，本会话不重发部分成功批次。 | DG-03、DG-06 第二个子组拒绝 1 条时整批 Unknown=4、Sent=0，Count 保持 1。 |

第 1–2 项冻结 ID 与采样规则，第 3、4 项可并行。第 5–6 项共享竞态夹具，第 7–8 项对照固定字节独立推进，最后运行 F21。升级先排空旧会话并保存原指标单位。若网关不兼容则切回上一版 exporter，保持原采样设置，绝不补发 Unknown 批次；目标无 Metrics 支持时只保留主包和显式 exporter。
