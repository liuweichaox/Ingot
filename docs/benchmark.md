# Scientific benchmark / V0.3-G

[简体中文](benchmark.zh-CN.md)

After [installing Ingot](../README.md), run these commands from the repository root. No development dependencies, model credentials or industrial data are needed.

```bash
git rev-parse HEAD
python -m benchmarks.synthetic
```

The first command identifies the revision. The second runs 100 trials with seed `20261204`, verifies the report digest and prints JSON. It exits with code 0 when all five gates pass. A failed gate still produces a report and returns code 1. The digest includes environment details, so compare parameters, gates and metrics across environments.

Share independent runs or discrepancies in a [reproduction report](https://github.com/liuweichaox/Ingot/issues/new?template=reproduction.md). Omit private data. With development dependencies installed, run `python -m pytest tests/benchmarks -q` to check report output and failure handling. The repeatability test uses seed 42 and 20 trials.

Public synthetic suite: independent Gaussian simulated data, 160 observations per dataset and 100 trials by default. A fixed seed supports reproduction. Metrics include replicated positive support under zero correlation, positive replication, opposite-direction conflict detection, interval coverage and absolute error for a known linear causal effect.

Hard gates: latent confounding rejection, insufficient-sample rejection, singular-design rejection, finite-grid optimum recovery and budget compliance. Monte Carlo rates have sampling uncertainty and are not fixed release gates or general FDR estimates.

This public synthetic algorithm benchmark does not replace blinded evaluation, real scientific validation, LLM reasoning assessment or resource isolation tests.
