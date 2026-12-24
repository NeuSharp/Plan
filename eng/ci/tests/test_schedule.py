"""Exercise the combined schedule without marking any product step complete."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import schedule as s
import framework as fw


class Schedule(unittest.TestCase):
    def setUp(self):
        self.start, self.finish = s.schedule(s.read_catalog(), s.load(s.SQ)["nodes"])

    def test_every_packet_reachable_and_independent(self):
        done = set()
        self.assertEqual(set(s.ready(self.start, self.finish, done)["can_start"]),
                         {m + ".M1" for m in s.MODULES})
        while future := s.ready(self.start, self.finish, done)["can_finish"]:
            done.update(future)
        self.assertEqual(done, set(self.finish))
        self.assertEqual(len(done), 347)
        self.assertFalse({"security.M4", "F01", "sqlite.M4"} & self.finish["core.M4"])

    def test_parallel_capacity_and_credits_stay_independent(self):
        for name in ("Parallel", "Governance", "Credits"):
            self.assertEqual(self.start["PK." + name], {"core.M1", name.lower() + ".M1"})
            self.assertEqual(self.finish["PK." + name] - self.start["PK." + name], {"PK.Core"})
        self.assertTrue({"messaging.M3", "providers.M3"} <= self.start["parallel.M3"])
        for key, preserve, reopen in [
            ("PK.Parallel.Cloudflare", "PK.Parallel.Execution", {"F40", "E23", "E24", "E25", "E26"}),
            ("PK.Credits.Cloudflare", "F40", {"F42", "E25", "E26"}),
            ("PK.Governance.Cloudflare", "F42", {"F41", "E24", "E25", "E26"}),
            ("PK.Usage.Cloudflare", "PK.Usage.Pricing", {"F22", "E26"}),
        ]:
            affected = set(s.invalidated(self.finish, {key}))
            self.assertFalse({preserve, "PK.Core", "F01", "E09"} & affected)
            self.assertLessEqual(reopen, affected)

    def test_management_proof_is_external_to_metered_worker(self):
        gates = fw.read_catalog()[2]
        spec = fw.acceptance(gates, fw.MODULES)
        packets = s.scenario_packets(gates, spec)
        runs = packets["E26"]["runs"]
        self.assertEqual(set(runs), {"N"})
        proofs = set(runs["N"])
        self.assertFalse({"F39@N", "F39@C"} & proofs)
        self.assertLessEqual({"F39@M", "F39@A", "F40@C", "F41@C", "F42@C", "F22@N"}, proofs)
        for key in ("E23", "E24", "E25", "E26"):
            self.assertTrue({key + "@N", key + "@C"} <= set(packets[key]["runs"]["N"]))
            for proof in packets[key]["runs"]["N"]:
                if proof.endswith("@C"):
                    self.assertIn(proof[:-1] + "N", packets[key]["runs"]["N"])

    def test_optional_project_does_not_reopen_its_sibling(self):
        for project, keep, reopen in [
            ("Rpc.Http.Sse", "Rpc.Http", "F13"), ("Scheduler.Execution", "Scheduler", "F36"),
            ("Batch.Execution", "Batch", "F37"), ("AI.Mcp", "AI", "F38"),
            ("Data.Projection", "Data", "E14"), ("Data.Sharding", "Repositories", "E18"),
            ("Cloudflare.Management", "Cloudflare.Runtime", "E21"), ("Integration.Groups", "Integration.Reliable", "F20"),
            ("AI.Retrieval.Cloudflare", "AI.Cloudflare", "F23"), ("Harness.Approvals", "Harness.Execution", "F24"),
        ]:
            reopened = s.invalidated(self.finish, {"PK." + project})
            self.assertIn(reopen, reopened)
            self.assertNotIn("PK." + keep, reopened)
        for project, row in fw.read_catalog()[1].items():
            direct = {k[3:] for k in self.finish["PK." + project] if k.startswith("PK.")}
            self.assertEqual(direct, row)

    def test_tool_proof_does_not_become_a_worker_dependency(self):
        gates = fw.read_catalog()[2]
        packets = s.scenario_packets(gates, fw.acceptance(gates, fw.MODULES))
        for key in ("E12", "E18"):
            proofs = packets[key]["runs"]["N"]
            self.assertIn("F35@M", proofs)
            self.assertIn("F35@A", proofs)
            self.assertNotIn("F35@N", proofs)
        for key, gate in (("E20", "F38"), ("E21", "F39"), ("E22", "F35")):
            self.assertEqual(set(packets[key]["runs"]), {"M", "A"})
            self.assertIn(gate + "@A", packets[key]["runs"]["M"])

    def test_consumer_routes_cannot_be_lost_or_mixed(self):
        gates = fw.read_catalog()[2]
        spec = fw.acceptance(gates, fw.MODULES)
        routes = fw.experience(gates, spec)
        self.assertEqual(routes["repositories"]["case"], "RP04")
        self.assertEqual(routes["repositories"]["starter"], "data")
        rows = list(routes.values())
        for mutation in ({"slice": "app"}, {"starter": "ai", "slice": "ai"}, {"case": "RP04"}, {"entry": ""},
                         {"assertion": routes["http"]["override"]}):
            changed = [{**r, **mutation} if r["module"] == "http" else r for r in rows]
            with patch.object(fw, "table", return_value=changed), self.assertRaises(ValueError):
                fw.experience(gates, spec)
        with patch.object(fw, "table", return_value=rows[:-1]), self.assertRaises(ValueError):
            fw.experience(gates, spec)

    def test_application_dependencies_and_independent_proofs(self):
        self.assertIn("analyzers.M2", self.finish["data.M2"])
        self.assertTrue({"PK.Boot.Tool", "PK.Sqlite.Tool"} <= self.finish["migrations.M4"])
        self.assertIn("PK.Data.Projection", self.start["F31"])
        self.assertNotIn("PK.Data.Projection", self.finish["PK.Repositories"])
        for key in ("PK.Scheduler.Execution", "PK.Batch.Execution"):
            opened = s.invalidated(self.finish, {key})
            self.assertIn("E19", opened)
            self.assertNotIn("F19", opened)
        self.assertNotIn("boot.M2", self.finish["data.M4"])
        self.assertTrue({"SQ-GEN", "generators.M2", "data.M2"} <= self.finish["repositories.M2"])
        affected = set(s.invalidated(self.finish, {"SQ-TX"}))
        self.assertTrue({"data.M3", "E11", "E12"} <= affected)
        self.assertNotIn("core.M4", affected)
        gates = fw.read_catalog()[2]
        packets = s.scenario_packets(gates, fw.acceptance(gates, fw.MODULES))
        for key in ("E10", "E11", "E13", "E15"):
            self.assertIn("F29@R", packets[key]["runs"]["N"])
            self.assertIn("F29@M", packets[key]["runs"]["N"])
        for key in ("E07", "E10", "E13", "E15"):
            self.assertIn("F25@M", packets[key]["runs"]["N"])
        proofs = set(packets["E15"]["runs"]["N"])
        self.assertEqual(s.missing_proofs(packets["E15"], "N", proofs - {"F29@M"}), ["F29@M"])
        for key in ("E11", "E12", "E14"):
            proofs = packets[key]["runs"]["N"]
            self.assertTrue({"F09@M", "F17@M", "F30@C"} <= set(proofs))
            self.assertEqual(s.missing_proofs(packets[key], "N", set(proofs) - {"F09@M"}), ["F09@M"])

    def test_ready_is_not_accepted(self):
        done = {"sqlite.M1"}
        state = s.ready(self.start, self.finish, done)
        self.assertIn("SQ-ORACLE", state["can_start"])
        self.assertNotIn("SQ-ORACLE", state["can_finish"])
        self.assertIn("SQ-CI", state["can_start"])
        self.assertNotIn("SQ-CI", state["can_finish"])
        self.assertNotIn("SQ-PORTS", self.finish["cloudflare.M2"])
        self.assertIn("SQ-ACCEPT", self.finish["sqlite.M4"])
        for invalid in ({"SQ-ORACLE"}, {"core.M4"}, {"unknown"}, {"F01"}):
            with self.assertRaises(ValueError):
                s.ready(self.start, self.finish, invalid)

    def test_every_gate_has_a_runnable_assignment(self):
        gates = fw.read_catalog()[2]
        entries = fw.acceptance(gates, fw.MODULES)
        self.assertEqual(len(entries), 42)
        packet = s.gate_packet("F24", gates, self.start, self.finish)
        self.assertIn("HA-10", packet["cases"])
        self.assertEqual(packet["path"], "tests/framework/F24/ResumeConfirmedTests.cs")
        self.assertIn("security.M3", packet["start"])
        self.assertIn("streaming.M4", packet["finish"])
        self.assertIn("E05", packet["scenarios"])
        self.assertEqual(self.finish["F27"], {"ci.M3", "ci.M4"})
        self.assertEqual(self.finish["E09"], {"F27"})

    def test_damaged_joint_inputs(self):
        gates = fw.read_catalog()[2]
        rows = list(fw.acceptance(gates, fw.MODULES).values())
        for mutation in ({"cases": "core=C02"}, {"cases": "core=C02,security=SEC999"},
                         {"driver": "../bad"}, {"targets": "M,D"}, {"negative_control": " "}):
            changed = [{**rows[0], **mutation}, *rows[1:]]
            with self.subTest(mutation=mutation), patch.object(fw, "table", return_value=changed), self.assertRaises(ValueError):
                fw.acceptance(gates, fw.MODULES)

    def test_reopen_only_transitive_followers(self):
        jobs = set(s.invalidated(self.finish, {"execution.M3"}))
        ports = set(s.invalidated(self.finish, {"SQ-PORTS"}))
        self.assertTrue({"F19", "F24", "E05", "execution.M3", "harness.M4"} <= jobs)
        self.assertTrue({"SQ-PORTS", "PK.Cloudflare.Abstractions", "SQ-BRIDGE", "F10"} <= ports)
        self.assertFalse({"execution.M2", "core.M4", "F27", "E09"} & (jobs | ports))
        self.assertNotIn("SQ-PORTS", jobs)
        self.assertFalse({"harness.M2", "cloudflare.M4", "PK.Cloudflare.Runtime", "F39"} & ports)
        for reopened in (jobs, ports):
            state = s.ready(self.start, self.finish, set(self.finish) - reopened)
            self.assertTrue(state["can_start"])
        with self.assertRaises(ValueError):
            s.invalidated(self.finish, {"typo"})

    def test_scenario_is_not_a_union_of_hosts(self):
        gates = fw.read_catalog()[2]
        spec = fw.acceptance(gates, fw.MODULES)
        packets = s.scenario_packets(gates, spec)
        self.assertEqual(packets["E09"]["runs"], {"D": ["F27@D"]})
        migration = packets["E07"]
        self.assertEqual(set(migration["runs"]), {"N"})
        for key, packet in packets.items():
            for host, proofs in packet["runs"].items():
                self.assertEqual(len(proofs), len(set(proofs)))
                self.assertFalse(s.missing_proofs(packet, host, set(proofs)))
                for k in proofs:
                    self.assertEqual(s.missing_proofs(packet, host, set(proofs) - {k}), [k])
        self.assertTrue({"F07@R", "F08@M", "F08@R", "F26@N", "F26@C"} <= set(migration["runs"]["N"]))
        self.assertIn("F14@B", packets["E03"]["runs"]["N"])
        for host, passed in (("R", set()), ("N", {"F26@W"}), ("W", {"F08@W"})):
            with self.assertRaises(ValueError):
                s.missing_proofs(migration, host, passed)
        for gate, targets in (("F08", "M"), ("F26", "M,C"), ("F07", "N,M"), ("F26", "N,N+,W")):
            with self.assertRaises(ValueError):
                s.scenario_packets(gates, {**spec, gate: {"targets": targets}})

    def test_real_bridges_and_required_cloud_evidence(self):
        reopened = set(s.invalidated(self.finish, {"SQ-TX"}))
        self.assertTrue({"reliability.M3", "F20", "F24"} <= reopened)
        self.assertFalse({"integration.M3", "harness.M3"} & reopened)
        gates = fw.read_catalog()[2]
        rows = fw.acceptance(gates, fw.MODULES)
        rows["F10"]["targets"] = "N,B"
        with patch.object(fw, "table", return_value=list(rows.values())), self.assertRaisesRegex(
                ValueError, "F10 incompatible"):
            fw.acceptance(gates, fw.MODULES)

    def test_manifest_rejects_mixed_builds_and_partial_proofs(self):
        gates = fw.read_catalog()[2]
        packet = s.scenario_packets(gates, fw.acceptance(gates, fw.MODULES))["E07"]
        build = dict(product="1"*40, plan="2"*40, design="3"*40, input="4"*64, toolchains="5"*64)
        rows = [dict(id=name, lane="N", build=build, status="passed", evidence="6"*64)
                for name in packet["runs"]["N"]]
        for item in rows:
            if item["id"].endswith("@C"):
                item.update(sourceLane="N", sourceEvidence="6"*64, evidence="7"*64)
        doc = dict(scenario="E07", target="N", build=build, proofs=rows)
        s.check_evidence(packet, "N", doc, build["design"])
        for delta in (dict(build=dict(build, toolchains="7"*64)), dict(lane="W"), dict(status="blocked"),
                      dict(id="F08@N"), dict(evidence="bad")):
            with self.subTest(delta=delta), self.assertRaises(ValueError):
                s.check_evidence(packet, "N", dict(doc, proofs=[dict(rows[0], **delta), *rows[1:]]), build["design"])
        for bad in (rows[1:], rows + [rows[0]]):
            with self.assertRaises(ValueError):
                s.check_evidence(packet, "N", dict(doc, proofs=bad), build["design"])

    def test_cloud_source_is_bound_to_the_same_gate_in_any_lane(self):
        packet = {"id": "Fixture", "runs": {"M": ["F09@M", "F09@N", "F09@C", "F17@N"]}}
        build = dict(product="1"*40, plan="2"*40, design="3"*40, input="4"*64, toolchains="5"*64)
        rows = [dict(id=k, lane="M", build=build, status="passed", evidence=str(i)*64)
                for i, k in enumerate(packet["runs"]["M"], 1)]
        rows[2].update(sourceLane="N", sourceEvidence=rows[1]["evidence"])
        doc = dict(scenario="Fixture", target="M", build=build, proofs=rows[::-1])
        s.check_evidence(packet, "M", doc, build["design"])
        for change in ({"sourceLane": "M"}, {"sourceEvidence": "4"*64}, {"evidence": "2"*64}):
            with self.assertRaises(ValueError):
                s.check_evidence(packet, "M", dict(doc, proofs=[*rows[:2], {**rows[2], **change}, rows[3]]),
                                 build["design"])
        for field in ("sourceLane", "sourceEvidence"):
            bad = {k: v for k, v in rows[2].items() if k != field}
            with self.assertRaises(ValueError):
                s.check_evidence(packet, "M", dict(doc, proofs=[*rows[:2], bad, rows[3]]), build["design"])
        gates = fw.read_catalog()[2]
        for record in s.scenario_packets(gates, fw.acceptance(gates, fw.MODULES)).values():
            for ids in record["runs"].values():
                for proof in ids:
                    if proof.endswith("@C"):
                        self.assertIn(proof[:-1] + "N", ids)

    def test_dropping_a_required_case_fails(self):
        gates = fw.read_catalog()[2]
        rows = fw.acceptance(gates, fw.MODULES)
        for gate, case in (("F25", "T04"), ("F26", "CF4"), ("F17", "REL09"), ("F24", "HA-14"),
                           ("F19", "EX29"), ("F34", "PJ12"), ("F39", "CF15")):
            changed = dict(rows[gate], cases=rows[gate]["cases"].replace("+" + case, ""))
            with patch.object(fw, "table", return_value=list({**rows, gate: changed}.values())), self.assertRaisesRegex(
                    ValueError, "missing required case"):
                fw.acceptance(gates, fw.MODULES)

    def test_review_lock_rejects_drift(self):
        lock = s.load(s.LOCK)
        s.validate_lock(lock)
        lock["files"]["gates.tsv"] = "0" * 64
        with self.assertRaises(ValueError):
            s.validate_lock(lock)
