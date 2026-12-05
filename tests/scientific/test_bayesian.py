import unittest
from ingot_compute.bayesian import recommend

class BayesianTests(unittest.TestCase):
    def setUp(self):
        self.rows=[(x,-(x-.4)**2) for x in (-1.,-.6,-.2,0.,.8,1.)]
        self.points=[(-.5,),(.4,),(.9,)]
    def call(self,**kwargs):
        opts=dict(rows=self.rows,candidates=self.points,costs=[1,1,1],budget=1,direction="maximize",
                  acquisition="ei",length_scale=1.,noise=.05,beta=2.,xi=0.)
        opts.update(kwargs)
        return recommend(**opts)
    def test_reproducible_and_bounded(self):
        a=self.call()
        self.assertEqual(a,self.call())
        self.assertEqual(a["status"],"selected")
        self.assertLessEqual(a["selected"]["cost"],1)
        self.assertTrue(all(v["latent_sd"]>=0 for v in a["ranking"]))
        self.assertEqual(self.call(budget=0)["status"],"no_affordable_candidate")
    def test_direction_symmetry(self):
        a=self.call()
        b=self.call(rows=[(x,-y) for x,y in self.rows],direction="minimize")
        self.assertEqual(a["selected"]["candidate_index"],b["selected"]["candidate_index"])
        self.assertAlmostEqual(a["selected"]["predicted_mean"],-b["selected"]["predicted_mean"])
    def test_ucb_and_invalid(self):
        self.assertEqual(self.call(acquisition="ucb")["status"],"selected")
        for opts in ({"candidates":[(2.,)],"costs":[1]},{"noise":0},{"costs":[0,1,1]},
                     {"candidates":[(.4,),(.4,)],"costs":[1,1]}):
            with self.assertRaises(ValueError):
                self.call(**opts)
