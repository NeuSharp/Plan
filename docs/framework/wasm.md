# WASM · 当前 NetWasm 的构建、实测和回退

在 Plan 使用 `python3 eng/ci/schedule.py --module wasm` 查看调度。N 是唯一 Worker 编译目标，C 只验证同一 N 原件的远端行为。W1–W10 为测试编号。独立实验覆盖 W1 的一组输入、W6 该原件的导入比对与 W8 的本地构建控制。M1 只冻结签名和手工预期，W1/W2/W8 实际构建从 M2 开始，产品包与多模块组合另验。

## M1 · 定义探针输入

`tests/wasm/fixtures/` 保存 W1–W10 的输入、能力键、期望和拒绝理由。`tests/wasm/consumers/` 在 SDK 11.0.101、SharpFlare.Sdk 与 SharpFlare 0.2.1、NetWasm 0.17.1 的 net10.0-netwasm 运行。每个构建使用独立输出和状态。未来更换编译器只替换宿主实现、版本与资产清单，复用用户声明和验收输入。既有 SQLite 档案中的旧 SDK、锁和其他目标只作历史资料，重跑 SQ-BUILD、SQ-BRIDGE、SQ-WORKER 和 U01–U10 时以本页唯一工具链和锁为准。旧结果不能替代新运行。

* W1 先按 Design 的四项样例验证 `9007199254740993|True|9|2`。补测父 A 取消、父 B 取消、枚举器取消、取消与达到 deadline 同时发生、重复释放。每项恰好一次终止与释放，同时发生时取消优先于 deadline。另测 UTF-8 四字节跨片、UTC 毫秒、泛型值类型、静态 JSON 类型元数据、checked 整数溢出和 nullable。正常路径与异常都对照普通托管消费者。
* W2 在消费者分别只引入 Core、Core 加单个模块、加入选定适配器。移除一份运行支持文件、引入桌面假实现、丢失导出、保留旧适配文件和泄漏分析器，必须分别阻断，禁止自动换包。

### F26 目标与执行清单

`tests/framework/F26/LockedWorkerTests.cs` 使用 `tests/wasm/fixtures/F26.json`。每项冻结 target、sourceLane、environment、入口、工具锁、能力键、原件清单、用例及其输入和预期摘要。独立领取时只依赖本页向量及随附的公开端口、预算、U01–U10。真实 F26 在各参与方 M3 结束后由 WASM 负责人收集实际运行制品，按 [联合清单](acceptance.tsv) 核对清单和下述调用契约。每个参与方交付自己的候选制品、入口和现场记录，禁止把另一个模块的计划当作运行证明。对应来源为[SQLite](sqlite.md) S3–S6 与 [U01–U10](../sqlite/acceptance/local.md#host-upgrade-evidence)、[云宿主](cloudflare.md) CF4/CF9、[流式](streaming.md) LifecycleTests.cs 及 [共同预算](testing.md) 的锁定输入。只读预检缺项按目标列出，不从其他列补齐。

| target | 发布消费者及执行 |
|---|---|
| N | 固定工具锁的 Release Worker，在隔离 workerd 运行 FetchAsync 和 DO 事件入口，保存实际适配器版本、日期和 flags |
| C | 固定 sourceLane=N 及该列 Local 原件与运行号。部署消费者只用该列相同 Worker 和 DO 入口，固定 Wrangler 版本与配置摘要，在授权隔离账号绑定独立 D1、DO 及所需资源，记录区域、限额、实际消耗与清理。未分配则不启动，调度受阻、Remote 资格 Unknown |

各列先执行 W2 资产与 W6 全量静态校验，通过后才运行 W3 双请求和 W5 组合。F26 逐项复用 F10 的 W3、W5、S3、CF4、CF9 原始向量，不等待或代签 F10 判决。CF9 单独不能替代 F10。每列在新命名空间先跑原件，W6 故障副本只运行部署前校验，恢复后重跑原件。删掉 C 映射和参与者契约时 C 启动 0 次，缺项逐条报告。补回后只删 CF4 实测行仍须拒绝该列 F26。云交付需要 N、C 两类证据，部署受阻不抹去独立的本地运行结果。

### W1/W2 独立消费顺序

1. N 从干净目录读取 global.json 和按构建机区分的锁，隔离 obj、bin、build/worker、状态目录与解析日志。SharpFlare.Sdk/0.2.1 在项目正文之前导入编译器。调用 restore 和 build 都传全局属性 `-p:SharpFlareNetWasmSdkVersion=0.17.1`。记录实际导入的 props、targets、编译器与运行包版本，任一不匹配则停止。
2. W8 在 `tests/wasm/assets/HostLockTests.cs` 读取 SDK 的 NETCoreSdkRuntimeIdentifier 与 NuGetLockFilePath，核对 `packages.<rid>.lock.json` 及受审摘要。初次 `dotnet restore Test.csproj --use-lock-file`，审核后在干净检出执行 `dotnet restore Test.csproj --use-lock-file --locked-mode` 和 `dotnet build Test.csproj -c Release --no-restore`，三条均附上一步全局属性。分别删除主机锁、错用另一 RID、换错 SDK 版本、残留旧模块，必须在发布前拒绝。直接用 SDK 重现无锁负例，双开关报 NWSDK043。单用 --locked-mode 在无锁工程曾成功，禁止仅凭退出码判定锁生效。修复后按相对路径核对整棵 Worker 文件树并以三次独立请求复验 W1。
3. 从入口传入 4 字节 UTF-8 序列 F0 9F 98 80，分别在第 1、2、3 字节后断开，三次均得到单个 U+1F600。丢掉末字节在 EOF 报解码错误。传 UTC 毫秒 0 对应 1970-01-01T00:00:00.000Z。nullable 的 null 与数值 0 必须可区分，checked Int64.MaxValue 加运行时输入 1 抛 OverflowException。固定父令牌取消与截止同刻时只观察取消，预算单独先到才为截止错误。

W10 冻结仅 SDK 入口和有桥入口的独立导入清单、原始载荷、回调顺序和不支持的方法集合。先冻结期望，无包还原前置。

## M2 · 固定消费者和静态验证

1. `tests/wasm/assets/` 对每个目标建立独立包清单，按 Design 列齐实际 DLL、生成器、ABI 和公开 API。用同代码、不同文件顺序两遍生成，要求无关代码不改变 shim、派发、绑定声明。仅 fetch 的入口不得出现 queue 或 DO 处理器。Kx.Cloudflare.Runtime 和 Kx.Cloudflare.Abstractions 只允许单份 net10.0 契约资产，net11.0 独立消费时检查 DLL 哈希一致。其余非 SQL 可移植包比较 net10.0 和 net11.0 双目标公开 API。区分 Library 输出与真实 Worker，不能仅检查扩展名。
2. `tests/wasm/interop/` 记录 W3 的任务挂起点、invocation、句柄和清理计数。真正挂起两个请求 A、B，各取独立的宿主响应，B 先返回并再次回调，A 取消后收到晚回复。B 只交付一次，A 不得触及 B，已提交操作保留观察，两个集合最终为空。反向完成顺序再测。进程内模拟只能作为负例控制。
3. W4 以 `0,±(2^53−1),±2^53,2^53+1,Int64.MinValue,Int64.MaxValue` 穿过 JSON、SQL、JS 和 Worker 响应。全精度路径只接受十进制文本或验证过的整数 ABI，错误数值不得先被舍入再声明通过。BLOB 仅传入切片，发送后改源缓冲不得污染快照。浮点 NaN、Infinity 明确拒绝。

W10 对每个探针执行 W8，负编译与可运行探针分目录保留。校验缺口诊断必须来自指定成员，缺包、锁错误或其他编译失败不得冒充缺口。只用 fetch、fetch 加 queue、fetch 加 Cell 三个消费者不得互相继承事件注册。

## M3 · 绑定差异与故障

* W5 独立里程碑用只引用宿主桥的手写探针。真实模块与发布包组合在 F26 验收，不以手写结果替代。组合在 `tests/wasm/worker/` 用独立 workerd handler 运行发布后的包。固定兼容日期，比较 Worker 直调和框架调用。F26 组合仅按清单执行下列模块向量，SQLite 升级另加 S4/S5。重建 DO 后状态来自存储，旧句柄拒绝，已投递消息按原 ID 去重。检查背压时最大未结算读为 1。真实云端单列验证休眠、跨实例行为和宿主预算。
* W5 / F26 在 DslContext 的 DO 同步子事务按 S3 插入 1、内层 2 后抛错、外层 3，新事件仅读 1 和 3。另按 CF4 在独立 DO 写 7，下一事件旧 Exec 零派发，新 TransactionSync 写 8 后让异常逃出，重建仍读 7。CF9 在第二个 RuntimeBindings 中将 [0,3,1] 长度的块交给 ICfBody.ReadAsync，缓冲 2，得到 2、1、1、0，已关闭的旧包装零读取。
* S6 走发布包的 D1 与 DO 原始投影，依次读取标签 3、1、`__proto__`、constructor、x、x、i、t。首六值为 5..10，最后两项为 9007199254740993 和它的文本 CAST。文本必须精确，数值须精确或在有损读取时报类型化错误。LifecycleTests.cs 调 StreamPump.Guard，首读前取消源 Get=0，首项后 break 时 Dispose=1；在 CopyAsync 挂起写时取消，等 I/O 退出，无预取或额外写入，资源只释放一次。
* W6 / F26 的四个副本按 M4 逐一验证。恢复后从新目录重建 N 并跑齐相同向量。没有 C 只保留已验证的本地状态。
* 连接 [U01–U10](../sqlite/acceptance/local.md#host-upgrade-evidence) 的编译、绑定、事务、实际消费证据，缺失任一项时阻止对应 SQLite 后端升级，不阻碍独立的无数据库模块。

F26 直接调用 [SQL 端口](sqlite.md)。D1 用 `using var d = SharpFlareBindings.D1(db);`、`using var s = d.Prepare(sql);`，取 `await s.RawAsync(token)` 的 ColumnNames 和 Rows[0]。DO 用 `using var d = SharpFlareBindings.DurableObject(storage);`、`using var c = d.Exec(sql, []);`，读 ColumnNames，MoveNext 后按 Current[0..7] 逐项取值。首六列单独跑一次，另跑文本 CAST，避免数值精度拒绝掩盖重名列。若同名 x 合并，序号 4、5 不能分别读到 9、10 即失败。CF4 只在 TransactionSync 回调内用子 storage.Exec，抛错后旧子租约和前一事件已释放的 d 都要求 Validate / InvalidLease，宿主新增调用零。

### W9 · 单能力与双能力发布

1. M1 在 `tests/wasm/assets/CapabilityClosureTests.cs` 冻结四个独立根。R2 只运行 W7。D1 和 SQLite DO 只走旧 SQL 端口。第四个根在 W7 上追加 SQL 写。各自对选中项目取直接与传递清单，固定生成绑定及宿主导入的名称、参数宽度与返回类型。
2. M2 从空目录按 W8 还原。仅 R2 的 Kx 清单不得含 Sqlite 家族、Cloudflare.Abstractions、Cloudflare.SharpFlare 或管理面。单一 SQL 入口也不能偷偷引入 Cloudflare.Runtime。分别取 project.assets.json 的目标、构建清单、最终程序集与 shim 对照各自预期。框架和外部资产各列一份，不能只查 DLL 名称。
3. M3 N 先用手写宿主探针验证 W3、W5。各模块 M3 后 F26 在各自隔离配置重放真实根，逐行使用 Design W9 表。R2 只验 W7，D1 只验 S6 D1 与旧句柄，DO 验 S3、S6 DO 与 CF4 SQL 部分，双能力验 W7、S3、S6 DO 和完整 CF4。只有 F26 专用组合追加 CF9、两种 S6 与 Lifecycle。仅保留组合 S3 删除 DO 本根 S3，DO 和 F26 总结论均不得签收。双能力入口读取回执一次，按 S3 写入，重开后读回。旧上下文对两路各自拒绝且零 I/O。把 Cloudflare.Management、Data.Migrations、AI.Mcp 各加一次，仍在部署前失败。只删除一个必须的导入也须失败。
4. M4 独立封存各自资产差异。联合 F26 另保留四份独立资产差异和同候选 C 证据，给某一根换 shim 仅撤销该根和包含它的组合结论。W8 的真实锁验证不得以资产空壳测试代替。

### W10 · 新 Worker 操作的能力核验

**M3 与 F26。** M3 在 `tests/wasm/consumers/Bindings/`、`tests/wasm/consumers/Cell/` 建两个独立 Worker 和各自锁文件。分别声明 R2 桶 R、队列 Q，以及只含命名空间 D 和 SQLite 类 Cell 的部署。按照 W8 还原、编译，逐个对照签名与真实挂起点。F26 等待相关 M3 原件再核验零替身、完整注册及各事件到达；核对 CF18–CF21 的声明与资产，不要求只用 fetch 的 Worker 携带 DO 或分片绑定。缺失导入、错误二进制视图、回调抛错后仍正常返回均阻断相应资格。远端仍须授权后重放原件。

**2026-12-24 工具链实测。** SDK 11.0.101，SharpFlare.Sdk/0.2.1，NetWasm 0.17.1，osx-arm64，沿用 W1 的 Node、Wrangler、workerd 和兼容日。每个 Test.csproj 都以 `dotnet restore Test.csproj --use-lock-file --locked-mode -p:SharpFlareNetWasmSdkVersion=0.17.1`、`dotnet build Test.csproj -c Release --no-restore -p:SharpFlareNetWasmSdkVersion=0.17.1` 和 `wrangler dev --local --no-latest --persist-to ./state` 复验，使用独立目录和 W8 已审主机锁。以下记录均来自实验消费者。改动消费者代码后按行为重新验收，大小和摘要只标识原实验。

1. Bindings 声明 FetchAsync、QueueAsync，max_batch_size=1。/range 用 PutAsync 新建 A/test=[7,0,255,128]，对同一 ETag 的 Get 同传 Offset=1、Length=2，另发错误标签 stale。返回命中 Size、读出长度、两字节与旧标签 HasBody，实得 `4|2|0|255|False`。/negative 用一项 `new CfQueueSendRequest { RawJsonBody="[0,255,128]", ContentType="bytes" }` 调 SendBatchAsync，被拒且 R 内无消费记录。/send 调 SendBytesAsync([1,255,128])，消费入口每次用 BodyBytes 写长度、三字节和 Attempts，第一次 Retry(0)，下一次 Ack。四秒后读回 `3|1|255|128|2`。Test.wasm 为 609001 字节，SHA-256 `dfc3dd062fcb2d6effb14402b6dd828b500f0e97b0f2dff3a307f7d4238fefc4`。只证明此输入，不能据此给异构消息签收。
2. 独立副本直接对 CfDurableObjectStorage 调 TransactionSync 和 Kv、CfR2Bucket 调 CreateMultipartUploadAsync、CfR2ObjectInfo 读 Range，四处均 CS1061。命名空间 GetByName("a","enam") 为 CS1501。CfR2PutOptions 初始化 OnlyIf 为 CS0117。更新 SDK 若任一处改为可编译，重新验证原生语义及裁剪后实物，不能直接提升资格。
3. Cell 用 GetByName("a") 向固定路径 POST 一个字节，借用 State.Storage.Handle，通过 sharpflare.host 的三个同步导入 transact(storage,mode)、peek(storage,key)、put(storage,key,bytes) 及一个同步导出 edge_apply(mode) 测试跨边界回调。以独立探针入口组合 SDK 宿主与下列测试逻辑，entry 只取本实例导出。mode=2 仅读；其余先读 op，已存在返回 3，否则依次写 v=[7,128,255]、op=[1]。mode=1 返回 −1，其他写返回 1。POST 回复三个字节分别为事务结果和 v、op 首字节，缺失按 0。顺序访问 bad、read、ok、duplicate，实得 `0|0|0`、`2|0|0`、`1|7|1`、`3|7|1`。停止 Wrangler 后沿用状态重开，read 为 `2|7|1`。Test.wasm 100284 字节，SHA-256 `9390fe327d73cb619091728d3908089864882a731cd5515b5e862dff64c22710`。

```js
function transact(storage, mode) {
  const abort = new Error("injected");
  try {
    return storage.transactionSync(() => {
      const result = entry.edge_apply(mode);
      if (result === -1) throw abort;
      return result;
    });
  } catch (e) {
    if (e !== abort) throw e;
    return 0;
  }
}
```

上述顺序探针临时组合生成的 shim 副本，未验证并发回调注册、调用代隔离、托管异常透传、完整字节往返和云端故障。正式桥通过受审清单一次组合，禁止发布实验脚本。M4 独立比较每组还原图、模块、支持脚本、运行资格与许可文本。NetWasm.Sdk、Toolchain、Compiler.Tasks、Hosting.Build、Runtime.Pack 和 HostTools.osx-arm64 0.17.1 的 nuspec 引用 LICENSE.txt，逐件与源许可清单核对；App.Ref、App.Runtime、Ref、Hosting 和 Runtime.Wasm32 标 MIT，不能由此推断 SDK 的权利。撤销编译或分发资格时分别阻止构建或发布，保留已经核实且仍有权使用的版本。

## M4 · 发布证据和撤回

归档 `artifacts/framework/<sha>/wasm/M4/<lane>/`。每个键分别存储完整输入摘要、失败日志摘录、警告、API 差异、调用/清理计数、包清单和性能报告。手写及框架两端同负载采集原始 wasm、JS、整体压缩体积、冷启动、p50/p95/p99、吞吐、CPU 与等待时间、线性内存峰值、GC 及跨桥复制字节。缺失观测记 unavailable。先验正确性通过再比较性能，预算按共同门禁。只有相同公开发行包通过 W1–W6、W8、真实绑定、许可和预算后才能独立提升该能力。启用订单入口时另须 W7。模拟缺失资产时必须恢复上一完整清单，在新实例重放只读校验，禁止自动重发未知写入。

### W6 判定器与回退演练

在 `tests/wasm/assets/QualificationTests.cs` 以运行时输入证明原件 A 的 fetch 实际调度导入 f 一次，记录真实签名。固定判定器夹具取 f(i32)→i32，另在每个目标用真实可达导入做同等单点变更。每份以 A 重新复制，保持 guest 有效，记录独立摘要和父运行。依次删除宿主 f、仅改声明为 f(i64)→i32、仅改为 f(i32)→i64、仅替换旧 JS。依次断言缺导入、参数类型不符、结果类型不符、脚本摘要不符，四份均 Blocked、测试写入 0。忽略返回类型或只查 JS 形参数量的变异判定器必须被检出。

M1 先冻结 Design W6 宿主全量表和四个单点变更。M2 对 W1 原件额外核对 33 行，`sharpflare.host.resCreateText` 行必须是 (i32,i32,i32,i32,i32)→i32。先以宿主声明逐项检查 guest，再核对脚本和表的摘要，变更副本必须保留精确失败位置。仅移除 result 比较的错误实现即使最终报摘要错误也算失败。用恢复后的配套脚本重验，M3 才跑真实绑定。

取旧 JS 副本 B，与 A 分别按 AB 和 BA 次序归档，指定同一完整证据集合查询。其余必测项齐全时均为 A Local、B Blocked。A 的 DLL 变更一字节并据实登记新摘要但无运行的 D 为 Unknown，沿用 A 的清单冒充则 Blocked。移除任一负例或换错父运行，不能授予 Local。原件通过发布校验但未启动时为 Built，真实 workerd 正反例齐全为 Local。移除远端测试权限后只将 remote 行记为环境阻塞、Unknown。用同工具同版本替换一个 DLL 字节时必须重新计算清单摘要，禁止沿用旧资格。关掉 GC 计数源时该值为 unavailable，仍检查峰值和在途读数。缺少必须证明的释放计数时禁止提升。

回退夹具先断开候选入口，恢复旧 wasm、JS、绑定清单和包锁整套，再以旧实例之外的新实例运行 W1、W3 和受影响模块只读验证。只替换 wasm 但保留候选 JS 必须在调用前失败。启动成功后对未决操作按原键核对，不触发第二次写入。每次记录环境键、输入与证据摘要以及旧部署恢复结果。

### W7 · 复用订单业务入口并验证实际 Worker

1. M1 按 CF16 冻结 `tests/wasm/consumers/Shop/` 的声明、引用表与预期。联合 W7 用实际 worker starter 生成应用。分别记录 Business 目录逐文件摘要、实际 Compile 项、角色及包引用。只允许宿主配置、SDK、入口适配器和平台依赖有差别。先用托管 app、worker 切片运行 [CF16](cloudflare.md)，记录 A 读 o1 长度 3、B 缺失、取消无串扰。托管通过后仍须对每个发布列重放。
2. M2 先用手写最小入口，联合 W7 再用真实模板，按 W1/W2/W8 在独立目录用 net10.0-netwasm 的 Release 配置构建。检查 build/worker 下 shim.mjs、sharpflare-manifest.json、实际模块、匹配的运行支持文件及完整导入导出。检查业务目录无厂商依赖，删除 Compile 链接改引 Shop 应报 CS0122，独立复制业务即使结果相同也因来源不符拒绝，删除模块后禁止上传。
3. M3 每个可运行列使用独立本地状态目录，在隔离夹具预置 A/orders/o1。由已发布入口发起授权后的查询。检查请求最终值、A/B 真实键、活动句柄数回零和事件释放次序，替换一次绑定槽后旧代不能访问。F11 再为通过创建资格的独立候选运行 [P9](providers.md)，只读版本不发测试写。原生 JavaScript 对照不计入任一 C# 列。
4. M4 用 W6 判定器核对本地原件，F26 另核对上传候选与远端实物，部署记录只取同一原件。云端在隔离资源重跑只读检查与获准操作，确认响应、直接端口基准、桥调用数、峰值及压缩后总大小。模拟回退到上一完整身份后再读 o1，确认未重发写、未跨目标复用证据。缺远端证据只保留本地结果。

W10 固定每件原件的来源、可执行权利、运行和分发证据。没有本机锁、同版本完整证据或远端批准时保留阻塞。仅使用上游行为，不将第三方测试和工具打入 Kx。

### W10 发布前核验

还原时以平台锁文件与 project.assets.json 的每个库为准，分别输出 id、版本、RID、来源提交、nupkg SHA-256、nuspec 许可声明、压缩包内所有 LICENSE、NOTICE 和 COPYING 文件名及摘要。展开本机工具、编译器、运行归档和最终发布目录，逐项追到来源及授权，保留工具专用与随产物分发两列。仅按顶层 SPDX 过滤不足以放行。换一个 RID 必须重做。缺包、锁外资产、漏通知、未批准条款或 AGPL 命中均拒绝。研究用源码不得进入产品依赖树。

本地 osx-arm64 探针有 13 包。SharpFlare 两包对应 88b9809fc8d9d5eebc8f53dede2d2a9756c38941，NetWasm 十一包对应 6bb456bed8b27139718147b1a163290faddedbbb。对 Compiler.Tasks、Hosting.Build、Sdk、Toolchain 的根 LICENSE.txt 逐一验 SHA-256 为 eed60aed605c4cb1c25146368708700a85dadd2981c16dec8f03f77761bf741e。HostTools 的组合文本、Runtime.Pack 内组件分开检查。按 [NetWasm 授权范围](https://github.com/zion-sati/NetWasm#licensing)分别归档组织资格或协议、外包双方、生成物和托管编译场景的审阅结论与有效期。模拟把 SDK 误标 MIT、漏掉工具、把 30 天评估作为商用依据及用内部许可开放第三方编译，四项都必须阻止发布。

## 上游行为与实施映射

唯一主参照为 SharpFlare 0.2.1 的 [GenerateSharpFlareWorkerTask](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare.Sdk/Tasks/GenerateSharpFlareWorkerTask.cs) 与 [任务回归套件](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/GenerateSharpFlareWorkerTaskTests.cs)。沿用其入口生成和产物检查，增加实际选中 DLL、异步结算、构建锁和独立消费者验证。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [SharpFlareEntrypointGenerator.Initialize](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare.SourceGenerator/SharpFlareEntrypointGenerator.cs#L83) | [Worker_FetchOnly_EmitsOnlyFetchExport](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/SharpFlareEntrypointGeneratorTests.cs#L120) | `tests/wasm/consumers/` 的 FetchAsync 保留同一输入。将最小入口扩为可取消枚举、Memory 切片和静态元数据消费者。 | W1 首值 9007199254740993，取消为真，切片绝对位置 2 值 9，长度 2。 |
| 2 | [GenerateSharpFlareWorkerTask.Execute](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare.Sdk/Tasks/GenerateSharpFlareWorkerTask.cs#L32) | [Execute_SecondRunWithIdenticalInputs_DoesNotRewriteShim](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/GenerateSharpFlareWorkerTaskTests.cs#L231) | `tests/wasm/assets/` 复用按内容比对的规则，另比较引用与运行时 DLL、生成文件和额外 handler。 | W2 两次 shim 摘要相同，fetch-only 不含 queue、DO。 |
| 3 | [NetWasmSdkReportHostLockFileMigration](https://github.com/zion-sati/NetWasm/blob/6bb456bed8b27139718147b1a163290faddedbbb/src/NetWasm.Sdk/Sdk/NetWasm.Toolchain.targets#L155-L163) | [HostToolsFollowThePortableSdkRuntimeIdentifier](https://github.com/zion-sati/NetWasm/blob/6bb456bed8b27139718147b1a163290faddedbbb/tests/NetWasm.Sdk.Pack.Tests/SdkToolchainContractTests.cs#L313-L336) | 在测试宿主按 RID 查找并独立核验锁。 | W8 缺当前主机的锁时禁止生产构建，双开关还原触发 NWSDK043。 |
| 4 | [GenerateSharpFlareWorkerTask](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare.Sdk/Tasks/GenerateSharpFlareWorkerTask.cs#L112-L147) | [Execute_AllHandlersAndDurableObjects](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/GenerateSharpFlareWorkerTaskTests.cs#L84-L150) | 测试从生成入口延伸到两次真实异步请求、交错与重复回调。 | W3 B 交付一次，A 晚回调不得交叉写入，活跃句柄回到 0。 |
| 5 | [SqlParameterSerializer.SerializeParameters](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare/Internal/SqlParameterSerializer.cs#L14) | [SerializeParameters_SafeVsUnsafeIntegers_Preserves64BitPrecision](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/SqlParameterSerializerTests.cs#L42) | `tests/wasm/interop/` 从输入编码扩到真实 SQL 投影回读，追加切片和非有限数值。 | W4 精确回读 2^53+1 或在有损路径拒绝，NaN 不发送。 |
| 6 | [CfDurableObjectStub.FetchAsync](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare/Bindings/CfDurableObject.cs#L243-L264) | [testDurableObjectWorker](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/run-integration-tests.mjs#L290) | 比对真实入口，增加代号校验、强制重建和中断读取。 | W5 旧句柄零访问，背压时未结算读至多 1，重建后仅读已提交状态。 |
| 7 | [ExtractWasmExportNames](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare.Sdk/Tasks/GenerateSharpFlareWorkerTask.cs#L414) | [CollectSharpFlareWasmExportsTask_ExtractsOnlyDefinedSharpFlareFunctions](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/GenerateSharpFlareWorkerTaskTests.cs#L327) | `tests/wasm/assets/` 除导出名外核对 import、函数签名和 JS 文件集，按能力键独立判定。 | W6 / F26 缺导入、错参数、错结果和残留旧脚本均阻断，测试写入 0 次。 |
| 8 | [GenerateSharpFlareWorkerTask.Execute](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare.Sdk/Tasks/GenerateSharpFlareWorkerTask.cs#L41-L75) 和[输出清单](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare.Sdk/Tasks/GenerateSharpFlareWorkerTask.cs#L120-L147) | [Execute_FetchOnly](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/GenerateSharpFlareWorkerTaskTests.cs#L160-L180)、[Execute_MissingWasmFile](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/GenerateSharpFlareWorkerTaskTests.cs#L218-L228) | 编译相同 Business 输入，发布检查实际清单和能力，拒绝用旧 shim 补缺 | W7 仅 fetch，缺模块时部署次数 0，A 查长度 3 且 B 缺失 |
| 9 | [ExtractWasmExportNames](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare.Sdk/Tasks/GenerateSharpFlareWorkerTask.cs#L414) | [CollectSharpFlareWasmExportsTask_ExtractsOnlyDefinedSharpFlareFunctions](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/GenerateSharpFlareWorkerTaskTests.cs#L327) | 按入口核验最终导入与生成绑定，分离 SQL 和普通 Worker 的能力清单 | W9 |
| 10 | [QueueAsync](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare.SourceGenerator/SharpFlareEntrypointGenerator.cs#L466-L485) | [Worker_AllHandlers](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/SharpFlare.Tests/SharpFlareEntrypointGeneratorTests.cs#L173-L203) | Bindings 只保留两个处理器，并用真实消息验证生成入口。 | W10 首投重试后收到第二次。 |
| 11 | [queueSendBatchJsonAsync](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare.Sdk/runtime/sharpflare-host.mjs#L611-L653) | [testQueueWorker](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/run-integration-tests.mjs#L328-L350) | 分开验证 JSON 路径、单发字节与原始批次。 | W10 普通数组不作为 bytes。 |
| 12 | [GetByName](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/src/SharpFlare/Bindings/CfDurableObject.cs#L87-L103) | [testDurableObjectWorker](https://github.com/sebastienros/SharpFlare/blob/88b9809fc8d9d5eebc8f53dede2d2a9756c38941/tests/run-integration-tests.mjs#L290-L323) | Cell 另试同步回调，并重启后强读。 | W10 首次回滚不留值。 |
| 13 | [RID 锁](https://github.com/zion-sati/NetWasm/blob/6bb456bed8b27139718147b1a163290faddedbbb/src/NetWasm.Sdk/Sdk/NetWasm.Toolchain.targets#L155-L163) | [HostToolsFollowThePortableSdkRuntimeIdentifier](https://github.com/zion-sati/NetWasm/blob/6bb456bed8b27139718147b1a163290faddedbbb/tests/NetWasm.Sdk.Pack.Tests/SdkToolchainContractTests.cs#L313-L336) | 核对两个独立应用的目标锁与实际解析包。 | W10 换错锁先失败。 |

第 1 步固定输入后，2、3、4、5 可并行。第 6 步逐列等待 2–5 相应正例，第 7 步封存每列的通过或拒绝记录。失败列回退至最后已通过的完整工具清单，已停止支持的列保留阻塞状态，不跨列重发写入。

第 8 步先独立验证模板声明和负例，基础端口完成后再运行真实消费切片。原生对照与发布的 Worker 产物单独留证。
