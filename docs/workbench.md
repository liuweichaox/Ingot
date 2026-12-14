# Aspheric Glass Lens Molding and Research Platform

[简体中文](workbench.zh-CN.md)

## Product scope

Ingot focuses on non-isothermal molding of transparent aspheric glass lenses. Glass is heated in the mold before pressing. Drawing revisions and tolerances define the goal. Each cycle links materials, tooling, equipment, the complete recipe, samples and measurements.

The workbench opens on the molding log. Select Record cycle, enter the drawing revision, center thickness and symmetric tolerance, both PV limits and equipment details. Enter one name=value with units per line in a single recipe. Include the revision in the recipe ID. Optional UTF-8 CSV files start with strictly increasing nonnegative time_s in seconds followed by numeric signals with units in the headers. Limit files to five million characters. Choose a process signal after saving to inspect and zoom its time series.

Register samples by cavity for completed cycles. Interrupted cycles remain on file. Record the instrument, method and value for each measurement. Thickness uses mm and PV uses μm. An out-of-range value flags the sample. Conflicting retests require review. Passing all three inclusive limits is preliminary screening only. Check aperture, reference, instrument comparability and remaining acceptance criteria manually. Entries are append-only with unique IDs. JSON export includes all raw signals. The research overview lives at /overview. Modeling datasets are still separate from the log. Local single-user use only.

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

The workbench coordinates the current project and evidence reports. React Router matches pages by URL and supports direct links, reloads, and browser history. Each workflow owns its form state for project creation, CSV import or analysis parameters.

The project list opens the creation dialog from the New Research Project button. Successful creation opens the new project’s data page. Projects can be moved to Trash from the project list and restored with their data and evidence. Projects with queued or running jobs remain active until those jobs are resolved.

Shared UI components use upstream styling and theme tokens, including documented sizes, variants and states. Custom styles govern page layout and external component placement.

The empty overview and project list offer a synthetic example. The workbench reads two multivariate CSVs and the schema from the repository. It runs the same profiling, partition checks, hypothesis tests and multivariate analysis as manual imports, then saves the project, datasets and four reports in a single SQLite transaction.

The register checks the current project's reports sequentially. Each row distinguishes failed checks, unconfirmed replay (for example, a different numerical environment) and unavailable requests. Stopping keeps completed results and ignores in-flight responses. Switching projects clears check results. Reproducing saved results does not establish independent scientific validity.

The language selector at the top right switches between Simplified Chinese and English. The workbench defaults to English and stores the preference in the browser. Interface text, common statuses and error messages use local translations. API fields, status values and error codes are identical across languages. Clients use the error response’s `code` to display a message and can inspect the original diagnostics in `detail`. Project entries, data, scientific evidence and JSON exports retain their original content. The workbench translates predefined scientific limitations in data quality, regression, multivariate analysis and hypothesis discovery. Other limitations appear as recorded.

The project overview suggests a next action from recorded datasets and analyses. Report lists show linked datasets. Individual report URLs include the project and report identifiers for reopening and review. Regression and multivariate report details show validation error against the training mean baseline.

The import form supports inspection before saving. The CSV parser reports numeric issues by data record and variable, with up to 25 issues displayed. Scientific computation checks training and validation partitions after dataset selection and identifies overlapping or missing identifier columns. The check does not publish a report. Running an analysis enforces the same partition rules again.

Chinese and English navigation share the same single-line row height and column width. On narrow screens, the navigation scrolls horizontally to reveal the active page and the toolbar keeps the project and language controls available.

Discovery reports summarize competing hypothesis outcomes in cards and compare intervals, usable observations, stage assessments and overall outcomes in a table. The original computation record is available in an expandable section.

The evidence page separates the report register from individual report details. The detail header provides access to the register, export and integrity verification. Wide layouts place source and verification information beside the results. Narrow layouts stack them in one column.

The Model Tools panel prioritizes the suggestion form. Users can expand the project context, suggestion review history and reviewed knowledge search when needed. Sending context to the model service requires explicit consent.

Evidence reports use bar charts for error comparisons, heatmaps for pairwise correlations, dot plots for marginal and partial correlations, and interval plots for correlation estimates across datasets. Charts use stored engine results and leave unavailable values blank.

The quality chart filters missing, invalid and out-of-range values. Select a bar or the corresponding variable in the dropdown to inspect its records. Multivariate reports compare the full model, single-variable models and the training mean baseline on the same usable validation records using RMSE.

The project list distinguishes research status from the current project and links to its overview. Dataset previews show the observation count, variable roles and units, with the raw CSV available in an expandable section.

The workbench uses aligned toolbar and content edges, a consistent page heading hierarchy, and subdued borders. Report timestamps and observation counts follow the selected locale.

Industrial Data, Scientific Knowledge and Experiment Management open CSV import, claim registration and experiment design from actions above their lists. Scientific Computation and Discovery show their parameters directly. Experiment review and feedback are shown according to the current proposal state.

All workbench pages align their outer content to a shared grid. Form and settings fields retain a readable line length, and report details adapt their results and sources to the available space. Menu navigation opens new pages at the top.

## Development sequence and acceptance

1. Establish the workbench layout, project entry and API contracts.
2. Connect project creation, industrial data upload, quality analysis and scientific computation.
3. Integrate hypothesis testing, candidates, experiment proposals and evidence reports.
4. Integrate human approval, feedback, state recovery and strategy updates.
5. Extend knowledge retrieval, AI assistance, monitoring and settings.

The first usable release must complete an end-to-end workflow from data to evidence report using the actual engine. Charts must use computed results and disclose sources, methods, limitations and failures. Label synthetic data. Do not present simulated functionality as implemented. Proposals do not authorize equipment execution; model output is not scientific evidence. Implement identity, authorization and data isolation before multi-user deployment.

Training and validation CSVs can carry `batch_id` and `sample_id` columns. Any identifier column supplied on either side must be present on both sides, contain no blanks and have disjoint values across partitions. New analysis reports record the checked columns, and verification repeats the checks against the original CSVs. Without those columns, the workbench checks only observation IDs and file digests. Disjoint identifiers alone do not establish statistical independence. Analysis inputs, the report and project status are published in a single SQLite transaction.

This document specifies the target product and development plan; implementation status is determined by code and tests. Follow the [roadmap](roadmap.md) for scientific acceptance and [architecture](../ARCHITECTURE.md) for module boundaries.

After saving a dataset, the import result offers a quality analysis action that opens the saved report after the analysis runs.
