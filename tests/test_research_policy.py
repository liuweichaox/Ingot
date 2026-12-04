import unittest
from ingot_core.artifacts import envelope
from ingot_compute.inference import CAPABILITY
from ingot_scientist.policy import decide

class PolicyTests(unittest.TestCase):
    def artifact(self,outcomes):
        rows=[{"id":str(i),"hypothesis":{"feature":"x","kind":k},"outcome":s}
              for i,(k,s) in enumerate(zip(("positive","negative","negligible"),outcomes))]
        return envelope(CAPABILITY,{},{"features":["x"]},{"hypotheses":rows},{})

    def test_conflict_priority(self):
        r=decide(self.artifact(["conflicting_evidence","replicated_association","inconclusive"]),["x"])
        self.assertEqual(r["status"],"conflicting_evidence")
        self.assertTrue(r["stop"])
        self.assertFalse(r["experiment_authorized"])

    def test_supported_and_gap(self):
        self.assertEqual(decide(self.artifact(["replicated_association","not_supported","not_supported"]),["x"])["status"],"association_supported")
        self.assertEqual(decide(self.artifact(["inconclusive","not_supported","not_supported"]),["x"])["status"],"evidence_gap")

    def test_reject_tampered_or_incomplete(self):
        a=self.artifact(["not_supported"]*3)
        a["body"]["result"]["hypotheses"][0]["outcome"]="replicated_association"
        with self.assertRaises(ValueError):
            decide(a,["x"])
        with self.assertRaises(ValueError):
            decide(self.artifact(["not_supported"]),["x"])
