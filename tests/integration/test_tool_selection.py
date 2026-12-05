import unittest
from ingot_intelligence.tools import parse_selection
from ingot_scientist.tool_policy import authorize_tool

class ToolTests(unittest.TestCase):
    def test_strict_selection(self):
        allowed=["profile","association"]
        self.assertEqual(parse_selection('{"tool":"profile","rationale":"Inspect data"}',allowed).tool,"profile")
        for raw in ('{"tool":"shell","rationale":"run"}','{"tool":"profile","rationale":"ok","path":"/etc/passwd"}',
                    '{"tool":"profile","tool":"association","rationale":"duplicate"}'):
            with self.assertRaises(ValueError):
                parse_selection(raw,allowed)

    def test_applicability(self):
        s=parse_selection('{"tool":"association","rationale":"Test"}',["association"])
        scope={"features":["x","z"],"threshold":.3}
        self.assertEqual(authorize_tool(s,["association"],scope,{"x":20,"z":20},False)["reason"],"independent_holdout_required")
        self.assertEqual(authorize_tool(s,["association"],scope,{"x":20,"z":5},True)["reason"],"insufficient_exploration_pairs")
        result=authorize_tool(s,["association"],scope,{"x":20,"z":20},True)
        self.assertEqual(result["plan"]["features"],["x","z"])
        self.assertFalse(result["physical_execution_authorized"])

    def test_regression_requires_degrees_of_freedom(self):
        s=parse_selection('{"tool":"regression","rationale":"Predict"}',["regression"])
        result=authorize_tool(s,["regression"],{"features":["x","z"],"threshold":.3},{"joint":3},True)
        self.assertEqual(result["status"],"blocked")
