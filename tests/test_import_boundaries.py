"""Enforce the current inward dependency graph for implemented packages."""
import ast
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
ALLOWED={"core":set(),"data":{"ingot_core"},"compute":{"ingot_core"},"discovery":{"ingot_core"},"scientist":{"ingot_core"},"runtime":{"ingot_core"},"intelligence":{"ingot_core"},"knowledge":{"ingot_core"}}

class BoundaryTests(unittest.TestCase):
    def test_subsystem_imports(self):
        for subsystem,allowed in ALLOWED.items():
            own="ingot_"+subsystem
            for path in (ROOT/subsystem).rglob("*.py"):
                for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                    imports=[]
                    if isinstance(node,ast.Import):
                        imports=[n.name for n in node.names]
                    elif isinstance(node,ast.ImportFrom) and node.level==0 and node.module:
                        imports=[node.module]
                    for name in imports:
                        package=name.split(".")[0]
                        if package.startswith("ingot_"):
                            self.assertIn(package,allowed|{own},str(path))
