import json
import math
import tempfile
import unittest
from pathlib import Path
from ingot_core import DatasetRef
from ingot_data import load_csv
from ingot_compute import pearson, METHOD
from ingot_discovery import assess
from ingot_scientist import Question, investigate
from ingot_cli import main

class ResearchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def csv(self, name, text):
        p = self.root / name
        p.write_text(text, encoding="utf-8")
        return p

    def sample(self, name, offset=0, reverse=False):
        return self.csv(name, "x,y\n" + "".join(
            f"{i+offset},{(-1 if reverse else 1)*(2*i+((i%3)-1)*.7)+offset}\n"
            for i in range(1,25)))

    def test_quality_and_hash(self):
        p = self.csv("a.csv", "x,y\n1,2\n,3\n4,NaN\n5,6\n")
        d = load_csv(p,"x","y")
        self.assertEqual((d.quality.rows,d.quality.usable,d.quality.missing,d.quality.invalid),(4,2,1,1))
        self.assertEqual(d,load_csv(p,"x","y"))
        self.assertEqual(len(d.ref.sha256),64)

    def test_invalid_header_and_row(self):
        for content in ("x,x\n1,2\n","x,y\n1\n","x,z\n1,2\n"):
            with self.subTest(content=content), self.assertRaises(ValueError):
                load_csv(self.csv("bad.csv",content),"x","y")

    def test_constant_and_small(self):
        self.assertIsNone(pearson(((1.,2.),)*8).r)
        self.assertIsNone(pearson(((1.,2.),(2.,3.))).r)

    def test_perfect_boundary(self):
        r=pearson(tuple((float(i),2.*i) for i in range(12)))
        self.assertAlmostEqual(r.r,1)
        self.assertIsNone(r.ci95)

    def test_known_correlation(self):
        r=pearson(((1.,2.),(2.,1.),(3.,4.),(4.,3.),(5.,6.),(6.,5.)))
        self.assertAlmostEqual(r.r,29/35)
        self.assertLess(r.ci95[0],r.r)
        self.assertGreater(r.ci95[1],r.r)

    def test_negative_evidence(self):
        a=load_csv(self.sample("a.csv"),"x","y")
        b=load_csv(self.sample("b.csv",100,True),"x","y")
        report=investigate(a,b,Question("test positive", "positive",.5),pearson,assess,METHOD)
        self.assertEqual(report["outcome"],"not_supported")
        self.assertLess(report["stages"]["validation"]["result"]["r"],0)

    def test_reproducible_supported_association(self):
        a=load_csv(self.sample("a.csv"),"x","y")
        b=load_csv(self.sample("b.csv",100),"x","y")
        q=Question("positive association","positive",.5)
        result=investigate(a,b,q,pearson,assess,METHOD)
        self.assertEqual(result["outcome"],"supported_association")
        self.assertEqual(result,investigate(a,b,q,pearson,assess,METHOD))

    def test_reject_same_and_overlapping_pairs(self):
        a=load_csv(self.sample("a.csv"),"x","y")
        q=Question("test","positive",.5)
        with self.assertRaises(ValueError):
            investigate(a,a,q,pearson,assess,METHOD)
        b=load_csv(self.csv("b.csv","x,y\n"+ "\n".join(f"{x},{y}" for x,y in a.pairs)),"x","y")
        with self.assertRaises(ValueError):
            investigate(a,b,q,pearson,assess,METHOD)

    def test_cli_and_exclusive_output(self):
        a,b=self.sample("a.csv"),self.sample("b.csv",100)
        output=self.root/"report.json"
        args=["--explore",str(a),"--validate",str(b),"--x","x","--y","y",
              "--question","test","--direction","positive","--minimum-effect",".5","--output",str(output)]
        self.assertEqual(main(args),0)
        self.assertEqual(json.loads(output.read_text())["outcome"],"supported_association")
        with self.assertRaises(SystemExit) as e:
            main(args)
        self.assertEqual(e.exception.code,2)

if __name__=="__main__":
    unittest.main()
