"""Export one module's own instructions and only public slices of its prerequisites."""
import argparse
from functools import lru_cache
from hashlib import sha256
import json
import posixpath
from pathlib import Path
import re
import subprocess

from boundaries import POLICY, selection
from checks import load, require
from framework import MODULES, ROOT, acceptance, experience, flows, read_catalog, requirements
from schedule import LOCK, SQ, STAGES, invalidated, lock_data, primary_target, ready, scenario_packets, schedule, validate_lock


# Headers, not line numbers. A renamed or missing section must stop export.
PUBLIC = {
    "parallel": ("公开契约", "在 jobs 中使用规则", "确定性计划、数据与边界",
                 "规范字节和增量水位", "应用可核验的启动与停止", "物理尝试、背压与成本", "Cloudflare 部署与回退"),
    "credits": ("公开契约",),
    "governance": ("公开契约",),
    "security": ("公开契约", "凭据归属与标准入口", "入口声明与静态检查", "执行状态与失败语义", "策略更新与决策生效点", "SEC10 从方法声明到一次受控调用", "SEC11 从入口获知拒绝结果"),
    "validation": ("公开契约", "消费者装配和确定性顺序", "线名、错误投影和例子", "VAL09 业务方法只声明一次校验"),
    "configuration": ("公开签名与构造", "输入、转换与发布", "从装配到版本交接", "配置载体与绑定示例", "CFG10 从一个配置类型启动应用", "CFG11 在发布前回答配置来自哪里"),
    "serialization": ("业务只维护一份订单声明 · J-Orders", "公共 API 与所有权", "语法、数值和目标类型", "读写算法、错误与生成诊断", "从声明到运行的补充裁决"),
    "rpc": ("订单客户端与服务端 · R-Orders", "公开契约与输入语法", "生成输出和数据", "客户端与桥接", "序列化组合规则", "组合根接线与真实客户端"),
    "integration": ("业务入口 · 静态 IntegrationFlow", "公开接口", "图编译、输出与操作结果"),
    "wasm": ("一份 Worker 业务源码和可替换的宿主 · W7", "W9 · 按入口比较实际构建资产", "证据归属与不可测场景"),
    "harness": ("公开协议", "持久桥、状态格式与恢复", "快照的逐字段约束"),
    "diagnostics": ("公开面", "传播与过滤"),
    "cache": ("公开签名", "CA11 在服务方法上声明查询与提交后失效", "逐字节示例和编解码边界", "CA13 · 按后端安装，默认值只能由应用激活"),
    "providers": ("订单回执的对象客户端 · P9", "公共签名", "云端边界", "流式写与不可变引用", "提供者选择、编码及资源上界"),
    "routing": ("公开契约",),
    "sharding": ("公开契约",),
    "projection": ("公开契约",),
    "migrations": ("公开契约",),
    "scheduler": ("公开契约", "持久桥的公开契约"),
    "batch": ("公开契约", "持久桥的公开契约"),
    "mcp": ("公开契约",),
    "management": ("公开契约",),
    "core": ("公开签名", "上下文的不可变条件", "作用域的调用者责任", "上层复用时不能跨越的边界"),
    "cloudflare": ("用 Worker 模板接入订单回执 · CF16", "包与入口", "可移植签名", "资源与差异处理", "能力清单与入口裁决"),
    "messaging": ("业务入口 · 发一条消息或通知本地订阅者", "公开契约", "消费循环与宿主", "编码选择、读写兼容与恢复", "可装配入口与主机翻译"),
    "streaming": ("订单列表逐项返回 · S-Orders", "发布面与所有权", "拉取、取消与故障优先级", "跨协议的编码与位置"),
    "http": ("从空项目到订单接口 · H-Orders", "编译与运行边界", "路由和内容决策", "响应状态与错误", "SSE 与 Worker 桥", "编码边界和终止判定", "调用边界和失败收口"),
    "signalr": ("订单 Hub 从业务方法开始 · H17", "公开签名和边界", "连接与调用状态机", "JSON 与 Hub 的双重约束", "客户端、目录和宿主接线"),
    "reliability": ("业务入口 · 原子收件和提交后通知", "公开 API", "装配、提交证据与租约恢复"),
    "execution": ("业务入口 · 手工启动一个持久步骤", "公开契约", "入口、转移与恢复裁决"),
    "resilience": ("公开 API", "装配证明与失败裁决", "RS14 在上游接口选择具名策略"),
    "usage": ("公开契约", "数据、重放与边界"),
    "testing": ("公开契约与时序规则", "证据分层与性能裁定"),
    "ai": ("公开契约", "从请求到回执的校验责任", "流和失败边界", "独立适配包与发布隔离", "编码与适配器版本"),
    "generators": ("输入、增量边界与输出", "同一 DTO 在多个模块使用", "应用作者的构建路径", "特性登记与版本协定", "DI 用户声明 · 只在编译期出现"),
    "analyzers": ("驱动契约与规则归属", "分析边界", "首批规则"),
    "sqlite": ("独立包与执行器",),
    "data": ("用户入口和公开契约", "数据源、装配与资源归属", "事务、恢复与异常", "生命周期与运维交接"),
    "repositories": ("两次编译，一份业务声明", "公开协议", "写入、审计与原子组合"),
    "boot": ("新建 Shop", "CLI 与模板契约", "公开签名", "从声明到一次装配", "启停、失败和诊断"),
    "aop": ("稳定签名", "编译期声明", "调用、恢复和资源协议", "从业务接口调用到静态入口"),
}


def providers(name, data, finish):
    projects, refs, _ = data
    names = {projects[r]["module"] for k in refs if projects[k]["module"] == name for r in refs[k]}
    names.update(m for m in ("generators", "analyzers") if m + ".M2" in finish[name + ".M2"])
    # Metadata fixtures are compile-time inputs, never runtime dependencies.
    if name == "wasm":
        names.update(("cloudflare", "sqlite", "streaming", "testing"))
    if name == "generators":
        names.add("core")
    result = names - {name}
    require(result <= PUBLIC.keys(), f"Unclassified public input for {name}")
    return sorted(result)


# These are only fixture/consumer inputs. Neither scheduling nor project references read this table.
FIXTURES = {
    "parallel": {"boot", "testing", "usage", "governance", "resilience"},
    "credits": {"boot", "diagnostics", "testing", "usage"},
    "governance": {"boot", "testing", "usage", "messaging", "reliability"},
    "aop": {"boot", "rpc", "http", "streaming"},
    "configuration": {"boot", "testing"}, "validation": {"boot", "serialization", "aop"},
    "cache": {"boot", "aop", "serialization"}, "security": {"boot", "aop", "http", "rpc"},
    "data": {"boot", "messaging", "routing", "sharding", "projection", "migrations"},
    "projection": {"boot"}, "mcp": {"diagnostics", "execution", "reliability", "messaging"},
    "sharding": {"migrations", "projection", "sqlite"}, "routing": {"sqlite"},
    "repositories": {"projection"}, "boot": {"migrations", "configuration", "repositories", "batch", "sqlite",
                                           "providers", "resilience", "streaming", "data"},
    "migrations": {"boot"}, "execution": {"scheduler", "batch", "boot"},
    "scheduler": {"batch", "boot"}, "batch": {"boot"}, "harness": {"boot"},
    "management": {"boot", "resilience", "usage"}, "cloudflare": {"boot", "providers", "configuration", "http", "usage"},
    "generators": {"data", "diagnostics"}, "http": {"boot", "validation"},
    "analyzers": {"boot", "http"}, "serialization": {"boot"}, "messaging": {"serialization", "boot"},
    "signalr": {"serialization", "boot", "validation"}, "rpc": {"boot"}, "diagnostics": {"boot", "generators"},
    "ai": {"boot", "testing", "security"}, "integration": {"boot"}, "reliability": {"boot"},
    "resilience": {"aop", "boot", "generators"}, "sqlite": {"repositories", "migrations"},
    "testing": {"boot", "generators"}, "wasm": {"boot", "providers"}, "usage": {"boot", "generators", "testing", "resilience"},
}


def joint_inputs(name, data, finish):
    if name == "ci":
        return []
    gates = data[2]
    own = next(g for g in gates if g["owner"] == name)
    names = set(own["participants"].split(",")) | FIXTURES.get(name, set())
    # E drivers call other F drivers. Only the latter's public interfaces cross that boundary.
    selected = {f for e in flows(gates) if e["owner"] == name for f in e["gates"].split(",")}
    names.update(g["owner"] for g in gates if g["id"] in selected)
    result = names - {name} - set(providers(name, data, finish))
    require(result <= PUBLIC.keys(), f"Unclassified consumer input for {name}")
    return sorted(result)


def sections(text, titles):
    blocks = re.split(r"(?m)(?=^## )", text)
    result = []
    for title in titles:
        matching = [b for b in blocks if b.startswith("## " + title + "\n")]
        require(len(matching) == 1, "Missing or duplicate public section: " + title)
        result.append(matching[0].rstrip())
    return "\n\n".join(result) + "\n"


def public_contract(name, consumer, read):
    text = sections(read(f"{ROOT}/{name}.md"), PUBLIC[name])
    if name == "reliability":
        # Storage tables and DML are not the caller's interface.
        text = re.sub(r"(?ms)^### 原子写算法\n.*?(?=^### Outbox、恢复与死信)", "", text)
        text = re.sub(r"(?m)^SQLite 在最后一个业务守卫后.*\n", "", text)
        require("kx_guard" not in text and "RequireWindow" in text, "Atomic surface drift")
    if name == "execution" and consumer in {"parallel", "scheduler", "batch", "integration", "harness", "mcp", "cloudflare", "boot", "reliability"}:
        source = read(f"{ROOT}/execution.md")
        begin, end = "### 适配与成本", "## 持久二进制协议 v1"
        require(source.count(begin) == source.count(end) == 1 and source.index(begin) < source.index(end),
                "Missing execution adapter contract")
        text += "\n" + source[source.index(begin):source.index(end)]

    if name == "sqlite":
        if consumer in {"cloudflare", "data", "wasm"}:
            binding = read("docs/sqlite/runtime/cloudflare.md")
            begin, end = "### Binding contracts", "## Pinned Worker and entry points"
            require(binding.count(begin) == binding.count(end) == 1, "Worker port headings")
            ports = binding[binding.index(begin):binding.index(end)]
            text += "\n" + ports
            session = "### D1 sessions"
            require(binding.count(session) == 1, "D1 session contract")
            text += binding[binding.index(session):binding.index("## Capability and limit checks")]
        if consumer in {"data", "repositories", "projection", "migrations", "boot"}:
            text += sections(read(f"{ROOT}/sqlite.md"), ("S7 · 从迁移到第一条订单查询",))
        if consumer == "wasm":
            upgrades = read("docs/sqlite/contracts/upgrades.tsv")
            require([r.split("\t")[0] for r in upgrades.splitlines()[1:]] ==
                    [f"U{n:02}" for n in range(1, 11)], "Missing host upgrade contract")
            text += "\n```tsv\n" + upgrades.rstrip() + "\n```\n"
        elif consumer == "repositories":
            text += sections(read("docs/sqlite/api/codegen.md"), ("Consumer workflow", "Type and write policy",
                                                                    "Deterministic Roslyn output"))
        elif consumer == "migrations":
            text += sections(read("docs/sqlite/api/codegen.md"), ("Consumer workflow", "Extract once with Kx.Sqlite.Tool"))
        if consumer in {"data", "projection"}:
            projection = sections(read(f"{ROOT}/sqlite.md"), ("S9 · 版本投影的独立 SQL 合同",))
            require("projection_gate" in projection and "UPSERT" in projection, "Missing projection schema")
            text += "\n" + projection
        if consumer in {"reliability", "data", "projection"}:
            text += sections(read("docs/sqlite/runtime/transactions.md"), ("C# entry points", "Batch contract and direct counts"))
    require(text.strip() and text.count("\n```") % 2 == 0, "Incomplete contract " + name)
    return text


def edge_sheet(start, finish, keys):
    rows = ["node\tstart\textra"]
    for key in sorted(keys):
        rows.append("\t".join([key, ",".join(sorted(start[key])) or "-",
                               ",".join(sorted(finish[key] - start[key])) or "-"]))
    return "```tsv\n" + "\n".join(rows) + "\n```\n"


def ci_oracle(start, finish):
    rows = ["\n### CI 调度对照", edge_sheet(start, finish, finish), "```text"]
    done = set()
    while done != finish.keys():
        wave = ready(start, finish, done)["can_finish"]
        require(wave, "Unreachable milestone")
        rows.append("wave " + " ".join(wave))
        done.update(wave)
    for key in ("SQ-PORTS", "execution.M3", "SQ-TX", "PK.Rpc.Http.Sse", "PK.Data.Sharding"):
        rows.append(key + " -> " + " ".join(invalidated(finish, {key})))
    return "\n".join([*rows, "```", ""])


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def material(name, data, spec, start, finish, plan, design):
    projects, _, gates = data
    entry = next(g for g in gates if g["owner"] == name)
    instructions = plan(f"{ROOT}/{name}.md") + "\n## 领取范围\n\n"
    own = [k for k, v in projects.items() if v["module"] == name]
    nodes = [name + "." + s for s in STAGES] + ["PK." + k for k in own] + [entry["id"]]
    instructions += edge_sheet(start, finish, nodes)
    if own:
        instructions += "\n## 逐个项目独立验收\n\n"
        instructions += "每个 PK 都先只引用该项目，从空缓存还原。核对直接边和下列全部框架项目，"
        instructions += "再显式加装组合。编译插件、工具、真实宿主资产另按本页要求取证。\n"
        for project in own:
            picked = selection({project}, data)
            instructions += f"\n* `PK.{project}` → `{', '.join(picked['included'])}`"
        instructions += "\n"
    for key, value in {**entry, **spec[entry["id"]]}.items():
        instructions += f"\n* `{key}`　{value}"
    key = entry["id"]
    path = "eng/ci/tests" if key == "F27" else f"tests/framework/{key}/{spec[key]['driver']}Tests.cs"
    instructions += f"\n* `path`　{path}。由本模块收集上述参与方的证据并执行联合断言。"
    requirement = requirements(gates, {name}, spec)[name]
    instructions += f"\n\n## 产品验收 {requirement['requirement']} · {requirement['priority']}\n\n"
    instructions += f"{requirement['user']}需要{requirement['need']}。\n\n"
    instructions += f"{requirement['case']} → {requirement['gate']} → {requirement['scenario']}。"
    instructions += f"{requirement['outcome']}。{requirement['recovery']}。\n"
    route = experience(gates, spec)[name]
    instructions += "\n\n## 应用验收\n\n"
    instructions += "下列命令供上层消费验证。基础项目的独立构建只使用本页的直接引用，不等待模板或联合验收。\n\n"
    project = "Inventory" if name == "management" else "Shop"
    instructions += f"`dotnet kx new {project} --starter {route['starter']}` → `cd {project}` → `dotnet tool restore` → "
    instructions += "`dotnet kx build` → "
    if route["slice"] != "app":
        instructions += "`dotnet kx test-slice app` → "
    instructions += f"`dotnet kx test-slice {route['slice']}` → `dotnet kx explain --format json`。按本页加入用例所需声明。"
    if name == "ci":
        instructions += "该命令序列只作输入文本，文档检查仅运行 Python。"
    elif name in {"management", "migrations", "mcp"}:
        instructions += "模板仅提供对照应用。验收在宿主外独立执行 M 和 A，工具或服务不得打进 Worker。"
    instructions += f"\n\n{route['case']} · {route['entry']}\n\n{route['override']}\n\n{route['assertion']}\n"
    for flow in flows(gates):
        if flow["owner"] == name:
            instructions += f"\n### 负责 {flow['id']} · {flow['name']}\n\n"
            instructions += f"先验收 `{flow['gates']}`。{flow['fixture']}。{flow['cut']}。"
            instructions += f"{flow['assertion']}。{flow['recovery']}。\n"

    if name == "ci":
        instructions += ci_oracle(start, finish)
    design_text = design(f"{ROOT}/{name}.md")
    for key, row in projects.items():
        if row["module"] == name:
            design_text += f"\n* `Kx.{key}` ({row['role']}) → `{row['references']}`\n"
    files = {"Plan.md": instructions, "Design.md": design_text}
    for source in providers(name, data, finish):
        files[f"dependencies/{source}.md"] = public_contract(source, name, design)
    return {key: value.encode() for key, value in files.items()}


TABLES = ("packages", "gates", "acceptance", "flows", "requirements", "experience")


def assignments(module, gates, spec):
    """An actor only receives its own case list outside the gate it drives."""
    rows = ["gate\towner\tdriver\ttargets\tcases\tstimulus\toracle\tnegative_control"]
    for gate in gates:
        key = gate["id"]
        if module not in gate["participants"].split(","):
            continue
        item = spec[key]
        cases = dict(pair.split("=") for pair in item["cases"].split(","))
        rows.append("\t".join([key, gate["owner"], item["driver"], item["targets"], cases[module],
                               gate["stimulus"], gate["oracle"], item["negative_control"]]))
    return "\n".join(rows) + "\n"


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()


def scenario_instructions(key, plan):
    prefix = ""
    if "E10" <= key <= "E13":
        matches = [line for line in plan(f"{ROOT}/README.md").splitlines() if line.startswith("| " + key + " ")]
        require(len(matches) == 1, "Missing application script " + key)
        prefix = "\n\n".join(matches[0].split(" | ")[1:]).rstrip(" |") + "\n\n"
    if key >= "E10":
        choices = re.split(r"(?m)(?=^#{2,3} )", plan(f"{ROOT}/product.md"))
        matches = [block for block in choices if block.startswith("### " + key + " · ")]
        require(len(matches) == 1, "Missing application script " + key)
        heading, body = matches[0].strip().split("\n", 1)
        return heading + "\n\n" + prefix + body.lstrip()
    return ""


def supplement(name, data, spec, start, finish, files, plan, design):
    projects, _, gates = data
    files["contracts/assignments.tsv"] = assignments(name, gates, spec).encode()
    # Only the E26 driver and its offline CI owner consume these executable controls.
    if name in {"usage", "ci"}:
        for path in ("eng/ci/checks.py", "eng/ci/commercial.py", "eng/ci/tests/test_commercial.py"):
            files[path] = plan(path).encode()
    if name == "ci":
        for table in TABLES:
            path = table + ".tsv"
            files["contracts/" + path] = plan(f"{ROOT}/{path}").encode()
        files["contracts/policy.txt"] = POLICY.strip().encode() + b"\n"
    else:
        for provider in joint_inputs(name, data, finish):
            files[f"joint/{provider}.md"] = public_contract(provider, name, design).encode()
        # Keep owner, role and ordered direct references even for projects installed transitively.
        available = {name, *providers(name, data, finish), *joint_inputs(name, data, finish)}
        roots = {p for p, row in projects.items() if row["module"] in available}
        allowed = set(projects) if name == "boot" else set(selection(roots, data)["included"])
        rows = plan(f"{ROOT}/packages.tsv").splitlines()
        selected = [r for r in rows[1:] if r.split("\t")[1] in allowed]
        require(len(selected) == len(allowed), "Incomplete project contract")
        files["contracts/packages.tsv"] = ("\n".join([rows[0], *selected]) + "\n").encode()
    instructions = """
## 交接和回传

* `contracts/packages.tsv` 的第二列加前缀 `Kx.`。主项目只引用自己行的直接边。`dependencies/` 是各项目的直接依赖与编译或宿主输入，`joint/` 只供对照、独立消费者和联合测试。两者均不得扩大主项目依赖。正文链接只作出处。
* 领取表的 start 全部结案才能开始。结案还须满足 extra。每个前置都递归满足这两组条件。例如 aop.M3 已继承 aop.M2 的生成器验收。M1 冻结手工声明与期望，M2、M3 仅在已有节点上实测，M4 验独立发布包。表外真实组合归 F 或 E。
* `contracts/assignments.tsv` 每行由本模块交回 cases 列的用例，按列出的顺序和目标分别标识，门的负责人调用同一驱动做联合断言、负对照和修复复跑。参与方交自己的输入、期望、实际、时序、计数和清理记录，禁止从用例名猜测外部实现。F27 只对文档副本做故障注入。
"""
    shared = plan(f"{ROOT}/README.md")
    instructions += "\n" + sections(shared, ("文件归属与交接",))
    grid = sections(shared, ("从联合用例到可实施的测试",))
    instructions += "\n" + grid[grid.index("| 目标 |"):grid.index("选择某个目标时")]
    owned = {key: dict(row, primary=primary_target(key))
             for key, row in scenario_packets(gates, spec).items() if row["owner"] == name}
    if owned:
        files["contracts/scenarios.json"] = encoded(owned)
        inputs = {f for row in owned.values() for f in row["gates"].split(",")}
        files["contracts/drivers.json"] = encoded({g["id"]: {**g, **spec[g["id"]]} for g in gates if g["id"] in inputs})
        instructions += "\n## 本模块负责的联合场景\n\n"
        instructions += "按 `contracts/scenarios.json` 的 gates 顺序收集 `contracts/drivers.json` 中的联合驱动结果。"
        instructions += "primary 为完整交付运行列，runs 逐列列出同一候选的全部必交证明。每个 @C 绑定同门 @N 的原始证据摘要。\n\n"
        if set(owned) & {"E23", "E24", "E25", "E26"}:
            instructions += ("组合编号的 @N 与 @C 是整场独立证据，C 的 sourceLane=N，sourceEvidence 指向"
                             "同候选组合 N 的原始记录。不得复用门或其他组合证据，缺真实部署保留 blocked。\n\n")
        instructions += edge_sheet(start, finish, owned)
        for key in sorted(owned):
            instructions += "\n" + scenario_instructions(key, plan) + "\n"
    files["Plan.md"] += instructions.encode()


def local_links(module, files):
    """Resolve shipped references only. A source citation never expands access to another Plan."""
    pattern = re.compile(r"(?ms)^```.*?^```[^\n]*|`[^`\n]+`|(?<!!)\[([^\]\n]+)\]\(([^)\n]+)\)")

    for path in list(files):
        if not path.endswith(".md") or "/docs/sqlite/" in path:
            continue
        def link(match):
            label, target = match.groups()
            if not label or target.startswith(("https://", "http://", "#", "mailto:")):
                return match.group()
            original = target.partition("#")[0]
            if original == module + ".md":
                dest = "Plan.md" if path == "Plan.md" else "Design.md"
            elif original.startswith("../sqlite/"):
                prefix = "Plan" if path == "Plan.md" else "Design"
                dest = prefix + "/docs/" + original[3:]
            else:
                dest = next((folder + original for folder in ("dependencies/", "joint/", "contracts/")
                             if folder + original in files), "")
            if dest not in files:
                return label
            return f"[{label}]({posixpath.relpath(dest, posixpath.dirname(path) or '.')})"

        files[path] = pattern.sub(link, files[path].decode()).encode()


def seal(module, files, head, pin):
    local_links(module, files)
    manifest = {"module": module, "plan": head, "design": pin,
                "files": {key: sha256(content).hexdigest() for key, content in files.items()}}
    files["manifest.json"] = encoded(manifest)


def verify(folder, expected):
    require(folder.is_dir() and not folder.is_symlink(), "Missing or linked export")
    actual = set()
    for path in folder.rglob("*"):
        require(not path.is_symlink(), "Symbolic link in export")
        if path.is_dir():
            continue
        key = path.relative_to(folder).as_posix()
        require(path.is_file() and key in expected and path.read_bytes() == expected[key], "Changed file " + key)
        actual.add(key)
    require(actual == expected.keys(), "Incomplete export")



def export(args):
    if not args.verify:
        require(not args.out.exists(), "Use a fresh output directory")
    else:
        require(args.out.is_dir() and not args.out.is_symlink(), "Expected an existing export")
    require(not git(".", "status", "--porcelain", "--", "docs", "eng/ci"), "Commit Plan inputs before export")
    head = git(".", "rev-parse", "HEAD").decode().strip()
    lock = load(LOCK)
    validate_lock(lock)
    pin = lock["commit"]
    require(lock_data(args.design, pin) == lock, "Design objects differ from lock")

    @lru_cache(maxsize=None)
    def design(path):
        raw = git(args.design, "show", f"{pin}:{path}")
        if Path(path).parent == ROOT:
            require(sha256(raw).hexdigest() == lock["files"][Path(path).name], path)
        return raw.decode()

    @lru_cache(maxsize=None)
    def plan(path):
        return git(".", "show", f"{head}:{path}").decode()

    data = read_catalog()
    spec = acceptance(data[2], MODULES)
    start, finish = schedule(data, load(SQ)["nodes"])
    bundles = {}
    for name in sorted(MODULES if args.all else [args.module]):
        files = material(name, data, spec, start, finish, plan, design)
        if name == "sqlite":
            for prefix, repo, sha in (("Plan", ".", head), ("Design", args.design, pin)):
                paths = git(repo, "ls-tree", "-r", "-z", "--name-only", sha, "--", "docs/sqlite").split(b"\0")
                for path in filter(None, paths):
                    rel = path.decode()
                    files[f"{prefix}/{rel}"] = git(repo, "show", f"{sha}:{rel}")
        supplement(name, data, spec, start, finish, files, plan, design)
        seal(name, files, head, pin)
        bundles[name] = files
    require(git(".", "rev-parse", "HEAD").decode().strip() == head and
            not git(".", "status", "--porcelain", "--", "docs", "eng/ci"), "Plan changed during export")
    if args.verify:
        require({p.name for p in args.out.iterdir()} == bundles.keys(), "Unexpected module set")
        for name, files in bundles.items():
            verify(args.out / name, files)
        print("Verified", head, pin, len(bundles))
        return
    args.out.mkdir(parents=True)
    for name, files in bundles.items():
        for rel, content in files.items():
            target = args.out / name / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as output:
                output.write(content)
    print("Plan", head, "Design", pin, "modules", len(bundles))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--module", choices=sorted(MODULES))
    scope.add_argument("--all", action="store_true")
    parser.add_argument("--design", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--verify", action="store_true", help="Compare a delivery with the two frozen commits")
    export(parser.parse_args())
