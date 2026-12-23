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
        self.assertEqual(inputs["generators"], ["core"])
        self.assertEqual(inputs["harness"], ["ai", "core", "execution", "generators", "messaging",
                                             "reliability", "streaming"])
        self.assertNotIn("sqlite", inputs["execution"])
        self.assertEqual(inputs["ci"], [])
        self.assertEqual(inputs["wasm"], ["cloudflare", "sqlite", "streaming", "testing"])
        self.assertEqual(inputs["boot"], ["core", "generators"])
        self.assertEqual(inputs["data"], ["analyzers", "boot", "core", "reliability", "sqlite"])
        self.assertEqual(inputs["repositories"], ["core", "data", "generators", "sqlite"])
        self.assertTrue({"data", "repositories"} <= set(inputs["analyzers"]))
        self.assertEqual(len(inputs), 31)
        for consumer, names in inputs.items():
            self.assertNotIn(consumer, names)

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
        self.assertNotIn(b"F24", files["Plan.md"])
        self.assertIn(b"dotnet kx test-slice ai", files["Plan.md"])
        self.assertNotIn(b"RP04", files["Plan.md"])

    def test_frozen_dispatch_oracle(self):
        self.assertEqual(self.finish["SQ-ORACLE"], {"sqlite.M1", "SQ-CI", "SQ-SURFACE"})
        expected = "15934bbca339d57eaf5298796b1eaa0e7d6cc2e4b0344bd6a481426ce8ade7f8"
        sheet = b.ci_oracle(self.start, self.finish)
        self.assertEqual(sha256(sheet.encode()).hexdigest(), expected)
        packages, refs, gates = self.data
        shuffled = dict(reversed(list(packages.items()))), refs, list(reversed(gates))
        self.assertEqual(sheet, b.ci_oracle(*b.schedule(shuffled, list(reversed(b.load(b.SQ)["nodes"])))))
