# Boot · 从模板到首次请求和停机

主责 F29。实现范围为 `src/Kx.Boot/`、`src/Kx.Boot.Tool/`、`tests/Kx.Boot.Tests/`、`tests/Kx.Boot.Tool.Tests/`、`tests/consumers/Kx.Boot.cs` 及生成器的 `Features/Boot/` 与对应测试目录。运行库只依赖 [Core](core.md)。工具只调用 SDK，模板内的包名为数据。工具安装、编译器、宿主分别记账，禁止用源码项目引用冒充装包。

## M1 合同与负例

- BT01 `PublicApiTests.cs` 按 Design 的公开签名逐项冻结 KxApplication、UseStarter、KxStarter、StarterDefault、UseService、StandardStarter、SystemClock、IKxLifecycle 和 KxApplicationHost。以两个目标编译手写入口和空 hooks，删 Clock 只读属性、删 DrainAsync、改 OpenScope 泛型约束、改启动参数顺序各令消费者失败。不给无 Boot 的普通 KxComposition 增加启动成员。先用签名夹具完成读取器设计。
- BT02 `ApplicationDiagnosticsTests.cs` 取 Design 最小 Program，去掉 KxComposition、占名 StartAsync、导入无标记类型、同 id 不同 Starter、两个默认时钟、Scoped 时钟、Transient hook、UseService 指向普通接口、UseSettings 指向未声明配置类。按次只得 KXBOOT001、001、002、002、003、004、004、005、006。逐次修复，确保相关产物恢复。另删时钟导入仅 KXDI001，Stub 的 Kx.Generation 改 2 仅 KXGEN001。忽略因缺失导出而产生的二次编译错误时，须将调用体换为不引用导出的诊断用夹具。

## M2 自动装配和运行期

- BT03 `Features/Boot/StarterReader.cs`、`ApplicationPlan.cs` 只按显式类型读取默认项，与 Core 图共享值模型。建立同键 LocalClock、profile=edge 默认、其他 key、重复导入，重排树和属性 20 次。default 下无键用户项胜出，另一个 key 独立，edge 被过滤。删除用户项恢复唯一默认，加第二个有效默认报 003。两个用户项满足标量报 KXDI002。显式工厂抛错只执行一次，退让项构造数零。无 Boot 请求时零专属输出。
- BT04 `Hosting/KxApplicationHost.cs` 以两个有序 Singleton hook、一个依赖、手动时钟和显式屏障执行两次启动。依赖先完成，独立者按 id，最后一次回调未退出时没有可见的 Ready。启动 scope 关闭后才交付，业务 scope 内只复用本根时钟，两个 host 根和实例各异。以 ReferenceEquals 核对 host.Clock、hook 和业务构造注入的 IClock，覆盖后入口与服务只见同一替身，撤回后新 host 使用 StandardStarter 的默认实例。手装入口分别注入重复槽、同实例、带身份 start 和错误寿命，均为 boot.invalid_start，零业务调用。
- BT05 `StartupFailureTests.cs` 依次让 A、B 成功，C 抛 E0，B.Stop 抛 E1，根释放抛 E2。期望 A+、B+、C!、B-、A-、释放，C 无 Stop，原对象按 E0、E1、E2 聚合。取消或截止等于当前时刻时禁止发布，进入过的 hook 均清理。只有 E0 时保留原引用。SDK 11.0.101 独立实验已观测业务抛 body 后两个异步释放器依次抛 last、first，原生嵌套 await using 最终只捕获 first，InnerException 为空。须显式收集清理异常。
- BT06 `DrainTests.cs` 持有旧 Root、活跃流和两次 StopAsync，在异步 scope 释放器挂起时检查 Draining，两条 OpenScope 路径均拒绝，新构造数零。旧请求可读原门面。放行后逆序 Stop 各一次、根释放一次、状态 Stopped。让首个 Stop 抛错，后续仍执行，两个等待者取得同一错误，终态 Failed。取消 stop 不允许越过在途 scope。重复 DisposeAsync 无副作用。

## M3 工具与组合故障

- BT07 `Commands/New.cs` 和 `Templates/` 固定六份模板清单。执行 `dotnet kx new Shop --starter minimal` 后比对所有相对文件名、包版本、工具清单和应用代码。同一路径重试、父路径、设备名、未知模板及重复旗标分别返回 2，原文件零变化。安装路径含空格时参数边界保持。用替身进程逐项检查还原、编译、取消及退出码。实际候选在独立本地源、空包缓存和新工作目录复跑。
- BT08 `Commands/TestSlice.cs` 在同一目录按生产、指定 slice、app、指定 slice、生产构建各一次。项目与 tests 还原、编译及运行必须带同一 KxSlice；切片项目设 UseAppHost=false。测试侧获 Shop.Tests.<slice> 的内部访问权，生产侧同样访问触发 CS0122。比较前后生产装配和锁文件，替身及常量均不得残留。缺目标返回 2，测试断言反转返回 4。minimal 的 app 路径经 App.Lookup(scope) 实际读到 order 42，作用域内共享、跨域独立。分模板专属结果按 Design 测试矩阵验收。data 仅在 Local 用 Shop.Schema、Kx.Sqlite.Local 的 SQLite 依赖和 App.OrderRepository(scope) 写读 o1、u1，重开后检查回滚；web 使用 App.OrdersSlot，对比未授权及已授权的控制器构造数。
- BT09 `ApplicationEmitter.cs` 和 `Commands/Explain.cs` 生成并读取单行报告。对照 Design 的 minimal 完整 JSON，按原字段序逐字节比较。无用户覆盖时 clock=selected，增加 testClock 后 clock=overridden，订单依赖改指 testClock。原例在不同目录重建两次，JSON 字节相同。令 Main 直接抛错，explain 仍成功。交换插件顺序、删输入、损坏负载、放两份及编译失败残留旧目录，分别验证一致、撤销、5、5、3。报告中不得出现绝对路径、密钥样本或用户字面量。本地 Roslyn 5.12.0.0 两生成器实测正反序均仅能读 PostInit 类型，普通输出只在最终编译可用，故不用另一插件扫描已生成的根。

## M4 发布验收

BT10 `tests/consumers/Kx.Boot.cs` 用本地候选清单分别验证仅 Core+Boot 的手装入口、两个编译器插件的最小应用、工具在无 Kx 运行库加载路径下的新建与报告。按 Design 命令从空目录运行至退出，核对 order 42、生命周期次数和包资产。工具与编译器仅在开发机执行，托管双目标、NativeAOT、NetWasm 和官方 WASI 只运行消费者。记录 SDK、包和输入摘要、实际引用、启动与首请求耗时、未压缩和压缩体积。无真实候选时只能记签名与模板测试，跨领域模板不得代签。回退使用显式手写根，禁止改成动态装配。

F29 真实组合替换签名夹具和工具进程桩。从 Shop 创建、构建、运行、切片、解释，加入时钟覆盖，explain 只断言静态决策和依赖变更。另在运行切片检查业务输出不变、退让实现构造零次，撤回后重建并复跑。走 C13 的请求资源注入及 BT06 在途停机。变异为按文件顺序选默认、在授权前读取资源或停机提前释放，分别由 BT03、请求计数和释放轨迹检出。其余模板的数据库、传输、供应商及真实宿主能力按对应联合场景独立复核。F07 只计生成协议与依赖失效。

## 上游行为与实施映射

固定 Spring Boot 4.2.1、Spring Framework 7.1.1，以下为实现次序与需迁移的反例。

| 顺序 | 上游源码 | 上游测试 | Kx 落点与差异 | 验收 |
| --- | --- | --- | --- | --- |
| 1 | [AutoConfigurationImportSelector](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot-autoconfigure/src/main/java/org/springframework/boot/autoconfigure/AutoConfigurationImportSelector.java#L131) | [AutoConfigurationImportSelectorTests](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot-autoconfigure/src/test/java/org/springframework/boot/autoconfigure/AutoConfigurationImportSelectorTests.java#L80) | StarterReader 在显式导入列表去重，删除导入即排除。 | BT03 重排后选中集合不变。 |
| 2 | [OnBeanCondition](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot-autoconfigure/src/main/java/org/springframework/boot/autoconfigure/condition/OnBeanCondition.java#L191) | [ConditionalOnMissingBeanTests](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot-autoconfigure/src/test/java/org/springframework/boot/autoconfigure/condition/ConditionalOnMissingBeanTests.java#L73) | ApplicationPlan 先算全体用户绑定，再判断默认缺失，消除正反序差异。 | BT03 用户覆盖后默认构造数为零。 |
| 3 | [SpringApplication](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot/src/main/java/org/springframework/boot/SpringApplication.java#L293) | [SpringApplicationTests](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot/src/test/java/org/springframework/boot/SpringApplicationTests.java#L626) | StartAsync 以最后一个 hook 完成为就绪边界。 | BT04 挂起时无 Ready。 |
| 4 | [DefaultLifecycleProcessor](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-context/src/main/java/org/springframework/context/support/DefaultLifecycleProcessor.java#L384) | [DefaultLifecycleProcessorTests](https://github.com/spring-projects/spring-framework/blob/e800fef560027f0508e7c82af2115d7efa446e13/spring-context/src/test/java/org/springframework/context/support/DefaultLifecycleProcessorTests.java#L109) | 按依赖启动，失败只回退已成功启动者。 | BT05 逆序停止，保留全部异常。 |
| 5 | [AbstractApplicationContextRunner](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot-test/src/main/java/org/springframework/boot/test/context/runner/AbstractApplicationContextRunner.java#L335) | [AbstractApplicationContextRunnerTests](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot-test/src/test/java/org/springframework/boot/test/context/runner/AbstractApplicationContextRunnerTests.java#L133) | 每个测试构建单独的用户配置与根，消费后清理。 | BT08 切片与生产互不污染。 |
| 6 | [ConditionEvaluationReport](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot-autoconfigure/src/main/java/org/springframework/boot/autoconfigure/condition/ConditionEvaluationReport.java#L71) | [ConditionEvaluationReportTests](https://github.com/spring-projects/spring-boot/blob/7d86639408f0a37eeb3fddb484b2dc393626a5c9/core/spring-boot-autoconfigure/src/test/java/org/springframework/boot/autoconfigure/condition/ConditionEvaluationReportTests.java#L111) | 按来源记录决定和依赖，报告只留在构建侧。 | BT09 对照覆盖前后依赖和输出。 |
