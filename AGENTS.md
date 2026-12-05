# Engineering rules

- Read ARCHITECTURE.md and ARCHITECTURE.en.md; keep both languages aligned.
- Preserve root subsystem boundaries and inward dependencies.
- Implement tested vertical slices, not empty capability scaffolding or invented results.
- Keep compute independent of LLMs and databases; enforce contracts and scientific tests.
- Preserve provenance, uncertainty, negative evidence and limitations; association is not causation.
- Human approval for consequential experiments; no automatic device control.
- Never commit secrets or confidential data.
- Report actual verification and distinguish planned from implemented capabilities.

- Industrial R&D is the sole product scope; prioritize stage acceptance and concrete industrial research needs.

## Workbench development

Follow `docs/workbench.md` for Web and API product design and acceptance. Connect actual engine capabilities; do not present mock results as implemented features.

## Python tooling

Use standard Python, pip and pyproject.toml as the default installation and execution interface. Do not require a specific environment manager at runtime.

## Repository and documentation hygiene

- Treat the current approved design as the source of truth. Write documentation as a coherent description of the current project, not a history of development decisions.
- Remove superseded implementations, unused files, redundant documents, obsolete configuration, stale references and compatibility layers when replacing a design. Check dependents, tests, documentation and website routes before removal.
- Keep formal documentation focused on current architecture, capabilities, usage, scientific requirements and research objectives. Omit migration narratives, change summaries, deprecated alternatives, rejected approaches and statements about features the project does not intend to build. Git history records changes.
- Preserve scientific provenance, validation results, uncertainty, safety requirements and reproducibility evidence; these are substantive research records, not development clutter.
- Use Chinese as the default documentation language and separate English counterparts with the .en.md suffix. Keep corresponding documents and same-language links synchronized.
- Update affected documentation and diagrams in the same change as implementation. Check for stale references and run relevant tests and builds before reporting completion. Disclose any unverified or incomplete work.
- Work directly on main for authorized repository changes; do not create branches or pull requests unless explicitly requested.
