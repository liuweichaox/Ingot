# Industrial R&D roadmap

[简体中文](roadmap.zh-CN.md)

Industrial R&D is the sole product scope. Existing synthetic vertical slices do not constitute formal stage acceptance. The package remains a development version without real industrial acceptance.

| Version | Delivery and acceptance |
| --- | --- |
| V0.1 | Trusted industrial data, baseline statistics and reproducible evidence; invalid-data and independent-check tests |
| V0.2 | Industrial patterns, competing hypotheses, falsification and solution assessment; synthetic ground truth and independent data validation |
| V0.3 | Budgeted autonomous industrial research, capability registration, durable state and recovery; failure and authorization tests |
| V0.4 | Constrained experiment design, human approval, verified feedback and strategy updates; closed-loop audit |
| V0.5 | Real industrial pilot; baseline and expert comparison, independent prospective batch validation |
| V1.0 | Independent scientific evaluation, security and deployment acceptance |

Initially focus on small-sample, expensive, multivariate industrial experiments. Expand industries and methods only when justified by concrete needs. No standalone basic-science platforms, replacement of industrial databases, MES, SCADA or LIMS, or autonomous equipment control.

Record actual tests, scientific validation, limitations and failed gates for each stage.

## Industrial research acceptance requirements

- Independent prospective batch validation, authenticated measurement provenance and human approvals, and calibrated uncertainty.
- Evidence checks must cover content digests, protocol consistency, batch isolation, budgets, state continuity and raw CSV reconstruction. Digests do not establish authenticity; disjoint identifiers do not establish statistical independence.
- Baseline statistics must cover finite readings near the floating-point limit. Synthetic CSV regression tests check the median for even sample sizes, report persistence and replay from the source data.
- Post-experiment training snapshots are reconstructed from the parent CSV and reviewed experiment feedback. Verification compares the full CSV, dataset references and appended observation count. Regression tests cover altered metadata and substitution of an intact dataset with different lineage.
- Replay requires a compatible numerical environment. Fingerprints are not complete dependency locks or hardware attestations. Exclusive publication does not guarantee multi-file transactions, power-loss durability or rollback protection. Raw data requires access and retention controls.
- Tests cover single- and multivariate research, evidence integrity, raw sources, concurrent publication and static dependency boundaries. Static checks do not prove all runtime boundaries. Use CI results for the exact revision.
