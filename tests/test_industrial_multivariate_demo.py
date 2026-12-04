from pathlib import Path
import runpy


def test_multivariate_demo(tmp_path):
    script = Path(__file__).resolve().parents[1] / "examples/industrial/multivariate_demo.py"
    result = runpy.run_path(str(script))["run"](tmp_path / "demo")
    assert result.status == "round_limit"
    assert result.spent == 4
    assert len(result.retired_holdouts) == 1
    assert result.source_kind == "synthetic"


def test_campaign_cli(tmp_path):
    from shutil import copytree

    import pytest

    from ingot_cli import main
    from ingot_industrial.evidence import load as load_evidence
    from ingot_industrial.persistence import load
    from ingot_industrial.replay import discover_history

    script = Path(__file__).resolve().parents[1] / "examples/industrial/multivariate_demo.py"
    output = tmp_path / "demo"
    final = runpy.run_path(str(script))["run"](output)
    journal = tmp_path / "journal"

    def cli(*args):
        return main(["industrial", *map(str, args)])

    assert cli("campaign-init", "--campaign-dir", journal, "--state", output / "frozen.json") == 0
    copytree(output / "evidence", journal / "evidence", dirs_exist_ok=True)
    history = discover_history(journal / "evidence", final)
    for checksum in history:
        manifest = load_evidence(journal / "evidence", checksum)
        args = ("campaign-commit", "--campaign-dir", journal, "--expected", manifest["before"],
                "--manifest", checksum)
        assert cli(*args) == 0
        with pytest.raises(SystemExit) as exc:
            cli(*args)
        assert exc.value.code == 2
    recovered = tmp_path / "recovered.json"
    assert cli("campaign-head", "--campaign-dir", journal, "--output", recovered) == 0
    assert load(recovered) == final
