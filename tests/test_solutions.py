import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from ingot_compute.multivariate import fit,evaluate
from ingot_compute.optimization import search,CAPABILITY
from ingot_discovery.solutions import SolutionPolicy,gate,assess_candidates
from ingot_scientist.solutions import solve
from ingot_data.table import Schema,Variable,load_table
from ingot_core.artifacts import verify

class SolutionTests(unittest.TestCase):
    def test_grid_and_budget(self):
        model=fit([(0,0,0),(0,1,1),(1,0,2),(1,1,3),(0.5,0.5,1.5)])
        r=search(model,((0,1),(0,1)),(0,0),(1,1),"maximize",1)
        self.assertEqual(r["feasible_count"],3)
        self.assertEqual(r["budget_rejected"],1)
        self.assertEqual(r["candidates"][0]["point"],(1,0))
        self.assertEqual(search(model,((0,1),(0,1)),(1,1),(1,1),"minimize",1)["candidates"][0]["point"],(0,1))
        with self.assertRaises(ValueError):
            search(model,((0,2),(0,1)),(0,0),(1,1),"maximize",1)

    def test_gate_and_proposal_status(self):
        p=SolutionPolicy(.5,.1)
        self.assertFalse(gate({"rmse":1,"training_mean_baseline_rmse":2},p)[0])
        self.assertFalse(gate({"rmse":.2,"training_mean_baseline_rmse":.1},p)[0])
        rows=assess_candidates({"reference_prediction":0,"candidates":[{"point":(1,),"predicted_response":1,"change_cost":1}]},
                               "maximize",p,"context")
        self.assertFalse(rows[0]["execution_authorized"])
        self.assertEqual(rows[0]["status"],"requires_experimental_validation")

    def test_workflow(self):
        schema=Schema("id",(Variable("x","1"),Variable("y","1","response")))
        with TemporaryDirectory() as d:
            a,b=Path(d)/"a.csv",Path(d)/"b.csv"
            for path,prefix in ((a,"a"),(b,"b")):
                path.write_text("id,x,y\n"+"".join(f"{prefix}{i},{i},{2*i+1}\n" for i in range(8)))
            train,test=load_table(a,schema),load_table(b,schema)
            spec={"features":["x"],"axes":{"x":[0,2,4,6]},"reference":{"x":0},"costs":{"x":1},"budget":4,"direction":"maximize"}
            args=(fit,evaluate,search,gate,assess_candidates,CAPABILITY,{"numpy":"test"})
            report=solve(train,test,spec,SolutionPolicy(.01,1),*args)
            self.assertTrue(verify(report))
            self.assertEqual(report["body"]["result"]["candidates"][0]["point"],(4,))
            with self.assertRaises(ValueError):
                solve(train,train,spec,SolutionPolicy(.01,1),*args)
            b.write_text("id,x,y\n"+"".join(f"b{i},{i},{-2*i}\n" for i in range(8)))
            report=solve(train,load_table(b,schema),spec,SolutionPolicy(.01,1),*args)
            self.assertEqual(report["body"]["result"]["status"],"model_rejected")
            self.assertEqual(report["body"]["result"]["candidates"],[])
