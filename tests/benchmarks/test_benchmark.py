import json
import subprocess
import sys
import unittest
from unittest.mock import patch
from benchmarks.synthetic import benchmark, main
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

    def test_module_prints_verifiable_report(self):
        run = subprocess.run(
            [sys.executable, "-m", "benchmarks.synthetic"],
            capture_output=True, text=True, check=True,
        )
        report = json.loads(run.stdout)
        self.assertTrue(verify(report))
        self.assertTrue(report["body"]["result"]["passed"])
        self.assertEqual(report["body"]["parameters"]["seed"], 20261204)
        self.assertEqual(report["body"]["parameters"]["trials"], 100)

    def test_failed_gate_preserves_report(self):
        from ingot_core.artifacts import digest

        body = {"result": {"passed": False}}
        report = {"body": body, "sha256": digest(body)}
        with patch("benchmarks.synthetic.benchmark", return_value=report), patch("builtins.print") as output:
            self.assertEqual(main(), 1)
            self.assertEqual(json.loads(output.call_args.args[0]), report)
            body["result"]["passed"] = True
            with self.assertRaises(ValueError):
                main()
            output.assert_called_once()
