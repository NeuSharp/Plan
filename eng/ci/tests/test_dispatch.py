from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import dispatch
import graph
from checks import load


class DispatchChecks(unittest.TestCase):
    def setUp(self):
        self.design = load(graph.INPUTS)["commit"]
        self.nodes = {node["id"]: node for node in load(graph.GRAPH)["nodes"]}
        self.parents = graph.dependencies(self.nodes)
        self.row = dict(id="SQ-BUILD", commit="a"*40, pr=1, run=2, evidence="b"*64)

    def batch(self, done, requested):
        state = dict(design=self.design, accepted=[dict(self.row, id=t) for t in done])
        return dict(dispatch.preflight(self.nodes, self.parents,
                                       dispatch.accepted(state, self.design), requested))

    def test_bootstrap_is_parallel_but_requires_integration(self):
        result = self.batch([], ["SQ-BUILD", "SQ-CI", "SQ-SURFACE", "SQ-ORACLE"])
        self.assertEqual(result["SQ-BUILD"], [])
        self.assertIn("SQ-BUILD", result["SQ-CI"])
        with self.assertRaisesRegex(ValueError, "start dependencies"):
            self.batch([], ["SQ-BUILD", "SQ-PORTS"])

    def test_bridge_does_not_count_as_accepted_in_the_same_batch(self):
        result = self.batch(["SQ-BUILD", "SQ-CI", "SQ-SURFACE", "SQ-CORE", "SQ-PORTS"],
                            ["SQ-BRIDGE", "SQ-D1", "SQ-DO"])
        self.assertEqual(result, {"SQ-BRIDGE": [], "SQ-D1": ["SQ-BRIDGE"], "SQ-DO": ["SQ-BRIDGE"]})

    def test_unknown_duplicate_accepted_and_incomplete(self):
        for done, request in [(["SQ-CI"], ["SQ-PORTS"]), (["SQ-UNKNOWN"], ["SQ-BUILD"]),
                              ([], ["SQ-BOGUS"]), ([], ["SQ-CI"]*2), ([], []),
                              (["SQ-BUILD"]*2, ["SQ-PORTS"]), (["SQ-BUILD"], ["SQ-BUILD"])]:
            with self.subTest(done=done, request=request), self.assertRaises(ValueError):
                self.batch(done, request)

    def test_ledger_must_match_design_and_schema(self):
        states = [dict(design="0"*40, accepted=[]), {}, dict(design=self.design, accepted={}),
                  dict(design=self.design, accepted=[], unknown=1)]
        for edit in (dict(pr=True), dict(run=0), dict(commit="a"), dict(evidence="0"*64),
                     dict(commit="A"*40), dict(id=1), dict(extra=True)):
            states.append(dict(design=self.design, accepted=[dict(self.row, **edit)]))
        for state in states:
            with self.subTest(state=state), self.assertRaises(ValueError):
                dispatch.accepted(state, self.design)
