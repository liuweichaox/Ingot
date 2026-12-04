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
