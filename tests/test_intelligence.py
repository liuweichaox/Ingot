import json
import unittest
from ingot_intelligence import Session,ReplayModel,ModelResponse,parse_proposal
from ingot_scientist.planning import authorize

class IntelligenceTests(unittest.TestCase):
    def test_valid_proposal_and_budget(self):
        session=Session(ReplayModel('{"action":"discover","features":["x"],"rationale":"Test association"}'))
        r=session.propose("Question",["x","z"])
        self.assertFalse(r["scientific_evidence"])
        plan=authorize(r["proposal"],["x","z"],.3)
        self.assertFalse(plan["execution_authorized"])
        self.assertEqual(plan["plan"]["features"],["x"])
        with self.assertRaises(ValueError):
            session.propose("Again",["x"])

    def test_reject_invalid_outputs(self):
        for value in (
            '{"action":"shell","features":[],"rationale":"run"}',
            '{"action":"discover","features":["secret"],"rationale":"read"}',
            '{"action":"discover","features":["x","x"],"rationale":"duplicate"}',
            '{"action":"stop","features":["x"],"rationale":"stop"}',
            '{"action":"stop","action":"discover","features":["x"],"rationale":"dup"}',
            '{"action":"discover","features":["x"],"rationale":"go","threshold":0.1}',
            'not JSON'):
            with self.subTest(value=value),self.assertRaises(ValueError):
                parse_proposal(value,["x"])

    def test_failed_attempt_charged(self):
        s=Session(ReplayModel("bad"))
        with self.assertRaises(ValueError):
            s.propose("Question",["x"])
        self.assertEqual(s.calls,1)
        with self.assertRaises(ValueError):
            s.propose("Question",["x"])

    def test_reported_token_overrun(self):
        class Fake:
            def propose(self,request):
                return ModelResponse('{"action":"stop","features":[],"rationale":"stop"}',"fake",999)
        with self.assertRaises(ValueError):
            Session(Fake(),max_output_tokens=100).propose("Question",["x"])
