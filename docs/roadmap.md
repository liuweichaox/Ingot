# Aspheric Glass Lens Molding and Research Platform

[简体中文](roadmap.zh-CN.md)

Ingot focuses on non-isothermal molding of transparent aspheric glass lenses. Glass is heated in the mold before pressing. Drawing revisions and tolerances define the goal. Each cycle links materials, tooling, equipment, the complete recipe, samples and measurements.

| Version | Delivery and acceptance |
| --- | --- |
| V0.1 | Trusted industrial data, baseline statistics and reproducible evidence; invalid-data and independent-check tests |
| V0.2 | Industrial patterns, competing hypotheses, falsification and solution assessment; synthetic ground truth and independent data validation |
| V0.3 | Budgeted autonomous industrial research, capability registration, durable state and recovery; failure and authorization tests |
| V0.4 | Constrained experiment design, human approval, verified feedback and strategy updates; closed-loop audit |
| V0.5 | Real industrial pilot; baseline and expert comparison, independent prospective batch validation |
| V1.0 | Independent scientific evaluation, security and deployment acceptance |

Validate drawing-to-inspection traceability on authorized lens runs first. Then check signal comparisons, surface analysis, independent batch prediction and human-reviewed optimization. Evaluate external integrations after validation. Scope stays with lens molding. Equipment control remains external.

Record actual tests, scientific validation, limitations and failed gates for each stage.

## Industrial research acceptance requirements

- Independent prospective batch validation, authenticated measurement provenance and human approvals, and calibrated uncertainty.
- Evidence checks must cover content digests, protocol consistency, batch isolation, budgets, state continuity and raw CSV reconstruction. Digests do not establish authenticity; disjoint identifiers do not establish statistical independence.
- Baseline statistics must cover finite readings near the floating-point limit. Synthetic CSV regression tests check the median for even sample sizes, report persistence and replay from the source data.
- Post-experiment training snapshots are reconstructed from the parent CSV and reviewed experiment feedback. Verification compares the full CSV, dataset references and appended observation count. Regression tests cover altered metadata and substitution of an intact dataset with different lineage.
- Replay requires a compatible numerical environment. Fingerprints are not complete dependency locks or hardware attestations. Exclusive publication does not guarantee multi-file transactions, power-loss durability or rollback protection. Raw data requires access and retention controls.
- Tests cover single- and multivariate research, evidence integrity, raw sources, concurrent publication and static dependency boundaries. Static checks do not prove all runtime boundaries. Use CI results for the exact revision.
