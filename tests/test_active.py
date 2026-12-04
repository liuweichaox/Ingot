import unittest
from ingot_compute.active import select,CAPABILITY
from ingot_scientist.active import propose
from ingot_data.table import Schema,Variable,TableSnapshot
from ingot_core import DatasetRef
from ingot_core.artifacts import verify

class ActiveTests(unittest.TestCase):
    def test_information_and_budget(self):
        rows=[(-1,),(-.1,),(0,),(.1,),(1,)]
        args=(rows,[(-1,),(0,),(1,)],[1,1,1],2,2)
        a=select(*args)
        self.assertEqual(a,select(*args))
        self.assertIn(a["selected"][0]["point"],[(-1.,),(1.,)])
        self.assertEqual(len(a["selected"]),2)
        self.assertLessEqual(a["spent"],2)
        self.assertAlmostEqual(a["logdet_gain"],sum(r["logdet_gain"] for r in a["selected"]))
        self.assertEqual(select(*args[:3],0,2)["status"],"no_affordable_candidate")

    def test_cost_and_invalid_design(self):
        rows=[(-1,),(-.1,),(0,),(.1,),(1,)]
        a=select(rows,[(-1,),(0,)],[100,1],100,1)
        self.assertEqual(a["selected"][0]["point"],(0.,))
        for candidates,costs in [([(2,)],[1]),([(0,),(0,)],[1,1]),([(0,)],[0])]:
            with self.assertRaises(ValueError):
                select(rows,candidates,costs,10,2)
        with self.assertRaises(ValueError):
            select([(i,i) for i in range(6)],[(1,1)],[1],1,1)

    def test_proposal(self):
        schema=Schema("id",(Variable("x","1"),Variable("y","1","response")))
        rows=tuple((float(i),float(i*i)) for i in range(5))
        table=TableSnapshot(DatasetRef("a"*64),schema,tuple(map(str,range(5))),rows,())
        spec={"features":["x"],"question":"Synthetic design","protocol":"fixture/1",
              "candidates":[{"point":{"x":0},"cost":1},{"point":{"x":4},"cost":1}],"budget":1,"max_runs":1}
        a=propose(table,spec,select,CAPABILITY,{})
        self.assertTrue(verify(a))
        self.assertFalse(a["body"]["result"]["execution_authorized"])
        self.assertEqual(a["body"]["result"]["status"],"requires_review")
