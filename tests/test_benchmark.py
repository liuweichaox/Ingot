import unittest
from benchmarks.synthetic import benchmark
from ingot_core.artifacts import verify

class BenchmarkTests(unittest.TestCase):
    def test_reproducible_public_suite(self):
        a=benchmark(42,20)
        b=benchmark(42,20)
        self.assertTrue(verify(a))
        self.assertEqual(a,b)
        result=a["body"]["result"]
        self.assertTrue(result["passed"])
        for key in ("null_replicated_support","positive_replication","conflict_detection","causal_interval_coverage"):
            value=result["metrics"][key]
            self.assertEqual(value["denominator"],20)
            self.assertEqual(value["rate"],value["count"]/20)

    def test_invalid_budget(self):
        for seed,trials in ((-1,20),(42,0),(42,1001)):
            with self.assertRaises(ValueError):
                benchmark(seed,trials)
