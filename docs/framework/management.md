# Cloudflare.Management · 只读管理客户端实施

CM01 / F39 · 运营人员在无 Worker SDK 的受信宿主按授权翻页，权限撤销时阻止下一次请求且保留上一次完整目录。原 CF5、CF10–CF15 连同对应测试只在本模块交付。用 `python3 eng/ci/schedule.py --module management` 查看独立开工边。

**E21 业务入口。** 独立运行 `dotnet kx new Inventory --starter minimal`，进入 Inventory 后恢复本地工具，在应用工程只额外安装 Kx.Cloudflare.Management，在 `tests/app/Slice.csproj` 用受控授权和离线传输运行 `dotnet kx build` 与 `dotnet kx test-slice app`。核对 app 切片只列静态操作和数量。释放后用相同输入从头读取，不得从半页续传。单包实验另用空白消费者，防止模板依赖掩盖缺包。

## M1 · 固定入口与拒绝矩阵

CM02、CM03 冻结现有 WorkerSample、UsageLine 与 UsageReport 字段，不增加凭据或端点。手排两份相同计量值、一次更正、近实时空样本和延迟补到的聚合结果。组合代码仅在操作者宿主，不使产品包引用 Usage 或日志归档。

1. 在 `src/Kx.Cloudflare.Management/` 建立 Contracts.cs、Grants.cs、Errors.cs，冻结 Design 的签名、七项静态操作和各自路径、范围与失败通道。只引用 Core。测试放入 `tests/Kx.Cloudflare.Management.Tests/`。只冻结接口替身与单页调用者的签名和手工预期，不等 Core 产物。M2 引真实 Core 做本地实现，独包实编留给 M4 的 PK 消费者。
2. `GrantTests.cs` 注入可撤销的 IManagementGrants。禁止其他平面、重复键和歧义槽。无操作资格为 unsupported，非本资源为 denied。错 zone、跳转地址、未知查询键、缺令牌、过期及取消的发送计数均为 0。校验 REST、分析没有公开的任意 URL 或查询执行器。
3. 在 `Fixtures/` 每项保留脱敏原始请求和响应字节、时钟、授权调用序列、解压字节和预期。默认无网络，M2 起独立进程编译和运行。禁止从开发者环境自动读取凭据。

## M2 · 默认传输与各资源独立开发

先以替身并行开发 `ManagementTransport.cs`、`EnvelopeReader.cs` 与 `BucketAdmin.cs`。使用内部 HttpMessageHandler 测试接缝，生产工厂构造受限客户端。校验重定向、gzip 首个超限字节、读取中取消、30 秒传输超时与更短调用截止、失效凭据和同一进程 A/B 交错，断言请求凭据彼此独立，每次响应只释放一次。401、403、429 与 5xx 先按状态裁决，错误正文不反序列化。不得向调用者回传原始异常。传输超时报 cloudflare.transport，调用自身到期保留 Core 截止错误，退出后挂起计时器和在途读取均为零。独立服务消费 Resilience 的重试测试只在组合项目执行。

* 管理组 CF5 用受控响应重放空页后有游标、特殊字符 cursor、无 name、重复游标、错误 success、401、429、503 及返回前取消。仅可推进合法下一页，禁止泄露原始响应或令牌。header 为 Retry-After: 3 时返回 ManagementException 且 RetryAfterMs=3000，客户端不自动再次发送。F39 外的可选 Resilience 组合夹具使用 ReadOnly、MaxAttempts=2、TotalMs=5000、MaxDelayMs=4000、IJitter.Next 恒为 0，首轮立即返回可重试的 429，第二轮立即成功。只改父截止使首轮后余量为 2500、3000、3500 ms，实际发送分别 1、1、2 次，前两组不等待，末组先释放首响应，等待整 3000 ms 后再授权。去掉预算比较必须检出。HTTP-date 已过期取 0，非法值返回 null 并关闭重试。确认管理包单独消费无需 SDK。

### CF5 管理协议具体向量

在 `tests/Kx.Cloudflare.Management.Tests/Fixtures/v1/` 固定请求路径、响应原始 UTF-8 和预期。账户输入 32 个大写 A，limit=2，cursor 为 `a+/%你`。传输端应只收到一次 `/accounts/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/r2/buckets?per_page=2&cursor=a%2B%2F%25%E4%BD%A0`。首个成功响应如下。

```json
{"success":true,"result":{"buckets":[{"name":"a","storage_class":"Future","extra":{"v":2}},{"name":"b","location":null}]},"result_info":{"cursor":"x","is_truncated":true},"errors":[]}
```

1. 预期 (a,null,Future)、(b,null,null) 及游标 x。未知结构 extra 完整跳过。将 storage_class 换为 storageClass 预期 null。将 success 换成字符串 true、在 name 后加重复转义键 `n\u0061me`、在 JSON 尾附加对象、添加非法 UTF-8、注释或未配对代理项时拒绝整页。每次仅改一个变量。
2. 用空白填充到 1,048,576 字节仍通过，再加一个字节必须提前关闭响应。深度 32/33、每对象 128/129 字段、游标 4096/4097 字节分别通过/拒绝。输入 x→y→x 在第三页交付前终止。is_truncated=true 且无 token 为错误。第二次读取前取消时不派发，已打开响应只释放一次。
3. 相同 body 改 HTTP 为 403、429、503，按状态分类。200 且 errors 非空不交付 buckets。429 的 Retry-After 分别输入十进制 3、等于当前时刻的 HTTP-date、超出 Int32 毫秒范围的秒数、负数，等待值分别 3000、0、2147483647、null。断言外部错误不含供应商错误原文。

### CF10–CF15 管理端独立验收

M1 先冻结 ResourceAdmin、WorkerAnalytics 的 DTO 与两类 transport，在 `tests/Kx.Cloudflare.Management.Tests/Fixtures/` 按 CF 编号分别存放原始请求、响应及预期。M2 复用 CF5 的 UTF-8、状态和限流规则，按以下文件并行实现。M3 合并只读消费者，分别用缺权限、拒绝、空数据、格式漂移和正常响应验收。每项先用离线夹具，远端仅在有授权的专用账号单独验证。

1. CF10 `ResourceAdmin.Dns.cs`。zone 传 32 个大写 A，精确断言 GET 小写路径和 page=1、per_page=50。返回 50 项，第二页 1 项，首条 TXT 的 ttl=1 保持原值，敏感 content 不进 DTO。第二页复制首项 ID、count 不符或 total_pages 缩水须拒绝完整快照。重复页不得发第三次请求。
2. CF11 `ResourceAdmin.Routes.cs`。同 zone 下分别返回带脚本和无 script 的两条记录，两条都保留，第二条 Script=null。只发 1 次 GET，不附 page；对 CF11、CF15 各在合法结果上省略 result_info 或给 {}，均通过。改为 null、[]、{"next_token":"x"}、{"page":1} 各报 cloudflare.malformed，交付 0 行。加普通未知字段仍成功。修改 scope 到另一 zone，拒绝且零 I/O。
3. CF12 `ResourceAdmin.Access.cs`。只允许账户路径，拒绝非清单账号；类型 future 和缺 domain 保留原始类型及 null。注入 policies 和 canary 凭据，响应对象、日志与诊断均不包含此内容。403 返回 cloudflare.denied，禁止请求更高权限或切换 zone 重试。
4. CF13 `ResourceAdmin.Rulesets.cs`。根 result_info.cursors.after 给出 `x+/`，下一请求必须含 `cursor=x%2B%2F`。三条 phase 分别为自定义、托管、future，原始元数据三项，WAF 视图两项。未知 kind 不推断启用，重复 token 不交付快照。另测 HTTP 200 但 result 不是数组，拒绝而不转换成空清单。
5. CF14 `WorkerAnalytics.cs`。固定账号、脚本及 [1000,2000) 毫秒，断言 POST /graphql、四个独立变量、上界为 1999。第一次 100 条触顶，拆成 [1000,1500)、[1500,2000)，各返一项，预期 3 次查询、按时间顺序 2 项。未知状态保留。错误数组与部分 data 同时出现时交付 0 项。单毫秒仍饱和时停止，不把样本写入 Usage。
6. CF15 `ResourceAdmin.Usage.cs`。授权夹具请求 2025-05-01 到 2025-05-31，额外一天零 I/O。相同单位分别传入 0、缺失、0.125 和 9007199254740993，预期保留精确数字文本或 null。另给出同一维度、数量均为 9007199254740993 的三行，(ChargeCategory,ChargeClass) 依次为 (Usage,null)、(Future,null)、(Usage,Correction)。UsageReport.Importable 仅第一行，Review 后两行按序保留原类别和数量文本，不覆盖旧项。删除末条类别应整份失败。未启用 Alpha 的配置在派发前拒绝，远端 403 单次拒绝，不返回部分报告。不得发起 POST 成本查询或拼造账单。

CF10–CF15 使用不同的凭据句柄，混入 Worker env、执行未注册的 Hyperdrive 或专业处理、将 AI Search 请求误送 Vectorize、经管理 HTTP 代理工作流时要求零派发。每个向量记录路径模板、操作、授权范围、页数和拒绝码，日志不得包含真实路径参数、脚本名、账户用量与凭据。任一资源资格失效只关闭对应操作。

CF15 无独立明细时即使 Importable 非空也只显示，导入写入 0。联合应用另用同账户、同 SourceId 的两条完全等值明细，原行键 L1、L2，给定可精确计量的同一窗口。预检后两条各记录一次，换序重放各为 Duplicate。任一行号缺失、重复、来源变成临时下载号或子键超限，整批转复核，零写。缺行时不能按数组顺序补键。

**CM02 ActivityScopeTests.cs。** 用 CF14 的固定查询在同一脚本和 UTC 分钟返回 ok 请求 2、子请求 3，另一个未知状态请求 1、错误 1、子请求 0。显示两个分组，禁止显示为六个计费请求。先返回空数组，下一次才有样本，前次保持未知。脚本名、账户和伪造的敏感字段 canary 不出现在日志。CF15 桩只给 Billing Read，反向去掉 analytics.workers 权限，不得通过日量取得活动读权，换权限后同理。第二个二分窗口撤权，完整活动交付数为零。

## M3 · 撤销、分页和组合故障

1. CM01 在 `InventoryTests.cs` 预置已发布旧目录。新扫描首个 R2 响应含桶 a 与 cursor=x，下一次 Move 前撤销授权。预期两次授权、一次 GET、一次响应释放、第二页 denied，旧目录仍可读。重新授权后从无游标开始，读 a、b 两页，替换一次且临时集合清空。重放跨页重名的桶、回环游标、中途取消、break 各不得发布前缀。提前 break 仅一次授权一次发送。管理客户端不加载 Worker 资产。M3 移除 Runtime 和 CF9 证据仍能独立运行。
2. CF10/12 在 `ResourceAdmin.ScanTests.cs` 对 AllDnsAsync 和 AllAccessAsync 分别返回两页。首 50 条 ID 为 d01..d50，末页为 d51，page 为 1、2，per_page=50，total_count=51、total_pages=2，预期按顺序交付 51 条且仅两次 GET。第二页 total_pages 改 1 或删 d51 且仍声明 count=1，分别得到 cloudflare.malformed。仅改 d51 为 d50 得 cloudflare.cursor。去掉两页 total_pages，改为首 49 条、末 2 条，仍读满 51。两次并发扫描不得共用已见 ID 表。累积解压 8 MiB 加 1 字节时拒绝全表，禁止交付前缀。
3. CF14 使用可控时钟的离线数据验证二分，首次正好 100 行是触顶信号，不加入结果。改用 [1000,1128)，宽度大于 2 ms 返回 100 行，其余叶仅一行，时间为左端。完整树需 127 次，左子树未完就耗尽额度，必须恰好发送 63 次，第 64 次不发送，cloudflare.cursor 且交付零项。对照 [1000,1064) 恰好 63 次、32 行成功，单毫秒饱和单独拒绝。真实授权查询使用实际保留期内的一小时，账号和脚本来自测试部署，不能用离线的 1970 年窗口证明服务支持。缺适用数据时空响应只验证协议，非空样本与分页能力保留未验证。

4. 对 REST、GraphQL、Usage 分开统计凭据查询、实际发送、重试和关闭次数。切断每条路径后，其他已授权路径应能继续读取。以无授权账号、空响应、格式漂移和判定时授权刚失效复验七个操作。

**CM03 DailyEvidenceTests.cs。** 用独立管理消费者在 UTC 日界前后读取两行普通 Usage，值各 3，另有 ChargeClass=Correction 一行 1。Importable 两行、Review 一行，保留原序，不求净数。单独账户量 3 对照两个调用的合计 3，管理端输出 3，绝不追加为 6。把单位换成未知、时段错一天、缺数量、给相同 Ray ID、带 CPUTimeMs 和可疑原始日志字段，均不得生成调用明细。把 9007199254740993 的根信封附上非空 result_info，须整批拒绝；去掉该对象则数量原文完整。第二次取数后、视图交付前撤销其中一项授权，或在临时落盘后崩溃，合并视图交付 0，旧目录未动，重新获取授权再从头扫描。用例由管理测试桩承担，无实际日志或计量 SDK。

**2026-12-24 本地对照。** 用 Bun 1.4.5 运行 `bun management.ts`。在 v7.5.0 源码目录旁直接导入 src/index.ts 的默认客户端，注入本地 fetch 替身、占位凭据、maxRetries=0，按 CF15 日期 2025-01-01 至 2025-01-03 请求一次。替身回传 result 中一个 ConsumedQuantity 数字 9007199254740993 和非空 result_info.next_token。先取 asResponse 的克隆文本再等待类型化返回，前者两字段完整，后者数值成为 9007199254740992，且只有 result。由此固定原始响应、严格分页和精确数字要求。仅验证该客户端的剥壳及数字行为，未跑联网测试、产品或真实管理 API。上游 cloudflare-typescript 根 LICENSE 和 package.json 均为 Apache-2.0，只参照行为，禁复制或再分发。

### 联合验收（独立阶段外）

仅 F39 / E21 在 `WorkerInventoryTests.cs` 比较管理应用和 CF9 的独立最小 Worker 端口还原清单。给管理面 r2.buckets.list 不授予运行时 r2.get，反向也不能推得管理授权。R2 首、次页分别给桶 a、b，均给游标 x，断言两次 GET、零第三次 GET、零写、只向枚举者交付首个候选页、完整目录替换次数 0，终止码 cloudflare.cursor。在隔离 Worker 清单副本中分别直接加入管理依赖和经一个测试包间接引入，闭包差异都必须命中 Kx.Cloudflare.Management，启动及部署次数保持 0。恢复清单重验通过。只消费 `PK.Cloudflare.Runtime` 侧证据，不对 N/C 增加管理包或远端要求。

## M4 · 独立打包与回滚

M4 的 CM02、CM03 继续走独立 M/A 宿主，F39 与 E21 不依赖真实日志、计价或 Worker 部署。仅 E26 的外部核对宿主另按权限读日量，与独立调用清单和已出具账单对照，缺权限标明缺口。不得把管理包放入 N/C 部署。

PK 仅还原管理包及真实 Core，实编接口替身及只取 BucketPage 的调用者，强引 Worker env 和运行时类型分别失败。独立消费 nupkg，M 和 A 分别运行全套离线向量，记录依赖闭包、发布大小、每页分配、最大在途请求数和失败后的活动响应数。每次扫描同时在途最多 1 个请求，终止后为 0。增量打开一个已取得明确权限的测试资源，使用只读凭据单独确认响应形状，证据仅留静态操作、版本、范围类别、状态和计数。缺少授权时保持该操作未验证。回退时先撤销操作并等待当前响应关闭，再恢复上一版包和通过验收的授权清单。归档 `artifacts/framework/<sha>/management/M4/`。禁止把离线覆盖率折算为生产访问资格。

**本地协议探针。** SDK 11.0.101、net11.0、默认 apphost、隔离本地 NuGet 源。按包图打空壳，只引用管理包时仅还原管理包与 Core，引用运行时类型报 CS0246。对 CF5 字节用 JsonDocument 对照 Utf8JsonReader，仅读 result 找不到 result_info，DOM 查重名 name 与 n\u0061me 返回后者，逐对象验证解码键能拒绝。cursor 编码结果为 `a%2B%2F%25%E4%BD%A0`。CF15 的 9007199254740993 经 double 得 9007199254740992，保留原数值文本可无损读取。实验不包含真实访问或 NativeAOT 发布。

## 上游行为与实施映射

主参照为 Cloudflare TypeScript v7.5.0 的资源路径和 DTO，Workers 分析补看 Wrangler 的固定 GraphQL 传输。先完成第 1 行的公共响应与分页，2–7 由各资源负责人并行。上游跳过的用例仍须在本模块离线实测。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [BaseBuckets.list](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/src/resources/r2/buckets/buckets.ts#L134-L149) | [buckets.test.ts 的 list 用例](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/tests/api-resources/r2/buckets/buckets.test.ts#L54-L79) | `BucketAdmin.ListAsync` 保留完整响应分页信息。上游 list 标为 skip，必须运行本页独立协议向量。 | CF5 未知 storage_class 保留 Future，重复 name 键拒绝，429 等待值 3000 毫秒。 |
| 2 | [BaseRecords.list](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/src/resources/dns/records.ts#L109) | [records.test.ts list（skip）](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/tests/api-resources/dns/records.test.ts#L99) | `DnsAsync` 按页读取，增加重复与 TTL 边界，省略记录内容。 | CF10 两页得到 51 项，重复 ID 阻断。 |
| 3 | [BaseRoutes.list](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/src/resources/workers/routes.ts#L76) | [routes.test.ts list](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/tests/api-resources/workers/routes.test.ts#L74) | `RoutesAsync` 沿用 SinglePage，保留无脚本的路由。 | CF11 单次请求得到两条，缺脚本返回 null。 |
| 4 | [BaseApplications.list](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/src/resources/zero-trust/access/applications/applications.ts#L200) | [applications.test.ts list（skip）](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/tests/api-resources/zero-trust/access/applications/applications.test.ts#L127) | `AccessAsync` 固定 account 范围，授权和应用枚举分离。 | CF12 新类型原样保留，403 无跨范围重试。 |
| 5 | [BaseRulesets.list](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/src/resources/rulesets/rulesets.ts#L151) | [rulesets.test.ts list（skip）](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/tests/api-resources/rulesets/rulesets.test.ts#L49) | `RulesetsAsync` 仅查 zone，使用原始响应 after，拒绝 SDK 未约束的任意结果形状。 | CF13 WAF 视图两条，未知 phase 保留，循环游标报错。 |
| 6 | [fetchGraphqlResult](https://github.com/cloudflare/workers-sdk/blob/ba7384c8d0f4706e5e7ef8543994bd258884ee2f/packages/wrangler/src/cfetch/index.ts#L51) | [默认 graphql 端点](https://github.com/cloudflare/workers-sdk/blob/ba7384c8d0f4706e5e7ef8543994bd258884ee2f/packages/wrangler/src/__tests__/fetch-graphql-result.test.ts#L12) | `WorkerAnalytics.ReadAsync` 只允许固定只读查询，补充分窗和部分错误拒绝。 | CF14 三次请求返回两个样本，含 errors 时零交付。 |
| 7 | [BaseUsage.getAccountUsageV2](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/src/resources/billing/usage.ts#L110) | [usage.test.ts getAccountUsageV2](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/tests/api-resources/billing/usage.test.ts#L101) | `UsageAsync` 保留原数字文本，限定获准账户，不映射成本。 | CF15 31 天通过，32 天零派发，大整数文本不变。 |
| 8 | [BaseUsage.getAccountUsageV2](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/src/resources/billing/usage.ts#L87-L119) | [rawResponse](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/tests/api-resources/billing/usage.test.ts#L89-L100) | 保留整份响应和原计量文本，不从每日计量回推单次调用。 | CM02 活动与账户日量独立授权。 |
| 9 | [ChargeClass及ConsumedQuantity](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/src/resources/billing/usage.ts#L707-L717) | [日期参数](https://github.com/cloudflare/cloudflare-typescript/blob/a676afa514671711518f0d45421f65f9091d26a2/tests/api-resources/billing/usage.test.ts#L102-L108) | 上游仅演示调用，Kx 增加更正、精度与拒绝半份结果验证。 | CM03 两条普通和一条复核，非空分页拒绝。 |
