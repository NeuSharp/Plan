# Providers · 实施和 TestSpec

从 Plan 使用 `python3 eng/ci/schedule.py --module providers` 查看文档依赖。以下为产品实施阶段的测试规格，不使用任何生产 bucket。

## M1 · 静态契约

* 按 Design 的 `providers.md` 独立冻结 `src/Kx.Providers/Contracts.cs`。适配组另读 `cloudflare.md` 的公开对象端口，`src/Kx.Cloudflare.Runtime/R2.cs` 由 Cloudflare 组独占。主包不依赖运行时或传输。按顺序、异常、释放和传递长度写独立调用轨迹，两个实现都必须消费相同的输入。
* 在 `tests/Kx.Providers.Tests/` 准备有条件写与仅有读取的两种对象仓库替身。对象键 k，相同资源名 data，租户 a/b，记录每次 I/O。先构造零长度对象、存在且条件不满足、键不存在、未知提交等不同状态。F11 分别冻结第二片为中间片和第二片为尾片的两种取消点。

P11、P12 在 `src/Kx.Providers/Multipart.cs` 固定扩展声明，冻结单写者检查点、状态转换、拒绝与确认字节。以独立记录器生成每一片的首尾、原长度、片号和两个不同上传标识。不安装 Runtime 即可构造输入。

## M2 · 独立实现

只装 Providers 与真实 Core。P2、P3 在主包以手写 IObjectStore 演练下列结果和调用方所有权，不编译适配器、不伪造同名 Runtime。

1. P1 在 `ProviderMap.cs` 按已验证上下文查精确二元键。A、a、B、b 分别断言大小写、未登记和租户隔离。让 a 的请求重用 b 的 store，拒绝且零访问。含前缀的键长度 1024 字节通过，1025 拒绝，中文按 UTF-8 算。路径 ../k、非法长度、过期上下文不得进入 SDK。
2. P2 在记录器上 按能力转换，写入 [0,1,2,3]，Range(1,2) 得 [1,2]，Range(3,2) 得 [3] 后正常 EOF，Range(4,1) 报 providers.range。相同参数分别改成对象缺失、错误 ifMatch、断线、普通 invalid，预期 Missing、PreconditionFailed（Info 有值且 Body=null）、providers.transport、providers.invalid。每次只发一次 Get，Head 和回退均为 0。桥不能确证无交集时 Range 关闭，读源前报 providers.unsupported。错误 ETag 的 Get 只给 metadata，错误 ETag 的 Put 不改对象。零长度正确匹配返回 body，缺失返回 Missing。关闭条件写能力，断言没有 HEAD/PUT 回退。
3. P3 在手写存储上模拟取消、EOF、清理和提交之后丢回执，返回 Unknown，后续不重试也不 Delete。跨请求传输被拒绝，清理另抛异常时仍保留首个原因。源和目标释放次数分开断言。
4. P4 在 `ObjectListings.cs` 重放三页，第一张不满 limit，第二张为空且 truncated，第三张终止。仍读取三页。再次重放 x→x、x→y→x、truncated 无 token 及无限产生新 token，分别在重复、缺失或页数上限停止。中途取消、租户前缀污染均不得交付下一页。

P11、P12 在 `tests/Kx.Providers.Tests/MultipartTests.cs` 只用主包、Core 和手写 IMultipartObjectStore，依次比较长度 0、1、5242880、5242881、52428800000、52428800001，预期拒绝、1、1、2、10000、拒绝。大边界只按片号生成，不分配整件。测试应用持有版本 CAS，先写 Sending 再挂起模拟发送，另一个写者不得领取相同片。重开保存回执的 Open(2) 时不得再出现第一片。反向引用 Runtime 应被项目检查拒绝。

## M3 · 真实绑定

* P2、P3 在 `src/Kx.Providers.Cloudflare/R2Store.cs` 与同包 UploadPump.cs 接入真实 Runtime，逐项重放 M2。仅适配器持有泵，逐片拉取与结算，验证 Complete、Abort 和 Dispose。Range(4,1) 仅把 cloudflare.range / NotSubmitted 转 providers.range。P9 在 e2 覆盖 e1 后分别给 Replace、条件 Get、Put 和 P10 传星号、含空格、引号、反斜线、非 ASCII 和 257 字符，均 providers.invalid，读源、Begin、Get 均 0，e2 未变。换合法旧标签才准一次条件请求，结果为 PreconditionFailed。构造后仅将 r2.create_only 改为 Denied，首次创建抛 providers.denied，禁止泄漏 CfPortException 或报告 Unknown，读源、宿主写入与 Abort 均 0。补回权限后换新绑定复验。

* P5 / F11 在 `tests/Kx.Providers.Cloudflare.Tests/` 用 196609 字节源和三个 65536 字节片加尾字节。第二次成功写后、第三次读之前取消，预期 Abort=1、Complete=0、读次数=2，独立新 GET 仍缺失。覆盖已有对象时旧值不变。另以重复 cursor 验证终止。故意把读取者改为预取两片，最大在途读取必须触发断言。对照 Streaming 取消和异步释放，不增加主包引用。
* P5 / F11 另在 UploadPumpTests.cs 声明并提供 65537 字节，按 65536、1 两片返回。在第二次 Write 已接收尾片但尚未返回泵时置取消。源读 2，EOF 探针 0，宿主已送 65536 字节，Abort=1、upload.Dispose=1、Complete=0。用新绑定独立 Get，创建键缺失、覆盖键仍为旧值。负控仅改桥，在此处提前送尾、关闭 writer 并等提交后再置取消，已送 65537 且新 Get 见新值，必须判失败。恢复正常桥且不取消时另探针一次得 EOF，Complete=1、Abort=0，读回全文。受控替身锁定时序，workerd 和 F11 授权云端各用同一挂点另证真实可见性。
* P6 在真实 workerd 以短页、大 metadata、并发条件写和慢消费重跑。两个请求同时使用旧 ETag 写不同数据，最多一个提交。检查可见性与内容，不凭状态码认定成功。实测 2026-12-23 的独立 JS 绑定在 Wrangler 4.176.0、workerd 1.20261216.1、兼容日期 2026-12-01 下对四字节对象给出错误 ETag 的 GET 有元信息且无 body，PUT 返回 null，随后范围读仍为 [1,2]。此记录只覆盖 P2 的原生调用，未验证 C# 桥、中途取消和云端一致性。

* P4 + P7 / F11 同一租户的 A、B 两个 store 对 ("d/",2) 和 A 对 ("e/",2) 都收到原始 x，应给三个不同句柄。把首个传入另两处均为 providers.cursor，新增 List=0。B 用自己句柄续页只送 x。另起遍历返回 x→y→x，第三次复用首个句柄，List=3、交付=2，报 providers.cursor。负控每页随机换发句柄，多出的第四次 List 即失败。64 个不同的 4096 字节 token 可登记，重见旧 token 不新增额度，再增一字节拒绝。
* P7 在不同租户、相同租户不同 store、更换 prefix 或 limit 后复用 cursor，断言零次远端 List。token 大小 4096/4097、累计 262144/262145 字节分别允许/拒绝。返回超量项、重复键、缺 ETag、Size 为 9007199254740992、跨前缀对象和非截断页附游标，整页拒绝且消费计数为零。含百分号的键原样往返，组合字符和预组字符不混为一键。
* P8 声明源长 65536，实际 65535、65536、65537，分别观察短读终止、EOF 后单次提交、额外一字节触发单次 Abort。注入错误 ETag、错误 Size 的写回执，返回 Unknown 且无后续删写。范围长度 2 且实际只读出 1 时，下次 EOF 报 providers.length，reader 关闭一次。校验固定泵缓冲、尾片与单字节探针上界，分离 SDK 内部内存。

### P3/P6/P8 消费者复核

1. 在 `UploadPumpTests.cs` 令宿主只有在 readable 被订阅后才能完成第一个 Write。分别传 0、65536、65537 字节，进入 Complete 前宿主启动次数为 0、0、1，已送字节为 0、0、65536。此时 Abort，三个键均不可见。另跑一次 Complete，精确读回全部字节。E06 在带 ifMatch 和仅创建两种请求中分别注入 `CfPortException("cloudflare.precondition_failed", Submission.NotSubmitted)`。Begin 抛出时读源、Abort、Dispose、Complete 均为 0。改为 65537 字节输入，首片 65536 字节的 WriteAsync 抛出时读源=1、Write=1、Abort=1、upload.Dispose=1、Complete=0，宿主 put=1。两者返回 PreconditionFailed 且 Info=null，source 均由调用方释放。清理再抛错也不改结果。再将首片错误改为 cloudflare.transport 与 SubmittedUnknown、仅将先前的 Observation 改为 SubmittedUnknown、取消写入条件却保留原错误，三组均为 Unknown、Info=null，清理次数不变，不再发起 put 或 Delete。
2. `CreateOnlyTests.cs` 分别替换为未实现 ICfR2Create、缺 create_only、缺 abort_before_commit 的桥。三次 Create 都在读取源之前拒绝，不允许触发 HEAD。先后及并发向新键 `s1` 创建 [1] 和 [2]，用独立绑定回读只见唯一胜者。顺序测试为 Committed、PreconditionFailed，健康并发时各一个，失败方 Info=null。丢掉胜者回执时只能得到 Unknown 和 PreconditionFailed，确认无覆盖。真实宿主若不支持通配条件，关闭 CreateOnly 并保留读写其他资格。
3. 外层消费夹具 `SnapshotObjectTests.cs` 使用主体隔离的两个前缀和同一对象名，写入 32769 字节。篡改读回内容的最后一个字节、丢掉写回复、重启后撤销权限，均不得提交新引用。授权正常的重启读取应与原文逐字节一致。覆盖、清理和跨主体读取次数为 0。复用 E05 的大对象输入，主包测试不引用任务引擎。独立的对象键编码测试使用 tenant=a、subject=u、runId=operationId=`00000000000000000000000000000001`、role=start，data 为 32769 个 0 字节。这组原始输入只测试对象层，不作为合法 Start 解码。精确 ID 为 `s_0dd1057c09db69ac116673e6570e8b7a8c4100bc3873a998d77ae15b84234ac2`。同输入重试返回相同 ID，正文最后一字节改为 1 时取得另一 ID，原值不变。

### P11、P12 / F11 多次事件交付一件归档

M3 在 `src/Kx.Providers.Cloudflare/R2Multipart.cs` 作为 R2Store 的 partial 实现。维持原构造函数和引用。每次调用先检查上下文、租户和所需资格，再以逻辑键和固定前缀构造 Runtime 记录，只有返回数据通过校验后才交付逻辑回执。受控测试在 `tests/Kx.Providers.Cloudflare.Tests/R2MultipartTests.cs`，真实组合在 `tests/framework/F11/MultipartRecoveryTests.cs`，由夹具应用持有独立持久化版本 CAS 和不可变源。主包不新增日志库依赖。

1. P11 创建 A/归档/3 并保存 uploadId，第一事件发送恰 5242880 个 07，写确认后新事件取得新 store，使用原上传记录传第二片 [0,255,128]。Complete 前独立读取者看不到新对象。完整回执数 2，列表顺序 1、2，Complete=1、Abort=0，Size=5242883，P10 交叉区间 [7,0,255,128]。另跑复制时两侧带哨兵字节的切片。有效区以外数据不得发出，不能聚合全部文件。
2. 分别把键、租户、主体、前缀、部署代、别名、原始源版本、uploadId 改一处，复用另一会话的回执，或给出乱序、重复号、漏片、短中片、超长末片和非法 ETag。应用先核对已存事实，桥再检查参数，失败点之后派发为 0。不要依赖 SDK 校验前缀。仅撤销 multipart_complete，旧包装在 Complete 时应拒绝，不能重新 Create、改走 put 或删除对象。
3. P12 对 Creating、Sending(1)、Sending(2)、Completing、Aborting 的 CAS 前、成功后至派发前、已发未回、回执抵达尚未保存分别杀掉执行者，重开只信已提交进度。两个接管者同时领取同一 Open，只有一个获胜。缺少派发证据不能猜测未发；故意删掉未决标记时重复写应被统计检出。另在 Open(2) 中断重开，续传次数 1、首片重复 0。未决 create 或 part 为 providers.submission_unknown，不能将新会话接在旧会话上。
4. 成功 complete 后丢回复，应得到 Unknown。独立账户内授权读取者用同键固定 ETag 从头逐段核对 5242883 字节，完整匹配才允许发布。以同长不同尾、换版本、读权限收回、独占约束失效、未完成上传时无对象等为负控，业务引用始终 0。再在发布 CAS 后崩溃，重开先查已发布键，二次发布 0。Abort 失联仅记未决，后续 Delete=0。
5. M4 单独发布主包及桥，普通 P9 不产生 multipart 资产。逐个比较一片、两片、32 片时的在途数、托管有效区、宿主复制、峰值、部件表开销与直接 R2。文件字节缓冲最多一片加一次宿主有效区复制，回执表按 N 另计。F11 使用相同 N 候选和隔离云桶逐项验收，独立留档。撤权先停新建、盘点未决、核对桶生命周期和孤儿记录，再退到兼容该格式的版本。无兼容版本保留只读核对，禁止自动切到另一存储。

**2026-12-24 本地跨进程对照。** 使用 [CF21](cloudflare.md) 的工具版本和 `wrangler dev --local --no-latest --persist-to ./state`。在仅本地的隔离桶 R 中，以两个 fetch 事件分别执行以下分支，中间停止后从同目录重启。state 仅用于实验保存上传标识与一片回执，不充当产品的版本 CAS。

```js
if (new URL(request.url).pathname === "/start") {
  const u = await R.createMultipartUpload("A/one");
  const p = await u.uploadPart(1, new Uint8Array(5242880).fill(7));
  await R.put("state", JSON.stringify([u.uploadId, p]));
  return Response.json({hidden: !(await R.head("A/one"))});
}
const [id, p] = await (await R.get("state")).json();
const u = R.resumeMultipartUpload("A/one", id);
const tail = await u.uploadPart(2, Uint8Array.of(0,255,128));
const result = await u.complete([p, tail]);
const obj = await R.get("A/one", {onlyIf:{etagMatches:result.etag},
  range:{offset:5242879,length:4}});
return Response.json({size:result.size, sample:[...new Uint8Array(await obj.arrayBuffer())]});
```

实测 hidden=true，重启后 size=5242883、sample=[7,0,255,128]。另在 A/two 上传 2 字节后 Abort，resume 同键与 ID 返回包装，下一片失败，键不可见。A/three 两片各 1 字节，Complete 被拒，Abort 后无对象。workers-rs 的 test/src/r2.rs 示例从编号 0 起，两个非末片大小不同，test/tests/r2.spec.ts 未包含该路由。仅借鉴创建、逐片确认和回读的顺序，片号按 workerd 从 1 开始，非末片采用 R2 要求的等长。没有执行上游 Rust 套件，此为 JS 绑定对照。

## M4 · 按能力验收

分别消费 Providers、Providers.Cloudflare、完整 Worker。主包不得携带宿主、HTTP 或 Roslyn。对 0、1、65536、65537、196609 字节和大对象，比较手写 R2 的请求数、跨桥复制、峰值缓冲、吞吐、p95、取消后读取数和遗留租约。要求终止后无新读，无遗留租约，缓冲不得随对象总量增长。将 P1–P12、F11、上游版本、各能力拒绝记录及 [WASM](wasm.md) 工具链矩阵存于 `artifacts/framework/<sha>/providers/M4/`。仅在真实授权测试资源复验条件写、终止与读后可见性后开放对应 Remote 位。失败时清除该位，不静默转向另一提供者。

### P9 · 两个写入者只创建一次订单回执

1. M1 在 `tests/Kx.Providers.Tests/ObjectClientTests.cs` 冻结手写 IObjectStore 与 ICreateOnlyObjectStore 的调用表。M2 在 `src/Kx.Providers/ObjectClient.cs` 只包装有效切片，Create 与 Replace 各委托一次 CreateAsync 或 PutAsync，finally 释放自身源。强引 ICfUpload 应编译失败。以 0、1、65536、65537 字节的有效切片分别测试写入、读取与越界。末例写入零派发，读取有元数据但零读体、释放一次。缺件为 null，空件非 null。错误 ETag 替换、缺 CreateOnly、无 AbortBeforeCommit、取消与提交结果不明分别沿用 P3、P5、P6，不得出现额外 Head、Put 或 Delete。以错误的先查再写实现作为反例，检查调用序列和最终值。
2. M3 验本地桥，F11 在 worker 切片用 `ObjectClient.CreateBytesAsync("orders/o1",data,context)` 提交两个不同值，确认 Committed 和 PreconditionFailed 各一次。对首个提交模拟回复丢失，业务只拿到 Unknown，重复派发 0 次，待授权核对后才决定是否发布引用。另以独立的本地 workerd 和隔离云桶测同一键的两个并行事件，各自有独立 RuntimeBindings。换租户不得看到另一方的内容。已有键冲突可能发生在 Begin、Write 或 Complete，分别复跑 P8。
3. M4 记录 N 独立消费者结果，F11 另记已获准云列。须用编译发布的 R2Store 经真实桥验证条件、背压、保留尾片、取消、竞争和释放。无资格的桥保留读取路径，禁止广告 create_only，回退不得改用覆盖写。

**2026-12-23 原生对照。** Node 24.23.0、Wrangler 4.176.0、workerd 1.20261216.1、compatibility_date 2026-12-01。仅本地运行，不使用云端凭据。在空白 Worker 目录设置 main=main.mjs，r2_buckets 只登记 binding=OBJECTS、bucket_name=p9-orders。使用锁定 Wrangler 的 `dev --local --no-latest --persist-to ./state` 和全新状态目录。下列为可独立复现的最小事件体，先请求 / 再请求 /read。只允许使用专用隔离状态。

```js
export default { async fetch(request, { OBJECTS: b }) {
  const key = "A/orders/o1";
  if (new URL(request.url).pathname === "/read")
    return Response.json({r2:(await b.head(key))?.size});
  const flags = [];
  for (const data of [[0,1,2],[9,8]]) {
    const result = await b.put(key, Uint8Array.from(data),
      {onlyIf:{etagDoesNotMatch:"*"}});
    flags.push(result !== null);
  }
  const payload = Array.from(new Uint8Array(await (await b.get(key)).arrayBuffer()));
  return Response.json({flags,payload,tenantB:!!(await b.head("B/orders/o1"))});
}};
```

原订单探针在夹具初始化时清空专用测试键，顺序结果为 flags=[true,false]、payload=[0,1,2]、tenantB=false，下一事件 head.size=3。该检查只证实 B 键缺失，隔离权限仍要由 CF16 验证。

独立对照用新状态目录。分别以对象 onlyIf 和 `onlyIf:new Headers({"If-None-Match":"*"})` 两种形式，对 A/object/0..19、A/header/0..19 各 20 个新键逐键执行 `Promise.all([write(key,[0,1,2]),write(key,[9,8])])`，write 是上面单次 put。两组各 20 次第一方胜、0 次第二方胜、0 次双成或双败，逐键读回不符数均为 0。再对每组新的 empty 键先写空数组，再写 [9,8]，两组均为 true、false、长度 0。下一事件抽查两组 0 号键均为 3，B 分区同名键均缺失。胜方顺序无保证。此处均为同一事件内发起的原生请求，没有测试跨实例竞争、C# 薄桥或流式取消。

### P10 断点下载不混合版本

1. M1 在 `tests/Kx.Providers.Tests/SectionTests.cs` 冻结回执元数据向量，按 CF16 为同名对象 A、B 选不同前缀。让 A 读取 `orders/o1`，Head 给出 Size=4 和 e1。分别在 `src/Kx.Providers/ISectionObjectStore.cs`、`ObjectClient.cs` 声明和调用 OpenSectionAsync。覆盖缺接口、只开 Range、只开 Section 而未开 ConditionalRead、标签含引号、空对象、负偏移、超过 JS 精确整数，均不得调用对象端口。原通用 Range 的 P2 判据不变。
2. M2 给主包手写 ISectionObjectStore 启用 Section。M3 再以 R2Store 同槽授予 r2.get、body.read、r2.conditional_read、r2.section，重放同一组。以 (1,2) 取 [1,2]，以 (3,2) 实际只派 (3,1) 得 [3]，以 (4,1) 直接报 providers.range。返回 Info 的 Key 始终为 orders/o1。每次命中读到 0 并释放一次。伪造多一字节和少一字节均 providers.length，再次释放不增加底层次数。
3. M3 在 `tests/Kx.Providers.Cloudflare.Tests/ReceiptTests.cs` 用 CF17 真实桥分别在 Head 后删除、以 e2 覆盖、取消。前两种只得 Missing、PreconditionFailed，无 Body。派发前取消额外 Get 为 0。删除版本匹配条件作为负例，必须能检出返回新版 [8,7] 或缺失同次条件。恢复后重新 Head 取 e2 才可读到 [8,7]。不得用两次 Head 的相同长度推断未变。M4 单包验收 N 本地，F11 另验获准云端，无法证明版本匹配时仅保留无分段的基础读取。

### P-Isolation · 同一业务换存储

1. M1 在 `tests/Kx.Providers.Tests/IsolationTests.cs` 冻结仅装 Providers 与 Core 的 IObjectStore 记录器和预期，M2 运行。A、B 各有逻辑键 orders/o1，A 对应 [0,1,2]，B 缺失。直接注入与经 ProviderMap 选择的 ObjectClient 分别返回长度 3 和 null。调换封装租户后访问被拒绝，底层读取数为零。
2. M2 在同一记录器上分别宣称 CreateOnly、Section 而不实现扩展接口。调用 CreateBytesAsync 和 OpenSectionAsync 报 providers.unsupported，读源、Put 与 Get 都未发生，Head 仍可用。再增加完整能力的应用实现，复跑 P9 与 P10 的跨租户和版本拒绝。普通入口不得构造上传泵或触发环境探测。
3. M3 仅替换工厂返回值为 R2Store，复跑相同业务输入。对照 workerd 的 preconditionFailed 元数据路径，旧标签只产生 PreconditionFailed，旧正文交付 0 字节。缺失仍为 Missing，已有空对象仍为 Found。账户桶清单资格不能让对象操作通过，列对象不访问管理 HTTP。F11 继续单测真实 R2 的取消、提前拒绝与未知结论。
4. M4 审核 nuspec、还原图、发布 DLL 与 Kx 薄桥。SDK 11.0.101、本地空壳包实验显示普通项目 2 包，加入 R2 适配只增加 Providers.Cloudflare 和 Cloudflare.Runtime。两个消费方分别强引未选的 Runtime 和 Management 均报 CS0246。宿主真实绑定另加 Runtime.SharpFlare，在独立宿主中复核。仅回执应用出现 SDK 管理端、SQL 或非选中事件时拒绝部署。

P11、P12 的直接消费者与 F11 分开归档。workers-rs 根 LICENSE、worker/Cargo.toml 和 workerd 的根许可证均为 Apache-2.0，只借鉴调用和故障行为，不依赖其代码。分片能力缺失时，既有独立对象能力保留原结论。

## 上游行为与实施映射

唯一主参照为 workerd v1.20261221.1 的 [R2Bucket](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/r2-bucket.c%2B%2B) 和 [R2 绑定测试](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/tests/r2-test.js)。采用原生对象、条件与游标语义，租户路由、取消前保留尾片和未知写入保护由 Kx 负责。测试中的假存储只用于协议对照。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [R2Bucket::head](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/r2-bucket.c%2B%2B#L506) | [r2ValidationTests](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/tests/r2-test.js#L1381) | `ProviderMap.Require` 和 `R2Store.HeadAsync` 延伸“参数错误不得触发存储调用”的约束，加入租户和 UTF-8 字节边界。 | P1 跨租户请求零访问，键含前缀 1024 字节通过、1025 拒绝。 |
| 2 | [R2Bucket::get](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/r2-bucket.c%2B%2B#L773) | [r2BindingApiTests](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/tests/r2-test.js#L1497) | `R2Store.GetAsync` 分离缺失、无 body 的条件失败和有 body 的空对象，按实际返回字节校验。 | P2 偏移 1 长度 2 得 [1,2]，错误 ETag 只返回元信息。 |
| 3 | [R2Bucket::put](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/r2-bucket.c%2B%2B#L837) | [putReportsOriginalErrorOnForeignStream](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/tests/r2-cross-request-stream-test.js#L37) | `UploadPump.cs` 维护唯一请求归属，失败清理保留原始错误，提交不明禁止补删。 | P3 首个跨请求错误可见，回执丢失为 Unknown，新增写删数均为 0。 |
| 4 | [R2Bucket::list](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/r2-bucket.c%2B%2B#L1321) | [largeListings](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/server/tests/r2/r2-listing-test.js#L49) | `ObjectListings.Pages` 采用 truncated 与 cursor，增加空短页、回环和页数上限。 | P4 第二页为空且有 token 时仍读第三页，x→y→x 在交付循环页前终止。 |
| 5 | [R2Bucket::put 的流输入](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/r2-bucket.c%2B%2B#L837) | [fixedLengthStreamReadAtLeast](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/tests/streams/r2-patterns/r2-consumption.js#L142) | `UploadPump.cs` 保留末片到 Complete，读写串行等待。上游读取测试不能单独证明取消后不可见。 | P5 / F11 中间片与尾片各在第二片后取消，读 2 次、Abort 1 次、Complete 0 次，新 GET 缺失。 |
| 6 | [R2Bucket::put 的条件写](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/r2-bucket.c%2B%2B#L837) | [r2-test.js 条件头组合](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/tests/r2-test.js#L1101-L1149) | `R2Store.PutAsync` 只用原子条件写，不在缺能力时拼装 HEAD 再 PUT。并发场景在真实宿主另测。 | P6 相同旧 ETag 的双写至多一项提交，读回内容与成功方一致。 |
| 7 | [r2.js 的 list](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/server/r2/r2.js#L602) | [listingBudgetInBytes](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/server/tests/r2/r2-listing-test.js#L64) | `R2Store.ListAsync` 复用字节预算思想，按 store、前缀和 limit 校验令牌，先整页验证再交付。 | P7 4097 字节游标拒绝，跨前缀项目交付数 0。 |
| 8 | [R2Bucket::get 的 range 读取](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/r2-bucket.c%2B%2B#L773) | [partiallyFilledByobAtLeast](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/tests/streams/r2-patterns/r2-consumption.js#L236) | `IObjectBody.ReadAsync` 允许合法短片，EOF 才结算长度。上传端加单字节超长探针。 | P8 范围长 2 实读 1 后 EOF，报 providers.length 并关闭一次。 |
| 9 | [UnwrappedConditional 的两种输入](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/r2-bucket.c++#L1545-L1569)、[put 的条件失败](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/r2-bucket.c++#L1088-L1107) | [onlyIfWildcard 请求](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/tests/r2-test.js#L1122-L1128)与[通配符断言](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/tests/r2-test.js#L483-L497) | ObjectClient 只调用原子 CreateAsync，区分确定拒绝和未知。上游验证字段，本地与远端另测实际提交结果 | P9 两种原生写法各 20 组只有一个成功，薄桥独立复验 |
| 10 | [r2-bucket.c++ 的 onlyIfBuilder](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/r2-bucket.c%2B%2B#L305-L330) | [r2-test.js 的 rangeOffLen](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/tests/r2-test.js#L839-L852) | `ObjectClient.OpenSectionAsync` 绑定元数据，读取位置与条件必须来自同一个版本。 | P10 元数据之后发生覆盖返回 PreconditionFailed，取消和长度失败不造成二次请求。 |
| 11 | [uploadPart](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/r2-multipart.c%2B%2B#L34-L60) | [并发编号](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/tests/r2-test.js#L1736-L1753) | R2Store 在调用前再校验对应总长、片号与准确片长。 | P11 编号从 1 到 10000。 |
| 12 | [complete](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/r2-multipart.c%2B%2B#L149-L184) | [创建和恢复](https://github.com/cloudflare/workerd/blob/d5599301371e2e0bc7232da1371eacdffb5c7d5f/src/workerd/api/tests/r2-test.js#L1704-L1766) | 固定同一键和上传标识，检查确认表连续性。 | P12 回复丢失不能重复完成。 |
| 13 | [MultipartUpload](https://github.com/cloudflare/workers-rs/blob/c578afc352a49dc518fb482ffa77b687855777ee/worker/src/r2/mod.rs#L410-L463) | [put_multipart 路由内断言](https://github.com/cloudflare/workers-rs/blob/c578afc352a49dc518fb482ffa77b687855777ee/test/src/r2.rs#L221-L261) | 保留回执后再读的行为；不采用该样例零起点和不同中片长度。 | P11 末片三字节按实际长度验收。 |

第 1 步冻结身份隔离，2、3、4 各自独立。5 依赖 3，6 依赖 2 和 3，7 依赖 4，8 依赖 2 和 5。单项回归只撤回相应能力位，未确认写入保留核对记录，不自动切换存储。

第 9 步先独立验证模板声明和负例，基础端口完成后再运行真实消费切片。原生对照与发布的 Worker 产物单独留证。

第 10 步先用 P2 的条件读取替身验证，再以 CF17 单独证明组合能力。
