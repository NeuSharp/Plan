# WASM · 双工具链资格验证任务

在 Plan 使用 `python3 eng/ci/schedule.py --module wasm` 查看调度。以下路径和向量是后续实施规格。现有独立实验只覆盖 Design 中明确列出的 W1 子集和 W2 中的 NuGet 资产差异。

## M1 · 定义探针输入

`tests/wasm/fixtures/` 保存 W1–W6 的期望、能力键与拒绝理由，`tests/wasm/consumers/` 的 N、N+、W 使用同一份可移植输入，宿主入口分开。先独立登记负例。N 固定 SDK 11.0.101、SharpFlare 0.2.1、NetWasm 0.16.1，N+ 仅换 NetWasm 0.17.1。W 追踪 SDK 12.0.100-alpha.1.26618.118、wasi-sdk 34.0、公开 SharpFlare 0.2.1 的已知阻塞，保留失败列。更新版本时新增列，禁止覆盖旧证据。测试用项目、命名空间、依赖锁、产物与凭据作用域完全分开。

* W1 先按 Design 的四项样例验证 `9007199254740993|True|9|2`。补测父 A 取消、父 B 取消、枚举器取消、取消与达到 deadline 同时发生、重复释放。每项恰好一次终止与释放，最后一项取消优先于 deadline。另测 UTF-8 四字节跨片、UTC 毫秒、泛型值类型、静态 JSON 类型元数据、checked 整数溢出和 nullable。正常路径与异常都对照普通托管消费者。
* W2 在消费者分别只引入 Core、Core 加单个模块、加入选定适配器。故意缺失公开 WASI 资产、引入桌面假实现、丢失导出、保留旧适配文件和泄漏分析器，必须分别阻断，不得自动换包。W 的公开包 CS0103 是阻塞证据，不计为正向通过。

### W1/W2 独立消费顺序

1. 每列从独立目录读取精确 global.json、包锁和本地源。清空该列上次生成目录，隔离 obj、bin、NuGet 缓存与 SDK 解析日志。N 和 N+ 均以 SharpFlare.Sdk/0.2.1 的 net10.0-netwasm 单目标 Worker 作入口。依据 [固定 SDK.props](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare.Sdk/Sdk/Sdk.props#L7-L25)，N+ 在还原与构建两次均传全局属性 `-p:SharpFlareNetWasmSdkVersion=0.17.1`。核对实际导入 props、targets 和执行的编译器版本。若仍选到 0.16.1，判 N+ Blocked，不拿 N 的结果填充。
2. W 只对 net12.0-wasi、wasi-wasm 运行 Release NativeAOT publish。先检查实际选中的 SharpFlare 资产，再核对生成的 Exports 引用和发布后模块。即使已检出桌面回退，也在隔离负例内记录编译失败，禁用部署。只有正式发行修复后另开新键，保留现有 CS0103 证据。仅独立探针确实选中同一工具和 ABI 时才能复用输入，不能复用结论。
3. 从入口传入 4 字节 UTF-8 序列 F0 9F 98 80，分别在第 1、2、3 字节后断开，三次均得到单个 U+1F600。丢掉末字节在 EOF 报解码错误。传 UTC 毫秒 0 对应 1970-01-01T00:00:00.000Z。nullable 的 null 与数值 0 必须可区分，checked Int64.MaxValue 加运行时输入 1 抛 OverflowException。固定父令牌取消与截止同刻时只观察取消，预算单独先到才为截止错误。

## M2 · 固定消费者和静态验证

1. `tests/wasm/assets/` 对每个目标建立独立包清单，按 Design 列齐实际 DLL、生成器、ABI 和公开 API。用同代码、不同文件顺序两遍生成，要求无关代码不改变 shim、派发、绑定声明。仅 fetch 的入口不得出现 queue 或 DO 处理器。Kx.Cloudflare.Runtime 和 Kx.Cloudflare.Abstractions 只允许单份 net10.0 契约资产，net11.0 独立消费时检查 DLL 哈希一致。其余非 SQL 可移植包比较 net10.0 和 net11.0 双目标公开 API。区分 Library 输出与真实 Worker，不能仅检查扩展名。
2. `tests/wasm/interop/` 记录 W3 的任务挂起点、invocation、句柄和清理计数。真正挂起两个请求 A、B，各取独立的宿主响应，B 先返回并再次回调，A 取消后收到晚回复。B 只交付一次，A 不得触及 B，已提交操作保留观察，两个集合最终为空。反向完成顺序再测。进程内模拟只能作为负例控制。
3. W4 以 `0,±(2^53−1),±2^53,2^53+1,Int64.MinValue,Int64.MaxValue` 穿过 JSON、SQL、JS 和 Worker 响应。全精度路径只接受十进制文本或验证过的整数 ABI，错误数值不得先被舍入再声明通过。BLOB 仅传入切片，发送后改源缓冲不得污染快照。浮点 NaN、Infinity 明确拒绝。

## M3 · 绑定差异与故障

* W5 独立里程碑用只引用宿主桥的手写探针。真实模块与发布包组合在 F26 验收，不以手写结果替代。组合在 `tests/wasm/worker/` 用独立 workerd handler 运行发布后的包。固定兼容日期，比较 Worker 直调和框架调用。串起 [SQLite](sqlite.md) S3–S6、[云宿主](cloudflare.md) F10 和 [流式](streaming.md) 的早停。重建 DO 后状态来自存储，旧句柄拒绝，已投递消息按原 ID 去重。检查背压时最大未结算读为 1。真实云端单列验证休眠、跨实例行为和宿主预算。
* W6 / F26 用同一消费者先删掉必须导入的函数，再改变返回签名并混入旧 JS。三次都须在开放能力前失败，不能执行测试写入。恢复干净产物，要求各列独立跑齐相同向量。W 若仍受公开 NuGet 阻塞，记录 blocked，保持 Local 和 Remote 均关闭。独立验证 N 不受影响。
* 连接 [U01–U10](../sqlite/acceptance/local.md#host-upgrade-evidence) 的编译、绑定、事务、实际消费证据，缺失任一项时阻止对应 SQLite 后端升级，不阻碍独立的无数据库模块。

## M4 · 发布证据和撤回

归档 `artifacts/framework/<sha>/wasm/M4/<lane>/`。每个键分别存储完整输入摘要、失败日志摘录、警告、API 差异、调用/清理计数、包清单和性能报告。手写及框架两端同负载采集原始 wasm、JS、整体压缩体积、冷启动、p50/p95/p99、吞吐、CPU 与等待时间、线性内存峰值、GC 及跨桥复制字节。缺失观测记 unavailable。先验正确性通过再比较性能，预算按共同门禁。只有相同公开发行包通过 W1–W6、真实绑定、许可和预算后才能独立提升该能力。模拟缺失资产时必须恢复上一完整清单，在新实例重放只读校验，禁止自动重发未知写入。

### W6 判定器与回退演练

在 `tests/wasm/assets/QualificationTests.cs` 由一份已验证可达的 fetch 调用分别生成缺导入、参数类型错、旧 JS 三份独立副本。对照模块类型段、导入名和宿主函数清单的签名，不能只查 JavaScript 函数参数个数。三份均要求 Blocked、测试写入 0。原件通过发布校验但未启动时为 Built，真实 workerd 正反例齐全为 Local。移除远端测试权限后只将 remote 行记为环境阻塞、Unknown。用同工具同版本替换一个 DLL 字节时必须重新计算清单摘要，禁止沿用旧资格。关掉 GC 计数源时该值为 unavailable，仍检查峰值和在途读数。缺少必须证明的释放计数时禁止提升。

回退夹具先断开候选入口，恢复旧 wasm、JS、绑定清单和包锁整套，再以旧实例之外的新实例运行 W1、W3 和受影响模块只读验证。只替换 wasm 但保留候选 JS 必须在调用前失败。启动成功后对未决操作按原键核对，不触发第二次写入。每次记录环境键、输入与证据摘要以及旧部署恢复结果。

## 上游行为与实施映射

唯一主参照为 SharpFlare 0.2.1 的 [GenerateSharpFlareWorkerTask](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare.Sdk/Tasks/GenerateSharpFlareWorkerTask.cs) 与 [任务回归套件](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/GenerateSharpFlareWorkerTaskTests.cs)。沿用其两条入口和产物检查，增加实际选中 DLL、异步结算和独立消费者验证。生成成功不能覆盖公开包缺失 WASI 资产的阻塞记录。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [SharpFlareEntrypointGenerator.Initialize](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare.SourceGenerator/SharpFlareEntrypointGenerator.cs#L83) | [Worker_FetchOnly_EmitsOnlyFetchExport](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/SharpFlareEntrypointGeneratorTests.cs#L120) | `tests/wasm/consumers/` 的 FetchAsync 保留同一输入。将最小入口扩为可取消枚举、Memory 切片和静态元数据消费者。 | W1 首值 9007199254740993，取消为真，切片绝对位置 2 值 9，长度 2。 |
| 2 | [GenerateSharpFlareWorkerTask.Execute](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare.Sdk/Tasks/GenerateSharpFlareWorkerTask.cs#L32) | [Execute_SecondRunWithIdenticalInputs_DoesNotRewriteShim](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/GenerateSharpFlareWorkerTaskTests.cs#L231) | `tests/wasm/assets/` 复用按内容比对的规则，另比较引用与运行时 DLL、生成文件和额外 handler。 | W2 两次 shim 摘要相同，fetch-only 不含 queue、DO。 |
| 3 | [ExecuteWasi](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare.Sdk/Tasks/GenerateSharpFlareWorkerTask.cs#L161) | [Execute_WasiRuntimeFlavor_ParsesWasmExportsAndCleansStaleNetWasmFiles](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/GenerateSharpFlareWorkerTaskTests.cs#L245) | `tests/wasm/assets/` 单列检查 net12.0-wasi 的真实库与导出。禁用命名相似的桌面回退。 | W2 公开包命中 net10.0 或生成代码出现 CS0103 即阻断 W，不影响 N。 |
| 4 | [SharpFlareWasiBridge.Fetch](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare/Internal/SharpFlareWasiBridge.cs#L29) | [WasiRuntime_EmitsUnmanagedCallersOnlyExportsAndMain](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/SharpFlareEntrypointGeneratorTests.cs#L514) | `tests/wasm/interop/` 延用 callId，增加真实挂起、交错和重复回调，弥补仅断言声明的不足。 | W3 请求 B 交付一次，A 晚回调不得交叉写入，两者活跃句柄均为 0。 |
| 5 | [SqlParameterSerializer.SerializeParameters](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare/Internal/SqlParameterSerializer.cs#L14) | [SerializeParameters_SafeVsUnsafeIntegers_Preserves64BitPrecision](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/SqlParameterSerializerTests.cs#L42) | `tests/wasm/interop/` 从输入编码扩到真实 SQL 投影回读，追加切片和非有限数值。 | W4 精确回读 2^53+1 或在有损路径拒绝，NaN 不发送。 |
| 6 | [SharpFlareWasiBridge.DurableObjectFetch](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare/Internal/SharpFlareWasiBridge.cs#L215) | [testDurableObjectWorker](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/run-integration-tests.mjs#L290) | `tests/wasm/worker/` 复用真实宿主入口，增加代号校验、强制重建和中断读取。 | W5 旧句柄零访问，背压时未结算读至多 1，重建后仅读已提交状态。 |
| 7 | [ExtractWasmExportNames](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare.Sdk/Tasks/GenerateSharpFlareWorkerTask.cs#L414) | [CollectSharpFlareWasmExportsTask_ExtractsOnlyDefinedSharpFlareFunctions](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/GenerateSharpFlareWorkerTaskTests.cs#L327) | `tests/wasm/assets/` 除导出名外核对 import、函数签名和 JS 文件集，按能力键独立判定。 | W6 / F26 缺导入、错签名和残留旧脚本均阻断，测试写入 0 次。 |

第 1 步固定输入后，2、3、4、5 可并行。第 6 步逐列等待 2–5 相应正例，第 7 步封存每列的通过或拒绝记录。失败列回退至最后已通过的完整工具清单，已停止支持的列保留阻塞状态，不跨列重发写入。
