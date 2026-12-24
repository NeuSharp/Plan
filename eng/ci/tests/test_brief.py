"""Isolation checks with local fixtures. No Design checkout required by document CI."""
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import brief as b


class Brief(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = b.read_catalog()
        cls.start, cls.finish = b.schedule(cls.data, b.load(b.SQ)["nodes"])

    def test_public_inputs_are_direct(self):
        inputs = {m: b.providers(m, self.data, self.finish) for m in b.MODULES}
        self.assertEqual(inputs["core"], [])
        self.assertEqual(inputs["testing"], ["core"])
        self.assertEqual(inputs["serialization"], ["generators"])
        self.assertEqual(inputs["generators"], ["core"])
        self.assertEqual(inputs["harness"], ["ai", "core", "execution", "generators", "messaging",
                                             "reliability", "streaming"])
        self.assertNotIn("sqlite", inputs["execution"])
        self.assertEqual(inputs["ci"], [])
        self.assertEqual(inputs["wasm"], ["cloudflare", "sqlite", "streaming", "testing"])
        self.assertEqual(inputs["boot"], ["core", "generators"])
        self.assertEqual(inputs["data"], ["analyzers", "core", "reliability", "sqlite"])
        self.assertEqual(inputs["repositories"], ["core", "data", "generators", "sqlite"])
        self.assertEqual(inputs["analyzers"], [])
        self.assertEqual(inputs["cloudflare"], [])
        self.assertEqual(inputs["projection"], ["core", "data", "sqlite"])
        self.assertEqual(inputs["sharding"], ["core", "data", "routing"])
        self.assertEqual(inputs["migrations"], [])
        self.assertEqual(inputs["mcp"], ["ai", "core"])
        self.assertEqual(len(inputs), 42)
        for consumer, names in inputs.items():
            self.assertNotIn(consumer, names)

    def test_drivers_receive_only_public_inputs(self):
        self.assertEqual(b.PUBLIC.keys(), b.MODULES - {"ci"})
        fixture = {m: set(b.joint_inputs(m, self.data, self.finish)) for m in b.MODULES}
        self.assertEqual(fixture["core"], {"security"})
        self.assertEqual(fixture["ci"], set())
        self.assertEqual(fixture["routing"], {"sqlite"})
        self.assertTrue({"ai", "harness", "repositories", "security", "serialization"} <= fixture["generators"])
        self.assertTrue({"configuration", "testing", "analyzers", "migrations"} <= fixture["boot"])
        self.assertTrue({"boot", "security", "cache", "resilience", "validation"} <= fixture["aop"])
        self.assertTrue({"streaming", "serialization"} <= fixture["signalr"])
        self.assertTrue({"boot", "generators", "usage"} <= fixture["diagnostics"])
        for gate in self.data[2]:
            owner = gate["owner"]
            inputs = set(b.providers(owner, self.data, self.finish))
            self.assertFalse(inputs & fixture[owner] or owner in fixture[owner])
            if owner != "ci":
                self.assertLessEqual(set(gate["participants"].split(",")) - {owner}, inputs | fixture[owner])

    def test_joint_jobs_invalidate_without_adding_runtime_packages(self):
        withdrawn = set(b.invalidated(self.finish, {"boot.M3"}))
        self.assertTrue({"F02", "F03", "E01", "E15"} <= withdrawn)
        self.assertFalse({"PK.Core", "PK.Resilience", "PK.Configuration", "F01"} & withdrawn)
        self.assertIn("F03", b.invalidated(self.finish, {"testing.M3"}))
        self.assertNotIn("boot.M2", self.finish["resilience.M2"])

    def test_all_assignment_cases_and_no_foreign_cases(self):
        gates = self.data[2]
        spec = b.acceptance(gates, b.MODULES)
        expected = {(row["gate"], m): cases for row in spec.values()
                    for m, cases in (pair.split("=") for pair in row["cases"].split(","))}
        actual = {}
        for name in b.MODULES:
            rows = b.assignments(name, gates, spec).splitlines()[1:]
            for line in rows:
                gate, owner, driver, targets, cases, *_ = line.split("\t")
                self.assertEqual((driver, targets), (spec[gate]["driver"], spec[gate]["targets"]))
                self.assertNotIn((gate, name), actual)
                actual[gate, name] = cases
        self.assertEqual(actual, expected)

    def test_delivery_is_derived_from_sources_not_the_enclosed_manifest(self):
        name = "core"
        files = {"Plan.md": b"[other](testing.md) [auth](security.md) `[literal](testing.md)`",
                 "Design.md": b"[self](core.md)", "joint/security.md": b"[up](core.md)"}
        b.seal(name, files, "a" * 40, "b" * 40)
        self.assertEqual(files["Plan.md"], b"other [auth](joint/security.md) `[literal](testing.md)`")
        self.assertEqual(files["joint/security.md"], b"[up](../Design.md)")
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for key, content in files.items():
                (root / key).parent.mkdir(parents=True, exist_ok=True)
                (root / key).write_bytes(content)
            b.verify(root, files)
            extra = root / "private.md"
            extra.write_text("foreign")
            with self.assertRaises(ValueError):
                b.verify(root, files)
            extra.unlink()
            page = root / "Plan.md"
            page.unlink()
            with self.assertRaises(ValueError):
                b.verify(root, files)
            page.symlink_to(root / "Design.md")
            with self.assertRaises(ValueError):
                b.verify(root, files)
            page.unlink()
            page.write_text("tampered")
            with self.assertRaises(ValueError):
                b.verify(root, files)

    def test_all_deliveries_without_other_module_plans(self):
        gates = self.data[2]
        spec = b.acceptance(gates, b.MODULES)
        owners = set()
        for name in sorted(b.MODULES):
            received = []

            def plan(path):
                received.append(Path(path).name)
                return Path(path).read_text()

            files = {"Plan.md": b"own"}
            local = set(b.joint_inputs(name, self.data, self.finish))

            def design(path):
                # Historical SQL slices have dedicated tests.
                return "".join("## " + title + "\nPublic\n" for title in b.PUBLIC[Path(path).stem])

            from unittest.mock import patch
            with patch.object(b, "public_contract", side_effect=lambda m, owner, read: read(m + ".md")):
                b.supplement(name, self.data, spec, self.start, self.finish, files, plan, design)
            self.assertFalse({m + ".md" for m in b.MODULES} & set(received))
            self.assertEqual({Path(k).stem for k in files if k.startswith("joint/")}, local)
            self.assertIn("contracts/assignments.tsv", files)
            controls = {"eng/ci/checks.py", "eng/ci/commercial.py", "eng/ci/tests/test_commercial.py"}
            self.assertEqual({k for k in files if k.startswith("eng/")},
                             controls if name in {"usage", "ci"} else set())
            for key in controls & files.keys():
                self.assertEqual(files[key], Path(key).read_bytes())
            if name == "ci":
                self.assertIn("contracts/policy.txt", files)
                for table in b.TABLES:
                    self.assertIn("contracts/" + table + ".tsv", files)
            else:
                self.assertNotIn("contracts/acceptance.tsv", files)
            if name in {"ci", "boot"}:
                self.assertEqual(len(files["contracts/packages.tsv"].splitlines()), 85)
            if "contracts/scenarios.json" in files:
                cases = b.json.loads(files["contracts/scenarios.json"])
                self.assertFalse(owners.intersection(cases))
                for row in cases.values():
                    self.assertEqual(row["owner"], name)
                    self.assertIn(row["primary"], row["runs"])
                owners.update(cases)
        self.assertEqual(owners, {f"E{i:02}" for i in range(1, 27)})

    def test_projection_sql_belongs_only_to_the_data_adapter(self):
        source = {"docs/framework/sqlite.md": "## 独立包与执行器\nPorts\n\n"
                  "## S7 · 从迁移到第一条订单查询\nDDL\n\n## S9 · 版本投影的独立 SQL 合同\nprojection_gate UPSERT\n\n## Private\nNever\n",
                  "docs/sqlite/runtime/cloudflare.md": "### Binding contracts\nBindings\n## Pinned Worker and entry points\n### D1 sessions\n## Value transport\n## Capability and limit checks\n",
                  "docs/sqlite/runtime/transactions.md": "## C# entry points\nTx\n## Batch contract and direct counts\nCount\n"}
        packet = b.public_contract("sqlite", "data", source.__getitem__)
        self.assertIn("projection_gate", packet)
        self.assertIn("projection_gate", b.public_contract("sqlite", "projection", source.__getitem__))
        self.assertNotIn("Never", packet)
        self.assertNotIn("projection_gate", b.public_contract("sqlite", "reliability", source.__getitem__))
        source["docs/framework/sqlite.md"] = source["docs/framework/sqlite.md"].replace("UPSERT", "")
        with self.assertRaises(ValueError):
            b.public_contract("sqlite", "data", source.__getitem__)

    def test_never_fall_back_to_whole_page(self):
        source = "# X\n\n## Public\nFirst\n\n## Private\nNever\n\n## Contract\nSecond\n"
        result = b.sections(source, ["Public", "Contract"])
        self.assertNotIn("Never", result)
        self.assertTrue("First" in result and "Second" in result)
        for value in (source + source, source.replace("Public", "Pub")):
            with self.assertRaises(ValueError):
                b.sections(value, ["Public"])

    def test_handoff_only_reads_own_plan(self):
        requests = []

        def plan(name):
            requests.append(name)
            return "Own plan"

        def design(name):
            if name.endswith("/core.md"):
                return "".join("## " + title + "\nPublic\n" for title in b.PUBLIC["core"]) + "## Private\nNever\n"
            self.assertTrue(name.endswith("/testing.md"))
            return "Own design"

        spec = b.acceptance(self.data[2], {"testing"})
        files = b.material("testing", self.data, spec, self.start, self.finish, plan, design)
        self.assertEqual(requests, ["docs/framework/testing.md"])
        self.assertEqual(set(files), {"Plan.md", "Design.md", "dependencies/core.md"})
        self.assertNotIn(b"Never", files["dependencies/core.md"])
        self.assertIn(b"F25", files["Plan.md"])
        self.assertIn(b"tests/framework/F25/CrashBarrierTests.cs", files["Plan.md"])
        self.assertIn(b"PK.Testing", files["Plan.md"])
        self.assertNotIn(b"F24", files["Plan.md"])
        self.assertIn(b"dotnet kx test-slice ai", files["Plan.md"])
        self.assertNotIn(b"RP04", files["Plan.md"])
        self.assertIn(b"PRD25", files["Plan.md"])
        self.assertNotIn(b"PRD29", files["Plan.md"])

    def test_core_packet_stays_independent_of_end_to_end_apps(self):
        spec = b.acceptance(self.data[2], {"core"})
        files = b.material("core", self.data, spec, self.start, self.finish, lambda _: "Own", lambda _: "Core")
        self.assertEqual(set(files), {"Design.md", "Plan.md"})
        body = files["Plan.md"].decode()
        self.assertIn("PK.Core", body)
        self.assertNotIn("### 负责 E", body)
        self.assertFalse(self.start["core.M1"])
        self.assertEqual(self.finish["PK.Core"], {"core.M1"})

    def test_frozen_dispatch_oracle(self):
        self.assertEqual(self.finish["SQ-ORACLE"], {"sqlite.M1", "SQ-CI", "SQ-SURFACE"})
        expected = "fc8e8b996fb33f3dac297ab75425378c0ced0f24425ed5d527dd8d31ce23cae7"
        sheet = b.ci_oracle(self.start, self.finish)
        self.assertEqual(sha256(sheet.encode()).hexdigest(), expected)
        packages, refs, gates = self.data
        shuffled = dict(reversed(list(packages.items()))), refs, list(reversed(gates))
        self.assertEqual(sheet, b.ci_oracle(*b.schedule(shuffled, list(reversed(b.load(b.SQ)["nodes"])))))
