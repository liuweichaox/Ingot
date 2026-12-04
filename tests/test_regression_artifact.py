import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from ingot_core.artifacts import verify
from ingot_compute.regression import fit,evaluate,CAPABILITY
from ingot_data.table import Schema,Variable,load_table
from ingot_scientist.regression import regression_report

class RegressionTests(unittest.TestCase):
    def test_known_linear_truth(self):
        model=fit([(1.,3.),(2.,5.),(3.,7.)])
        self.assertAlmostEqual(model.slope,2)
        self.assertAlmostEqual(model.intercept,1)
        result=evaluate(model,[(4.,9.),(5.,11.)])
        self.assertAlmostEqual(result["rmse"],0)
        self.assertEqual(result["outside_training_range"],2)
        self.assertGreater(result["training_mean_baseline_rmse"],0)

    def test_constant_predictor(self):
        with self.assertRaises(ValueError):
            fit([(1.,2.),(1.,3.),(1.,4.)])

    def test_artifact_and_overlap(self):
        schema=Schema("id",(Variable("x","1"),Variable("y","1","response")))
        with TemporaryDirectory() as root:
            a,b=Path(root)/"a.csv",Path(root)/"b.csv"
            a.write_text("id,x,y\na,1,3\nb,2,5\nc,3,7\n")
            b.write_text("id,x,y\nd,4,9\ne,5,11\n")
            train,test=load_table(a,schema),load_table(b,schema)
            run=lambda:regression_report(train,test,"x",fit,evaluate,CAPABILITY)
            report=run()
            self.assertEqual(report,run())
            self.assertTrue(verify(report))
            report["body"]["result"]["model"]["slope"]=999
            self.assertFalse(verify(report))
            b.write_text("id,x,y\na,4,9\ne,5,11\n")
            with self.assertRaises(ValueError):
                regression_report(train,load_table(b,schema),"x",fit,evaluate,CAPABILITY)

    def test_negative_predictive_evidence(self):
        model=fit([(1.,3.),(2.,5.),(3.,7.)])
        result=evaluate(model,[(1.,7.),(2.,5.),(3.,3.)])
        self.assertGreater(result["rmse"],result["training_mean_baseline_rmse"])
