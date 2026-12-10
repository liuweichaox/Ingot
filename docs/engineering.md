# Engineering rules

[简体中文](engineering.zh-CN.md)

- Read both architecture documents and keep both languages aligned.
- Preserve root subsystem boundaries and inward dependencies; no root `src/ingot`.
- Implement tested vertical slices, not empty capability scaffolding or invented results.
- Keep compute independent of LLMs and databases; enforce contracts and scientific tests.
- Preserve provenance, uncertainty, negative evidence and limitations; association is not causation.
- Human approval for consequential experiments; no automatic device control.
- Never commit secrets or confidential data.
- Report actual verification and distinguish planned from implemented capabilities.

- Industrial R&D is the sole product scope; prioritize original stage acceptance and concrete industrial research needs.

## Python environments

Use standard Python, pip and pyproject.toml by default. Runtime must not depend on a specific environment manager. Install development dependencies using pip 25.1 or later with `--group dev`.

## Architecture regression checks

Python subsystem import boundaries are checked in `tests/architecture/`; run API regression tests with `python -m pytest apps/api/tests`. In `apps/web`, run `npm run check:architecture` for static module boundaries and cycles; `npm run build` includes that check, type checking and production bundling. Build the combined, home and docs website targets and check deployment links; the build fails when a documented page lacks its Simplified Chinese translation or when a Markdown link does not resolve. Architecture checks do not replace scientific stage acceptance or guarantee coverage of runtime dynamic dependencies.
