"""Static import guard for the implemented Python subsystem boundaries."""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = ("core", "data", "compute", "knowledge", "intelligence",
        "discovery", "scientist", "runtime")


def imports(path):
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            yield from (alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            yield node.module.split(".")[0]


def test_core_does_not_depend_on_domain_or_application():
    for subsystem in CORE:
        for path in (ROOT / subsystem).rglob("*.py"):
            for name in imports(path):
                assert name not in {"ingot_industrial", "ingot_cli"}, str(path)
                if subsystem == "core":
                    assert not name.startswith("ingot_") or name == "ingot_core", str(path)


def test_industrial_does_not_import_cli():
    for path in (ROOT / "domains" / "industrial").rglob("*.py"):
        assert "ingot_cli" not in set(imports(path)), str(path)
