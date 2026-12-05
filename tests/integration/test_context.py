import unittest
from ingot_core.artifacts import Capability,envelope,digest
from ingot_scientist.context import build_context,freeze_plan
from ingot_intelligence import Session,ModelResponse

class ContextTests(unittest.TestCase):
    def test_bounded_context_and_model_delivery(self):
        k=envelope(Capability("ingot.knowledge.retrieve","1","a","b",()),{}, {},{"matches":[]},{})
        e=envelope(Capability("ingot.scientist.exploration_context","1","a","b",()),{}, {},{"features":{"x":{"n":20,"r":.5}}},{})
        ctx=build_context(k,e,["x"])
        self.assertEqual(ctx["context_sha256"],digest(ctx["context"]))
        class Spy:
            def propose(self,request):
                self.request=request
                return ModelResponse('{"action":"discover","features":["x"],"rationale":"Review association"}',"spy",20)
        m=Spy()
        Session(m).propose("Question",["x"],context=ctx["context"])
        self.assertEqual(m.request.context,ctx["context"])
        self.assertNotIn("validation",m.request.context)

    def test_frozen_family_and_stop(self):
        plan=freeze_plan({"action":"discover","features":["x"]},["x","z"],.3)["plan"]
        self.assertEqual(plan["confirmatory_features"],["x","z"])
        self.assertEqual(plan["priority_features"],["x"])
        self.assertEqual(freeze_plan({"action":"stop","features":[]},["x"],.3)["plan"]["confirmatory_features"],[])
        with self.assertRaises(ValueError):
            freeze_plan({"action":"discover","features":["secret"]},["x"],.3)

    def test_context_size(self):
        class Never:
            def propose(self,request):
                raise AssertionError("Must reject before invocation")
        with self.assertRaises(ValueError):
            Session(Never()).propose("Question",["x"],context={"huge":"x"*17000})
