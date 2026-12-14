# Engineering rules

- Read ARCHITECTURE.md and ARCHITECTURE.zh-CN.md; keep both languages aligned.
- Preserve root subsystem boundaries and inward dependencies.
- Implement tested vertical slices, not empty capability scaffolding or invented results.
- Keep compute independent of LLMs and databases; enforce contracts and scientific tests.
- Preserve provenance, uncertainty, negative evidence and limitations; association is not causation.
- Human approval for consequential experiments; no automatic device control.
- Never commit secrets or confidential data.
- Report actual verification and distinguish planned from implemented capabilities.

- Non-isothermal molding of transparent aspheric glass lenses is the sole product scope. Keep recipes flat and use drawing tolerances as goals. Validate locally before adding external integrations; prioritize stage acceptance and concrete industrial research needs.

## UI styling

Preserve the upstream visual styles and theme tokens of every UI library component throughout the project. Use documented component variants, sizes, and states. Custom CSS may control page layout and external placement, such as grid, alignment, spacing between components, container width, and responsive reflow. Keep component colors, typography, borders, corner radii, shadows, internal spacing, and interaction states at their upstream defaults, including when using CSS utilities or global selectors.

## Workbench development

Follow `docs/workbench.md` for Web and API product design and acceptance. Connect actual engine capabilities; do not present mock results as implemented features.

Web source is organized by responsibility: `src/main.tsx` bootstraps only; `app/` composes the application; `features/` owns research workflows; `components/` holds reusable presentation; `services/` owns API transport; `types/` holds shared contracts; `styles/` holds shared styling. Extract pages, layouts and hooks when they have actual independent responsibilities. Keep dependencies inward: app/pages/layouts compose features; features depend on shared layers; shared layers never import app or features. Use lowercase kebab-case directories and PascalCase React components. Do not create empty folders, redundant wrappers or duplicate scientific algorithms in Web. Verify TypeScript and production build after changes.

API source uses `main.py` for application assembly, `routers/` for HTTP endpoints, `schemas/` for request and response contracts, `services/` for research orchestration, and `repositories/` for persistence. Routers compose services and repositories; services must not depend on routers; repositories must not depend on HTTP or scientific orchestration. Keep scientific algorithms in the engine. Split routers by resource as responsibilities become independent; preserve endpoint contracts and test isolation. Do not add empty layers or compatibility wrappers.

## Repository layout

- Keep the eight root scientific subsystems and their namespaced Python packages (`<subsystem>/ingot_<subsystem>/`); keep industrial implementations under `domains/industrial/ingot_industrial/`. Package paths in pyproject.toml must match source.
- Use snake_case for Python packages and modules, lowercase kebab-case for Web directories, PascalCase for React components, and consistent bilingual documentation names.
- Separate application code, scientific code, external adapters, infrastructure, tests, benchmarks, examples, assets, website and deployment by ownership. Keep test files named test_*.py; distinguish unit, scientific, integration and boundary tests by actual scope. Do not duplicate fixtures or create empty subpackages.
- Keep the repository tree in both architecture documents aligned with actual paths. Update imports, packaging, test discovery, workflows and documentation together when changing paths.

## Python tooling

Use standard Python, pip and pyproject.toml as the default installation and execution interface. Do not require a specific environment manager at runtime.

## Repository and documentation hygiene

- Treat the current approved design as the source of truth. Write documentation as a coherent description of the current project, not a history of development decisions.
- Remove superseded implementations, unused files, redundant documents, obsolete configuration, stale references and compatibility layers when replacing a design. Check dependents, tests, documentation and website routes before removal.
- Keep formal documentation focused on current architecture, capabilities, usage, scientific requirements and research objectives. Omit migration narratives, change summaries, deprecated alternatives, rejected approaches and statements about features the project does not intend to build. Git history records changes.
- Preserve scientific provenance, validation results, uncertainty, safety requirements and reproducibility evidence; these are substantive research records, not development clutter.
- Use English as the default language across the entire project, including documentation, source comments, UI, website, examples, and generated outputs. Use unsuffixed Markdown filenames for canonical English documents and .zh-CN.md for optional Simplified Chinese translations. Keep translations and same-language links synchronized. Default application and website locales to English; other languages are explicit opt-in choices.
- Update affected documentation and diagrams in the same change as implementation. Check for stale references and run relevant tests and builds before reporting completion. Disclose any unverified or incomplete work.
- Work directly on main for authorized repository changes; do not create branches or pull requests unless explicitly requested.

## Development decision gates

- Use README.md, ARCHITECTURE.md, docs/roadmap.md and docs/workbench.md as the approved product baseline. Before recommending or implementing work, inspect the current source, tests and relevant stage acceptance criteria at a known revision.
- Prioritize the earliest unaccepted stage and its demonstrated blockers. Evaluate strategic fit, scientific value, subsystem ownership, necessity, reuse and measurable acceptance. Do not infer priority from missing features alone.
- Define the research scenario, baseline, expected outcome, failure criteria and verification method before implementation. Prefer the smallest end-to-end change that closes a demonstrated acceptance gap.
- Distinguish engineering tests, architecture checks, workflow validation, scientific validation and real industrial acceptance. Passing CI is not proof of scientific or industrial validity. Record evidence, limitations and unresolved failures; do not declare a stage accepted without its required evidence.
- Periodically audit the entire system against the approved baseline, including duplication, dependencies, scientific assumptions, user workflows and documentation accuracy. Do not expand scope or introduce infrastructure without demonstrated need. Seek explicit approval for material changes to product goals, architecture or stage criteria.
- When a stage is blocked by unavailable real data, independent review or external validation, disclose the blocker and prioritize feasible acceptance work rather than inventing new scope. Do not automatically append a new feature recommendation after every change.
