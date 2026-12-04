from pathlib import Path
import runpy


def test_multivariate_demo(tmp_path):
    script = Path(__file__).resolve().parents[1] / "examples/industrial/multivariate_demo.py"
    result = runpy.run_path(str(script))["run"](tmp_path / "demo")
    assert result.status == "round_limit"
    assert result.spent == 4
    assert len(result.retired_holdouts) == 1
    assert result.source_kind == "synthetic"
