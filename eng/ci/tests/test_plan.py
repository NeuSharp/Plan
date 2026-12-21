from graphlib import CycleError
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import graph
import vectors
from checks import load


class PlanChecks(unittest.TestCase):
    def setUp(self):
        self.plan = load(graph.GRAPH)
        self.nodes = {row["id"]: row for row in self.plan["nodes"]}
        self.inputs = load(graph.INPUTS)

    def test_dependency_cycle_across_start_and_acceptance(self):
        self.nodes["SQ-BUILD"]["acceptance_dependencies"].append("SQ-CORE")
        with self.assertRaises(CycleError):
            graph.dependencies(self.nodes)

    def test_platform_and_executors_start_together_but_need_host_proof(self):
        done = {"SQ-BUILD", "SQ-CI", "SQ-SURFACE", "SQ-PORTS", "SQ-CORE"}
        start, ready = graph.ready(self.nodes, graph.dependencies(self.nodes), done)
        group = {"SQ-BRIDGE", "SQ-D1", "SQ-DO"}
        self.assertTrue(group <= set(start))
        self.assertEqual(group.intersection(ready), {"SQ-BRIDGE"})
        self.nodes["SQ-DO"]["acceptance_dependencies"].remove("SQ-BRIDGE")
        with self.assertRaisesRegex(ValueError, "platform handoff"):
            graph.platform(self.nodes)

    def test_platform_does_not_own_sql_or_future_socket_sources(self):
        for uid, path in (("SQ-BRIDGE", "src/Kx.Sqlite.Cloudflare/Bridge/"),
                          ("SQ-PORTS", "src/Kx.Cloudflare.Abstractions/WebSockets/"),
                          ("SQ-D1", "src/Kx.Cloudflare.SharpFlare/Interop/")):
            with self.subTest(uid=uid):
                self.nodes[uid]["write_scopes"].append(path)
                with self.assertRaisesRegex(ValueError, "platform scope"):
                    graph.platform(self.nodes)
                self.nodes[uid]["write_scopes"].pop()

    def test_portable_owners_cannot_silently_drop_upgrade_evidence(self):
        self.nodes["SQ-PORTS"]["contracts"].remove("UPGRADE")
        with self.assertRaisesRegex(ValueError, "Host upgrade contracts"):
            graph.platform(self.nodes)

    def test_unknown_dependency(self):
        self.nodes["SQ-CORE"]["start_dependencies"].append("SQ-NOPE")
        with self.assertRaisesRegex(ValueError, "invalid dependency"):
            graph.dependencies(self.nodes)

    def test_write_ownership_is_recursive_and_case_insensitive(self):
        self.nodes["SQ-CORE"]["write_scopes"].append("tests/sqlite/WORKER/entry.cs")
        with self.assertRaisesRegex(ValueError, "Overlapping"):
            graph.check_scopes(self.nodes)

    def test_dispatch_requires_an_integrated_design(self):
        self.inputs["state"] = "candidate"
        with self.assertRaisesRegex(ValueError, "Design binding"):
            graph.bindings(self.inputs)

    def test_reject_stale_or_orphaned_inputs(self):
        self.plan["design_commit"] = "0" * 40
        with self.assertRaisesRegex(ValueError, "pin drift"):
            graph.validate(self.plan, self.inputs)
        self.plan["design_commit"] = self.inputs["commit"]
        self.inputs["features"]["upsert"] = ["DML", "SQ-NONE"]
        with self.assertRaisesRegex(ValueError, "Feature owner"):
            graph.validate(self.plan, self.inputs)

    def test_packet_must_match(self):
        self.nodes["SQ-API"]["title"] += " changed"
        with self.assertRaisesRegex(ValueError, "SQ-API"):
            graph.validate(self.plan, self.inputs)

    def test_ready_distinguishes_dependencies(self):
        deps = graph.dependencies(self.nodes)
        start, complete = graph.ready(self.nodes, deps, set())
        self.assertEqual(set(start), {"SQ-BUILD", "SQ-CI", "SQ-SURFACE", "SQ-ORACLE"})
        self.assertEqual(complete, ["SQ-BUILD"])
        with self.assertRaises(ValueError):
            graph.ready(self.nodes, deps, {"SQ-CI"})
        done = set()
        while len(done) < len(deps):
            start, complete = graph.ready(self.nodes, deps, done)
            self.assertTrue(complete)
            self.assertTrue(set(complete) <= set(start))
            done.update(complete)
        self.assertEqual(complete, ["SQ-ACCEPT"])

    def test_result_type_and_count_are_significant(self):
        data = load("docs/sqlite/acceptance/vectors.json")
        case = next(c for c in data["cases"] if c["id"] == "V-ARITHMETIC")
        case["rows"][0][0] = 2.0
        with self.assertRaisesRegex(ValueError, "storage class"):
            vectors.run(case, data["fixture"])
        case["rows"] = []
        with self.assertRaisesRegex(ValueError, "V-ARITHMETIC"):
            vectors.run(case, data["fixture"])

    def test_review_keys_are_not_a_percentage(self):
        self.inputs["review"]["SQ-GEN"]["tooling"] -= 1
        with self.assertRaisesRegex(ValueError, "tooling review count"):
            graph.bindings(self.inputs)
        self.inputs["review"]["SQ-GEN"]["tooling"] += 1
        self.inputs["review"]["SQ-GEN"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "review assignment"):
            graph.validate(self.plan, self.inputs)

    def test_state_scenarios_follow_their_feature(self):
        self.nodes["SQ-DML"]["edges"].pop()
        with self.assertRaisesRegex(ValueError, "state control coverage"):
            graph.validate(self.plan, self.inputs)

    def test_check_text_and_heading_boundaries(self):
        self.plan["behavior_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "Behavior check text"):
            graph.validate(self.plan, self.inputs)
        with self.assertRaisesRegex(ValueError, "duplicate section"):
            graph.section("\n## Inputs\n\n## Inputs\n", "Inputs")

    def test_nuke_entry_and_scope(self):
        self.nodes["SQ-DIFF"]["command"] = graph.CLI + " diff"
        with self.assertRaisesRegex(ValueError, "NUKE suite"):
            graph.validate(self.plan, self.inputs)
        self.nodes["SQ-DIFF"]["command"] = graph.CLI + " differential"
        self.nodes["SQ-DIFF"]["write_scopes"].remove("eng/Kx.Build/Sqlite/Suites/diff/")
        with self.assertRaisesRegex(ValueError, "NUKE ownership"):
            graph.validate(self.plan, self.inputs)

    def test_no_alternate_product_runner(self):
        for bad in ("eng/legacy/runner.py", "eng/legacy/task.sh", ".github/ci/projects.mjs"):
            with self.assertRaisesRegex(ValueError, "Obsolete product scope"):
                graph.check_scopes({"SQ-CI": {"write_scopes": [bad]}})

    def test_product_branch_locked_to_sqlite(self):
        self.plan["product"]["branch"] = "main"
        with self.assertRaisesRegex(ValueError, "Phase drift"):
            graph.validate(self.plan, self.inputs)
        self.inputs["product"]["nuke"] = "floating"
        with self.assertRaisesRegex(ValueError, "Kx baseline"):
            graph.bindings(self.inputs)
