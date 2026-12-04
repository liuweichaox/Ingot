import unittest
import itertools
from pathlib import Path
from tempfile import TemporaryDirectory
from ingot_compute.multivariate import fit,evaluate,diagnostics,CAPABILITY
from ingot_scientist.multivariate import analyze
from ingot_data.table import Schema,Variable,load_table
from ingot_core.artifacts import verify

def fixture():
    # Fully crossed synthetic structural model: x=3z+u, y=-2x+10z+e.
    return [(3*z+u,z,-2*(3*z+u)+10*z+e) for z,u,e in itertools.product(range(-4,5),(-1,1),(-.1,.1))]

class MultivariateTests(unittest.TestCase):
    def test_known_truth_and_reversal(self):
        rows=fixture()
        model=fit(rows)
        self.assertAlmostEqual(model.coefficients[0],-2)
        self.assertAlmostEqual(model.coefficients[1],10)
        self.assertAlmostEqual(evaluate(model,rows)["rmse"],.1)
        d=diagnostics(rows)[0]
        self.assertGreater(d["marginal_r"],0)
        self.assertLess(d["partial_r"],0)
        self.assertTrue(d["sign_reversal"])

    def test_rank_and_sample_rejection(self):
        for rows in ([(i,2*i,i+1) for i in range(10)],[(1,2,3),(2,3,4),(3,5,6)]):
            with self.assertRaises(ValueError):
                fit(rows)

    def test_workflow_same_complete_cases(self):
        schema=Schema("id",(Variable("x","1"),Variable("z","1"),Variable("y","1","response")))
        with TemporaryDirectory() as d:
            a,b=Path(d)/"a.csv",Path(d)/"b.csv"
            for path,prefix in ((a,"a"),(b,"b")):
                path.write_text("id,x,z,y\n"+"".join(f"{prefix}{i},{x},{z},{y}\n" for i,(x,z,y) in enumerate(fixture()))+f"{prefix}missing,1,,2\n")
            train,test=load_table(a,schema),load_table(b,schema)
            report=analyze(train,test,["x","z"],fit,evaluate,diagnostics,CAPABILITY,{"numpy":"test"})
            self.assertTrue(verify(report))
            result=report["body"]["result"]
            self.assertEqual(report["body"]["inputs"]["validation_excluded"],1)
            self.assertTrue(all(c["validation"]["n"]==result["validation"]["n"] for c in result["single_feature_comparisons"]))
            with self.assertRaises(ValueError):
                analyze(train,train,["x","z"],fit,evaluate,diagnostics,CAPABILITY,{})
