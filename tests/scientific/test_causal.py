import unittest
from itertools import product
from ingot_discovery.causal import DAG,check_backdoor,identify
from ingot_compute.causal import estimate

class CausalTests(unittest.TestCase):
    def test_confounder(self):
        g=DAG(("x","y","z"),(("z","x"),("z","y"),("x","y")),("x","y","z"))
        self.assertFalse(check_backdoor(g,"x","y",())[0])
        self.assertEqual(identify(g,"x","y"),("z",))

    def test_unobserved_confounder(self):
        g=DAG(("x","y","u"),(("u","x"),("u","y"),("x","y")),("x","y"))
        self.assertIsNone(identify(g,"x","y"))

    def test_mediator_and_collider(self):
        g=DAG(("x","y","m","a","b","c"),(("x","m"),("m","y"),("a","x"),("a","c"),("b","c"),("b","y")),("x","y","m","a","b","c"))
        self.assertTrue(check_backdoor(g,"x","y",())[0])
        self.assertFalse(check_backdoor(g,"x","y",("m",))[0])
        self.assertFalse(check_backdoor(g,"x","y",("c",))[0])

    def test_cycle(self):
        with self.assertRaises(ValueError):
            DAG(("x","y"),(("x","y"),("y","x")),("x","y"))

    def test_effect_truth(self):
        rows=[(3*z+u,z,-2*(3*z+u)+10*z+e) for z,u,e in product(range(-4,5),(-1,1),(-.1,.1))]
        effect=estimate(rows)
        self.assertAlmostEqual(effect.estimate,-2)
        self.assertGreater(effect.robust_se,0)
        self.assertLess(effect.interval95[0],-2)
        self.assertGreater(effect.interval95[1],-2)

    def test_reject_singular(self):
        with self.assertRaises(ValueError):
            estimate([(i,2*i,3*i) for i in range(30)])
