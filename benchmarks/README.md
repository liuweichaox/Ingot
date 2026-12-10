# benchmarks — Scientific evaluation

[简体中文](README.zh-CN.md) · [Architecture](../ARCHITECTURE.md)

Version synthetic/public fixtures, baselines and evaluation protocols.

Implemented: a seeded synthetic benchmark (`synthetic.py`) that estimates null replicated-support, positive replication, conflict detection and causal interval coverage, checks deterministic safety gates for confounding, small samples, singular designs and grid budgets, and is covered by `tests/benchmarks/`.

It is a public synthetic benchmark, not an independent blind evaluation or a general false discovery rate, and it does not measure real industrial or model-reasoning performance. Public fixture versioning and baseline comparison protocols remain design goals.
