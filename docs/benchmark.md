# Scientific benchmark / V0.3-G

[简体中文](benchmark.zh-CN.md)

Run from the repository root after `python -m pip install -e .`:

```bash
python -m pytest tests/benchmarks -q
python -c "import json; from benchmarks.synthetic import benchmark; print(json.dumps(benchmark(20261204, 100)))"
```

The first command asserts reproducibility and the safety gates; the second prints the same verified artifact. The project exposes no command-line entry point.

Public synthetic suite: independent Gaussian simulated data, 160 observations per dataset and 100 trials by default. A fixed seed supports reproduction. Metrics include replicated positive support under zero correlation, positive replication, opposite-direction conflict detection, interval coverage and absolute error for a known linear causal effect.

Hard gates: latent confounding rejection, insufficient-sample rejection, singular-design rejection, finite-grid optimum recovery and budget compliance. Monte Carlo rates have sampling uncertainty and are not fixed release gates or general FDR estimates.

This public synthetic algorithm benchmark does not replace blinded evaluation, real scientific validation, LLM reasoning assessment or resource isolation tests.
