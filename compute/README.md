# compute — Scientific computing

[简体中文](README.zh-CN.md) · [Architecture](../ARCHITECTURE.md)

Execute numerical methods and return artifacts, assumptions and uncertainty; independent of LLMs and databases.

Implemented capabilities:

- descriptive profiling and pairwise associations, with explicit denominators
- single-feature least squares with held-out error metrics
- multivariate least squares, conditional association and collinearity diagnostics
- approximate simultaneous Fisher intervals for prespecified correlations
- ordinary least-squares standard errors and linear adjustment with HC3 robust uncertainty
- two-level full-factorial design, greedy cost-aware D-optimal augmentation and fixed-hyperparameter Gaussian-process acquisition
- quadratic response surfaces, bounded grid search over a predictive surrogate and a deterministic Pareto front

Every method returns an artifact carrying inputs, parameters, environment, assumptions and uncertainty, and this subsystem imports no database, model client or application code. These are baselines, not evidence of scientific validity. Deep learning, reinforcement learning, symbolic regression and simulation remain design goals.
