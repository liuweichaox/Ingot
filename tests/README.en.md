# tests — Software and scientific tests

[简体中文](README.md) · [Architecture](../ARCHITECTURE.en.md)

Use pytest to verify numerical behavior, scientific contracts, subsystem dependencies and industrial research workflows. Name tests `test_*.py` and organize them by actual responsibility; application API tests live in `apps/api/test_api.py`.

Run `python -m pytest -q` from the repository root for engine tests. Synthetic evaluations live in `benchmarks/` and reproducible cases in `examples/`. Passing automated tests does not establish real industrial acceptance.
