<a id="ingot-home"></a>
<div align="center">
  <a href="https://github.com/liuweichaox/Ingot">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="assets/branding/ingot-mark-dark.svg">
      <img src="assets/branding/ingot-mark.svg" alt="Ingot" width="128" height="128">
    </picture>
  </a>
  <h1>Ingot</h1>
  <p><strong>Aspheric Glass Lens Molding and Research Platform</strong></p>
  <p>Trace drawing tolerances through molding and inspection</p>
  <p><a href="https://liuweichaox.github.io/Ingot/">Website</a> · <a href="https://liuweichaox.github.io/Ingot/docs/">Docs</a> · <a href="README.zh-CN.md">简体中文</a> · <a href="ARCHITECTURE.md">Architecture</a> · <a href="docs/roadmap.md">Roadmap</a> · <a href="https://github.com/liuweichaox/Ingot/issues">Issues</a></p>
  <p>
    <a href="LICENSE"><img alt="Apache-2.0 license" src="https://img.shields.io/badge/license-Apache--2.0-blue?style=flat-square"></a>
    <a href="https://github.com/liuweichaox/Ingot/stargazers"><img alt="GitHub stars" src="https://img.shields.io/github/stars/liuweichaox/Ingot?style=flat-square"></a>
    <a href="https://github.com/liuweichaox/Ingot/forks"><img alt="GitHub forks" src="https://img.shields.io/github/forks/liuweichaox/Ingot?style=flat-square"></a>
    <a href="https://github.com/liuweichaox/Ingot/issues"><img alt="GitHub issues" src="https://img.shields.io/github/issues/liuweichaox/Ingot?style=flat-square"></a>
    <a href="docs/roadmap.md"><img alt="Development stage: implementation" src="https://img.shields.io/badge/stage-implementation-3578A8?style=flat-square"></a>
  </p>
  <p><strong>Science First · AI Native · Evidence Driven</strong></p>
</div>

> [!NOTE]
> All eight core subsystems have initial implementations: data quality, statistics and regression, competing hypotheses, conditional causal estimation, bounded solution search, checkpointed execution, model proposals and knowledge review. No formal release or real industrial experimental acceptance yet.

<details>
<summary>Contents</summary>
<ul>
  <li><a href="#project-overview">Project overview</a></li>
  <li><a href="#research-capabilities">Research capabilities</a></li>
  <li><a href="#system-architecture">System architecture</a></li>
  <li><a href="#scientific-workflow">Scientific workflow</a></li>
  <li><a href="#technology-direction">Technology direction</a></li>
  <li><a href="#getting-started">Getting started</a></li>
  <li><a href="#development-roadmap">Development roadmap</a></li>
  <li><a href="#contributing">Contributing</a></li>
  <li><a href="#license-and-contact">License and contact</a></li>
</ul>
</details>

## Project overview

Ingot focuses on non-isothermal molding of transparent aspheric glass lenses. Glass is heated in the mold before pressing. Drawing revisions and tolerances define the goal. Each cycle links materials, tooling, equipment, the complete recipe, samples and measurements.

<p align="right"><a href="#ingot-home">Back to top ↑</a></p>

---

## Research capabilities

| Planned capability | Research value |
| --- | --- |
| Scientific data analysis | Identify quality issues, anomalies and candidate patterns |
| Scientific computing | Select appropriate statistical, ML, simulation and optimization methods |
| Scientific reasoning | Combine knowledge and evidence to formulate competing testable hypotheses |
| Autonomous problem solving | Assess candidate solutions within objectives, cost and safety constraints |
| Scientific discovery | Seek counterevidence and test causal and mechanistic hypotheses |
| Experimental feedback | Design discriminating experiments and revise findings using verified feedback |



<p align="right"><a href="#ingot-home">Back to top ↑</a></p>

---

## System architecture

Eight core subsystems live at repository root, organized by stable scientific responsibilities rather than specific AI frameworks.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/diagrams/architecture.en.dark.svg">
  <img src="assets/diagrams/architecture.en.svg" alt="Ingot logical architecture" width="100%">
</picture>

| Subsystem | Responsibility |
| --- | --- |
| [`core/`](core/README.md) | Shared scientific contracts and capability interfaces |
| [`data/`](data/README.md) | Experimental datasets, quality and provenance |
| [`compute/`](compute/README.md) | Mathematics, statistics, ML, DL, RL, causal inference and optimization |
| [`knowledge/`](knowledge/README.md) | Literature, reviewed claims and evidence |
| [`intelligence/`](intelligence/README.md) | Model-neutral reasoning, agents and tools |
| [`discovery/`](discovery/README.md) | Hypotheses, falsification, validation and solutions |
| [`scientist/`](scientist/README.md) | Research strategy, problem solving and feedback |
| [`runtime/`](runtime/README.md) | Execution, isolation, scheduling and resources |

Domain extensions, external adapters, infrastructure and application entry points live in [domains/](domains/README.md), [integrations/](integrations/README.md), [infrastructure/](infrastructure/README.md), [apps/](apps/README.md).

Extensibility relies on versioned scientific contracts, capability registration, plugin interfaces and independent validation. Compute is independent of LLMs and databases; runtime does not determine scientific truth.

**[Full architecture and repository layout](ARCHITECTURE.md)**

<p align="right"><a href="#ingot-home">Back to top ↑</a></p>

---

## Scientific workflow

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/diagrams/workflow.en.dark.svg">
  <img src="assets/diagrams/workflow.en.svg" alt="Ingot research workflow" width="100%">
</picture>

Each research run should record data versions, methods, parameters, assumptions, uncertainty and provenance. Association is not causation, and LLM output is not scientific evidence. Rejected hypotheses, inconclusive outcomes and termination are valid; discoveries are not guaranteed and equipment is not controlled autonomously.

<p align="right"><a href="#ingot-home">Back to top ↑</a></p>

---

## Technology direction

The following are candidates from the architecture, not installed or integrated dependencies.

| Area | Technology candidates |
| --- | --- |
| Scientific computing | Python, NumPy, SciPy, Polars, Arrow |
| ML and uncertainty | scikit-learn, PyTorch, PyMC |
| Experiment optimization and causality | BoTorch, DoWhy, EconML, PySR |
| Application layer | FastAPI, React, TypeScript |
| Storage and deployment | PostgreSQL, S3-compatible storage, Docker Compose |

Dependencies will be introduced according to research needs, with license, compatibility and performance checks; complex infrastructure is deferred.

<p align="right"><a href="#ingot-home">Back to top ↑</a></p>

---

## Getting started

The workbench opens on the molding log. Select Record cycle, enter the drawing revision, center thickness and symmetric tolerance, both PV limits and equipment details. Enter one name=value with units per line in a single recipe. Include the revision in the recipe ID. Optional UTF-8 CSV files start with strictly increasing nonnegative time_s in seconds followed by numeric signals with units in the headers. Limit files to five million characters. Choose a process signal after saving to inspect and zoom its time series.

Register samples by cavity for completed cycles. Interrupted cycles remain on file. Record the instrument, method and value for each measurement. Thickness uses mm and PV uses μm. An out-of-range value flags the sample. Conflicting retests require review. Passing all three inclusive limits is preliminary screening only. Check aperture, reference, instrument comparability and remaining acceptance criteria manually. Entries are append-only with unique IDs. JSON export includes all raw signals. The research overview lives at /overview. Modeling datasets are still separate from the log. Local single-user use only.

The Web research workbench is the unified user interface. See [workbench setup](apps/web/README.md). Python APIs support programmatic research and integration.

In the workbench, [create a synthetic example](apps/web/README.md#run-the-synthetic-example) to inspect data quality, test hypotheses, compare models and replay four reports from the original CSVs.

Git and Python 3.11 or later are required; 3.12 is recommended. Standard Python and pip are the default. The local research example needs no external services.

```bash
git clone https://github.com/liuweichaox/Ingot.git
cd Ingot
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e .
python -m benchmarks.synthetic
```

The last command runs 100 synthetic trials and prints JSON. Inspect the five checks in `body.result.gates` and the limitations in `body.result.limitations`. See [reproduction and feedback](docs/benchmark.md) or try the [workbench example data](examples/industrial/README.md).

To run the research engine tests in the same environment:

```bash
python -m pip install --upgrade pip
python -m pip install --group dev
python -m pytest
```

Start with [Architecture](ARCHITECTURE.md), [Documentation index](docs/README.md) and [Engineering rules](docs/engineering.md).

<p align="right"><a href="#ingot-home">Back to top ↑</a></p>

---

## Development roadmap

| Milestone | Planned deliverable |
| --- | --- |
| V0.1 | Trusted data and reproducible baseline analysis |
| V0.2 | Hypothesis testing, falsification and solution assessment |
| V0.3 | Budgeted autonomous research and recoverable execution |
| V0.4 | Experiment design, approval and verified feedback |
| V0.5 | Real industrial pilot and independent validation |
| V1.0 | Independent scientific, security and deployment acceptance |

Initial V0.1 and V0.2 slices and V0.3 runtime, model proposals and knowledge have passed tests; full scientific acceptance remains pending. See the [research roadmap](docs/roadmap.md).

<p align="right"><a href="#ingot-home">Back to top ↑</a></p>

---

## Contributing

Contributions are welcome in scientific methods, reproducible computation, domain knowledge, validation and software architecture. Follow [Engineering rules](docs/engineering.md) and keep bilingual documentation consistent, distinguishing plans from implementation.

Discuss substantial changes in [Issues](https://github.com/liuweichaox/Ingot/issues) before creating a branch in your fork and submitting a [Pull Request](https://github.com/liuweichaox/Ingot/pulls). Include validation methods, data provenance and known limitations; do not commit confidential experimental data or secrets.

<p align="right"><a href="#ingot-home">Back to top ↑</a></p>

---

## License and contact

Ingot's original project code and documentation are licensed under [Apache License 2.0](LICENSE), except where otherwise noted. Third-party materials retain their own licenses; see [third-party licensing review](THIRD_PARTY_LICENSES.md) and [NOTICE](NOTICE). See [contribution guidelines](CONTRIBUTING.md), [community conduct](CODE_OF_CONDUCT.md), [security policy](SECURITY.md) and [citation metadata](CITATION.cff).

Project discussion and contact: [GitHub Issues](https://github.com/liuweichaox/Ingot/issues) · [GitHub](https://github.com/liuweichaox/Ingot).


<p align="right"><a href="#ingot-home">Back to top ↑</a></p>
