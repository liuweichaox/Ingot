# Web industrial research workbench

[简体中文](workbench.md)

## Product scope

Ingot Web is a professional industrial scientific discovery workbench organized around research projects, industrial data, computation, domain knowledge, hypotheses, experiments and evidence. The AI assistant supports research without replacing scientific validation. The public website and documentation remain separate.

## Interface

Use left navigation, a central research workspace, an optional right-side AI research assistant, and workflow and execution status. Support data tables, scientific charts, method parameters, evidence details and experiment approval.

| Area | Responsibility |
| --- | --- |
| Overview | Research progress, findings and resource use |
| Projects | Questions, objectives, constraints and research state |
| Industrial data | Import, preview, cleaning and quality analysis |
| Scientific computation | Method selection, parameters and visualization |
| Scientific knowledge | Literature, domain knowledge and evidence review |
| Scientific discovery | Patterns, competing hypotheses, causal and mechanism tests |
| Autonomous research | AI plans, task execution and strategy updates |
| Experiments | Design, human approval, feedback and validation |
| Monitoring | Task status, logs, resources and checkpoints |
| Settings | Model services, data sources and compute configuration |

## Architecture

- `apps/web/`: React, TypeScript, shadcn/ui (Base UI) and ECharts.
- `apps/api/`: FastAPI, REST API and SSE for task progress when needed.
- The eight core subsystems provide scientific capabilities; domain extensions provide industrial semantics and constraints; infrastructure provides storage and authorization.
- `website/`: public website and documentation.

Web services use scientific contracts and actual engine implementations. The API composes capabilities, validates inputs and invokes tasks without duplicating scientific rules. Introduce dependencies as needed.

The workbench coordinates the current project and evidence reports. The URL determines the active page. Each workflow owns its form state for project creation, CSV import or analysis parameters.

## Development sequence and acceptance

1. Establish the workbench layout, project entry and API contracts.
2. Connect project creation, industrial data upload, quality analysis and scientific computation.
3. Integrate hypothesis testing, candidates, experiment proposals and evidence reports.
4. Integrate human approval, feedback, state recovery and strategy updates.
5. Extend knowledge retrieval, AI assistance, monitoring and settings.

The first usable release must complete an end-to-end workflow from data to evidence report using the actual engine. Charts must use computed results and disclose sources, methods, limitations and failures. Label synthetic data. Do not present simulated functionality as implemented. Proposals do not authorize equipment execution; model output is not scientific evidence. Implement identity, authorization and data isolation before multi-user deployment.

Training and validation CSVs can carry `batch_id` and `sample_id` columns. Any identifier column supplied on either side must be present on both sides, contain no blanks and have disjoint values across partitions. New analysis reports record the checked columns, and verification repeats the checks against the original CSVs. Without those columns, the workbench checks only observation IDs and file digests. Disjoint identifiers alone do not establish statistical independence. Analysis inputs, the report and project status are published in a single SQLite transaction.

This document specifies the target product and development plan; implementation status is determined by code and tests. Follow the [roadmap](roadmap.en.md) for scientific acceptance and [architecture](../ARCHITECTURE.en.md) for module boundaries.
