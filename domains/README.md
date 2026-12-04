# domains — Domain extensions

[简体中文](README.zh-CN.md) · [Architecture](../ARCHITECTURE.md)

Supply domain constraints, semantics and validation methods through ports.

Status: initial industrial dataset, batch holdout and descriptive within-batch association checks implemented. Industrial validation pending.

## Planned capabilities

- `industrial/`
- `biology/`
- `biomanufacturing/`
- `chemistry/`
- `materials/`
- `physics/`

The industrial extension also provides training-only linear regression and per-held-out-batch error metrics against a training-mean baseline. This is descriptive historical evaluation, not prospective acceptance.

Industrial feasibility checks support named parameters with declared units, inclusive bounds, linear joint limits, fixed and reference-change costs, and a budget. Coefficients must be supplied in compatible units by domain experts. Feasibility is not safety certification or experiment approval.

Bounded Pareto grid search combines declared industrial constraints, caller-supplied linear predictive objectives and cost minimization. It rejects marginal extrapolation and retains nondominated trade-offs. Surrogate provenance is declared, not independently verified; the grid is limited to 2000 points.

The initial screening workflow links batch association, training-only regression, per-batch error gates and constrained Pareto search for one predictor and multiple responses. It records blockers and a content digest; no experiment approval or feedback integration yet.

The industrial experiment adapter converts a screened single-response candidate into a review-only proposal, reuses local review and feedback collection, and compares measured and predicted responses. Attestations are unauthenticated; batch-aware training augmentation and campaign integration remain pending.

Industrial research state appends reviewed completed observations to training only, retains failed-round metadata and budget accounting, and stops before reusing a historical holdout as fresh confirmation. Fresh-holdout enrollment and persistent campaign storage remain pending.

Holdout renewal now resumes a paused industrial research state with disjoint experiment, batch and sample identifiers, matching columns and declared source kind. Retired holdouts enter historical training and their split references are retained. Independence and freshness remain attestations; persistence and CLI are not yet implemented.

Local industrial checkpoints support versioned JSON save/load, exclusive creation, bounded reads, content checksum and structural checks. They are not authenticated, transactional or rollback-proof.

The `ingot industrial` CLI exposes `init`, `screen`, `propose`, `review`, `feedback`, `renew` and `status`. Use `--help` for each command. Feedback recomputes the screening proposal from the same checkpoint, specification, schema, candidate index and protocol; the review must match its digest. Outputs are exclusively created, not overwritten. Local checkpoints do not prevent rollback or concurrent forks.

### Two-round synthetic CLI demo
From the repository root run `uv sync --locked` and `uv run --locked python examples/industrial/demo.py --output industrial-demo-output`. The output directory must not exist. The demo uses `demo-schema.json`, not the existing multivariate schema. Expected final status: `round_limit`, two rounds, cost 6 of budget 10. All measurements and reviews are synthetic fixtures, not industrial validation. Inspect the final state with `uv run --locked ingot industrial status --state industrial-demo-output/state-2.json`.

### Multivariate campaign demo

Run `uv run --locked python examples/industrial/multivariate_demo.py --output multivariate-demo-output` from the repository root. The output directory must not exist. The synthetic two-round campaign uses `axes` instead of `axis`, requires a frozen protocol and single response, and archives evidence. Replay with `uv run --locked ingot industrial replay-history --state multivariate-demo-output/state-2.json --evidence-dir multivariate-demo-output/evidence`. No physical execution or real industrial validation.
