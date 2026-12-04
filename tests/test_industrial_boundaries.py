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


def test_core_subsystem_import_graph_is_acyclic():
    packages = {"ingot_" + name: name for name in CORE}
    graph = {name: set() for name in CORE}
    for subsystem in CORE:
        for path in (ROOT / subsystem).rglob("*.py"):
            graph[subsystem].update(
                packages[name] for name in imports(path)
                if name in packages and packages[name] != subsystem
            )
    visiting = set()
    visited = set()

    def visit(node):
        assert node not in visiting, f"Subsystem import cycle: {node}"
        if node in visited:
            return
        visiting.add(node)
        for dependency in sorted(graph[node]):
            visit(dependency)
        visiting.remove(node)
        visited.add(node)

    for node in CORE:
        visit(node)
