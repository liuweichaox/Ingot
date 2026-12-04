from pathlib import Path
import runpy


def test_shipped_industrial_demo(tmp_path):
    script = Path(__file__).resolve().parents[1] / "examples" / "industrial" / "demo.py"
    run = runpy.run_path(str(script))["run"]
    state = run(tmp_path / "demo")
    assert state.status == "round_limit"
    assert state.spent == 6
    assert len(state.retired_holdouts) == 1
    assert state.source_kind == "synthetic"
