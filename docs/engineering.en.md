# Engineering rules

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

Use standard Python, pip and pyproject.toml by default. uv is optional; retain uv.lock. Runtime must not depend on a specific environment manager. Install development dependencies using pip 25.1 or later with `--group dev`.
