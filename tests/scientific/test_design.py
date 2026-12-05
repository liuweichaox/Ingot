import unittest
from collections import Counter
from ingot_compute.design import design,CAPABILITY
from ingot_data.table import Schema,Variable
from ingot_scientist.experiments import propose_design
from ingot_core.artifacts import verify

class DesignTests(unittest.TestCase):
    def test_balance_reproduction_and_budget(self):
        args=(((0,1),(10,20)),3,42,2,24)
        a=design(*args)
        self.assertEqual(a,design(*args))
        self.assertEqual(a["required_runs"],12)
        self.assertEqual(a["pure_error_df"],8)
        self.assertEqual(set(Counter(r["levels"] for r in a["runs"]).values()),{3})
        self.assertEqual(len({r["run_id"] for r in a["runs"]}),12)
        self.assertEqual(design(*args[:-1],23)["runs"],[])

    def test_review_and_bounds(self):
        schema=Schema("id",(Variable("x","1","feature",0,1),Variable("y","1","response")))
        spec={"question":"Synthetic test","protocol":"fixture/1","factors":["x"],"levels":{"x":[0,1]},
              "replicates":2,"seed":42,"cost_per_run":1,"budget":4}
        a=propose_design(schema,spec,design,CAPABILITY)
        self.assertTrue(verify(a))
        self.assertEqual(a["body"]["result"]["status"],"requires_review")
        self.assertFalse(a["body"]["result"]["execution_authorized"])
        spec["levels"]["x"]=[0,2]
        with self.assertRaises(ValueError):
            propose_design(schema,spec,design,CAPABILITY)
