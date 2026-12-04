import unittest
from ingot_compute.design import design,CAPABILITY
from ingot_scientist.experiments import propose_design
from ingot_scientist.feedback import review,collect,planned_runs
from ingot_data.feedback import augmented_csv
from ingot_data.table import Schema,Variable,TableSnapshot
from ingot_core import DatasetRef
from ingot_core.artifacts import verify

class FeedbackTests(unittest.TestCase):
    def setUp(self):
        self.schema=Schema("id",(Variable("x","1"),Variable("y","1","response")))
        spec={"factors":["x"],"levels":{"x":[0,1]},"question":"Synthetic","protocol":"fixture","replicates":2,"seed":42,"cost_per_run":1,"budget":4}
        self.proposal=propose_design(self.schema,spec,design,CAPABILITY)
        self.approval=review(self.proposal,"fixture","accepted_for_manual_reviewed_work","Synthetic only")
        self.rows=[{"run_id":r["run_id"],"point":r["point"],"status":"completed","response":2.0,"actual_cost":1,"note":"Synthetic"} for r in planned_runs(self.proposal)]
    def collect(self):
        return collect(self.proposal,self.approval,self.rows,self.schema,"fixture","simulation/1","synthetic")
    def test_feedback_and_augmentation(self):
        a=self.collect()
        self.assertTrue(verify(a))
        self.assertFalse(a["body"]["result"]["externally_verified"])
        table=TableSnapshot(DatasetRef("a"*64),self.schema,("old",),((0.,1.),),())
        with self.assertRaises(ValueError):
            augmented_csv(table,a)
        self.assertEqual(len(augmented_csv(table,a,True).splitlines()),6)
    def test_failure_and_overrun(self):
        self.rows[0].update(status="failed",response=None,actual_cost=2)
        a=self.collect()
        self.assertTrue(a["body"]["result"]["budget_exceeded"])
        self.assertEqual(a["body"]["result"]["records"][0]["status"],"failed")
    def test_reject_mismatch(self):
        self.rows[0]["point"]={"x":3}
        with self.assertRaises(ValueError):
            self.collect()
    def test_rejected_review(self):
        self.approval=review(self.proposal,"fixture","rejected","Not suitable")
        with self.assertRaises(ValueError):
            self.collect()
