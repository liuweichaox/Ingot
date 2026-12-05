# Engineering rules

- Read ARCHITECTURE.md and ARCHITECTURE.zh-CN.md; keep both languages aligned.
- Preserve root subsystem boundaries and inward dependencies.
- Implement tested vertical slices, not empty capability scaffolding or invented results.
- Keep compute independent of LLMs and databases; enforce contracts and scientific tests.
- Preserve provenance, uncertainty, negative evidence and limitations; association is not causation.
- Human approval for consequential experiments; no automatic device control.
- Never commit secrets or confidential data.
- Report actual verification and distinguish planned from implemented capabilities.

- Industrial R&D is the sole product scope; prioritize stage acceptance and concrete industrial research needs.

## Workbench development

Follow `docs/workbench.en.md` for Web and API product design and acceptance. Connect actual engine capabilities; do not present mock results as implemented features.

## Python tooling

Use standard Python, pip and pyproject.toml as the default installation and execution interface. uv is optional; retain uv.lock for users who choose it. Do not require a specific environment manager at runtime.
