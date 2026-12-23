"""Export one module's own instructions and only public slices of its prerequisites."""
import argparse
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import re
import subprocess

from boundaries import selection
from checks import load, require
from framework import MODULES, ROOT, acceptance, experience, flows, read_catalog, requirements
from schedule import LOCK, SQ, STAGES, invalidated, lock_data, ready, schedule, validate_lock


# Headers, not line numbers. A renamed or missing section must stop export.
PUBLIC = {
    "harness": ("公开协议", "持久桥、状态格式与恢复"),
    "diagnostics": ("公开面", "传播与过滤"),
    "cache": ("公开签名", "CA11 在服务方法上声明查询与提交后失效", "CA13 · 按后端安装，默认值只能由应用激活"),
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
    "cloudflare": ("包与入口", "可移植签名", "资源与差异处理", "能力清单与入口裁决"),
    "messaging": ("业务入口 · 发一条消息或通知本地订阅者", "公开契约", "消费循环与宿主", "可装配入口与主机翻译"),
    "streaming": ("发布面与所有权", "拉取、取消与故障优先级", "跨协议的编码与位置"),
    "http": ("从空项目到订单接口 · H-Orders", "编译与运行边界", "路由和内容决策", "响应状态与错误", "SSE 与 Worker 桥", "编码边界和终止判定", "调用边界和失败收口"),
    "signalr": ("公开签名和边界", "连接与调用状态机", "JSON 与 Hub 的双重约束", "客户端、目录和宿主接线"),
    "reliability": ("业务入口 · 原子收件和提交后通知", "公开 API", "装配、提交证据与租约恢复"),
    "execution": ("业务入口 · 手工启动一个持久步骤", "公开契约", "入口、转移与恢复裁决"),
    "resilience": ("公开 API", "装配证明与失败裁决"),
    "usage": ("公开契约", "数据、重放与边界"),
    "testing": ("公开契约与时序规则", "证据分层与性能裁定"),
    "ai": ("公开契约", "从请求到回执的校验责任", "流和失败边界"),
    "generators": ("应用作者的构建路径", "特性登记与版本协定", "DI 用户声明 · 只在编译期出现"),
    "analyzers": ("驱动契约与规则归属", "分析边界", "首批规则"),
    "sqlite": ("独立包与执行器",),
    "data": ("用户入口和公开契约", "数据源、装配与资源归属", "事务、恢复与异常"),
    "repositories": ("公开协议", "写入、审计与原子组合"),
    "boot": ("CLI 与模板契约", "公开签名"),
    "aop": ("稳定签名", "编译期声明"),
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
    # Only the named consumer tests use these public interfaces. They never become project edges.
    combinations = {
        "data": {"boot", "cache", "messaging", "routing", "sharding", "projection", "migrations"},
        "projection": {"cache", "messaging", "reliability"},
        "mcp": {"harness", "diagnostics"},
        "sharding": {"migrations", "projection"},
        "routing": {"projection", "sharding", "migrations"},
        "repositories": {"projection"},
        "boot": {"migrations"},
        "migrations": {"sqlite", "boot"},
        "execution": {"scheduler", "batch"},
        "scheduler": {"generators", "batch"}, "batch": {"generators"},
        "management": {"boot", "cloudflare", "resilience"},
        "cloudflare": {"boot", "providers", "sqlite"},
        "generators": {"scheduler", "batch"},
    }
    names.update(combinations.get(name, set()))
    if name == "analyzers":
        names.update(("core", "generators", "aop", "reliability", "resilience", "data", "repositories", "projection"))
    result = names - {name}
    require(result <= PUBLIC.keys(), f"Unclassified public input for {name}")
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
    if name == "sqlite":
        if consumer in {"cloudflare", "data"}:
            binding = read("docs/sqlite/runtime/cloudflare.md")
            begin, end = "### Binding contracts", "## Pinned Worker and entry points"
            require(binding.count(begin) == binding.count(end) == 1, "Worker port headings")
            ports = binding[binding.index(begin):binding.index(end)]
            text = ports if consumer == "cloudflare" else text + "\n" + ports
        elif consumer == "wasm":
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


def export(args):
    require(not args.out.exists(), "Use a fresh output directory")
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
        bundles[name] = files
    require(git(".", "rev-parse", "HEAD").decode().strip() == head and
            not git(".", "status", "--porcelain", "--", "docs", "eng/ci"), "Plan changed during export")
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
    export(parser.parse_args())
