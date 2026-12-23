"""Isolation checks with local fixtures. No Design checkout required by document CI."""
from hashlib import sha256
from pathlib import Path
import sys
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
        self.assertEqual(inputs["generators"], ["batch", "core", "scheduler"])
        self.assertEqual(inputs["harness"], ["ai", "core", "execution", "generators", "messaging",
                                             "reliability", "streaming"])
        self.assertNotIn("sqlite", inputs["execution"])
        self.assertEqual(inputs["ci"], [])
        self.assertEqual(inputs["wasm"], ["cloudflare", "sqlite", "streaming", "testing"])
        self.assertEqual(inputs["boot"], ["core", "generators", "migrations"])
        self.assertEqual(inputs["data"], ["analyzers", "boot", "cache", "core", "messaging", "migrations", "projection", "reliability",
                                          "routing", "sharding", "sqlite"])
        self.assertEqual(inputs["repositories"], ["core", "data", "generators", "projection", "sqlite"])
        self.assertTrue({"data", "repositories"} <= set(inputs["analyzers"]))
        self.assertEqual(inputs["cloudflare"], ["boot", "providers", "sqlite"])
        self.assertEqual(inputs["projection"], ["cache", "core", "data", "messaging", "reliability", "sqlite"])
        self.assertEqual(inputs["sharding"], ["core", "data", "migrations", "projection", "routing"])
        self.assertEqual(inputs["migrations"], ["boot", "sqlite"])
        self.assertEqual(inputs["mcp"], ["ai", "core", "diagnostics", "harness"])
        self.assertEqual(len(inputs), 39)
        for consumer, names in inputs.items():
            self.assertNotIn(consumer, names)

    def test_projection_sql_belongs_only_to_the_data_adapter(self):
        source = {"docs/framework/sqlite.md": "## 独立包与执行器\nPorts\n\n"
                  "## S9 · 版本投影的独立 SQL 合同\nprojection_gate UPSERT\n\n## Private\nNever\n",
                  "docs/sqlite/runtime/cloudflare.md": "### Binding contracts\nBindings\n## Pinned Worker and entry points\n",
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
        expected = "dcf524ae3280fd9738784266c43cd8d014938633a6507dad13da768c5bd988b6"
        sheet = b.ci_oracle(self.start, self.finish)
        self.assertEqual(sha256(sheet.encode()).hexdigest(), expected)
        packages, refs, gates = self.data
        shuffled = dict(reversed(list(packages.items()))), refs, list(reversed(gates))
        self.assertEqual(sheet, b.ci_oracle(*b.schedule(shuffled, list(reversed(b.load(b.SQ)["nodes"])))))
