import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from ingot_data.table import Schema,Variable,load_table
from ingot_compute.inference import estimate,CAPABILITY
from ingot_discovery.hypotheses import Hypothesis,assess_interval,combine
from ingot_scientist.discovery import discover
from ingot_core.artifacts import verify

class DiscoveryTests(unittest.TestCase):
    def test_competing_regions(self):
        outcomes=[assess_interval(Hypothesis("x","y",kind,.3),40,(.6,.9)).status
                  for kind in ("positive","negative","negligible")]
        self.assertEqual(outcomes,["supported","counterevidence","counterevidence"])
        self.assertEqual(assess_interval(Hypothesis("x","y","negligible",.3),40,(-.1,.1)).status,"supported")
        self.assertEqual(assess_interval(Hypothesis("x","y","positive",.3),40,(.3,.3)).status,"inconclusive")

    def test_conflict_and_insufficient(self):
        h=Hypothesis("x","y","positive",.3)
        self.assertEqual(combine([assess_interval(h,40,(.5,.9)),assess_interval(h,40,(-.9,-.5))]),"conflicting_evidence")
        self.assertEqual(assess_interval(h,3,(.8,.9)).status,"inconclusive")
        self.assertEqual(assess_interval(h,40,None).status,"inconclusive")

    def test_multiple_comparison_adjustment(self):
        pairs=tuple((float(i),i+((i%5)-2)*3.) for i in range(30))
        a,b=estimate(pairs,1),estimate(pairs,5)
        self.assertLess(b.interval[0],a.interval[0])
        self.assertGreater(b.interval[1],a.interval[1])
        self.assertEqual(a.r,b.r)

    def test_workflow_and_overlap(self):
        schema=Schema("id",(Variable("x","1"),Variable("z","1"),Variable("y","1","response")))
        with TemporaryDirectory() as d:
            a,b=Path(d)/"a.csv",Path(d)/"b.csv"
            def fixture(prefix,sign):
                return "id,x,z,y\n"+"".join(f"{prefix}{i},{i},{i%5},{sign*(2*i+((i%3)-1)*.7)}\n" for i in range(1,41))
            a.write_text(fixture("a",1))
            b.write_text(fixture("b",-1))
            x,y=load_table(a,schema),load_table(b,schema)
            report=discover(x,y,["x","z"],.3,Hypothesis,estimate,assess_interval,combine,CAPABILITY)
            self.assertTrue(verify(report))
            results=report["body"]["result"]["hypotheses"]
            self.assertEqual(len(results),6)
            self.assertEqual(results[0]["outcome"],"conflicting_evidence")
            self.assertEqual(report["body"]["parameters"]["family_size"],2)
            with self.assertRaises(ValueError):
                discover(x,x,["x"],.3,Hypothesis,estimate,assess_interval,combine,CAPABILITY)
            with self.assertRaises(ValueError):
                discover(x,y,["x","x"],.3,Hypothesis,estimate,assess_interval,combine,CAPABILITY)
