import json

from ingot_cli import main
from ingot_industrial.persistence import load


def test_industrial_cli(tmp_path, capsys):
    data = tmp_path / "data.csv"
    data.write_text("experiment_id,batch_id,sample_id,x,y\n" + "\n".join(
        f"{b}{i},{b},{b}s{i},{i},{2*i}" for b in ("a", "b") for i in range(4)
    ), encoding="utf-8")
    def write(name, value):
        path = tmp_path / name
        path.write_text(json.dumps(value), encoding="utf-8")
        return path
    spec = write("spec.json", {"parameters": [{"name": "x", "unit": "1",
        "lower": 0, "upper": 3, "reference": 0, "change_cost": 1}],
        "budget": 3, "targets": [{"column": "y", "direction": "maximize", "max_rmse": 1}],
        "axis": [0, 3]})
    schema = write("schema.json", {"version": "1", "observation_id": "id",
        "variables": [{"name": "x", "unit": "1", "role": "feature"},
                      {"name": "y", "unit": "1", "role": "response"}]})
    state = tmp_path / "state.json"
    def run(*args):
        assert main(["industrial", *map(str, args)]) == 0
    run("init", "--input", data, "--output", state, "--column", "x", "--column", "y",
        "--budget", 10, "--max-rounds", 3, "--source-kind", "synthetic")
    frozen = tmp_path / "frozen.json"
    run("freeze", "--state", state, "--spec", spec, "--schema", schema,
        "--protocol", "synthetic", "--output", frozen)
    assert load(frozen).protocol_sha256 is not None
    common = ("--state", frozen, "--spec", spec)
    run("screen", *common, "--schema", schema, "--protocol", "synthetic",
        "--output", tmp_path / "report.json")
    proposal = tmp_path / "proposal.json"
    selection = ("--schema", schema, "--index", 1, "--protocol", "synthetic")
    run("propose", *common, *selection, "--output", proposal)
    approval = tmp_path / "approval.json"
    run("review", "--proposal", proposal, "--output", approval, "--reviewer", "r",
        "--decision", "accepted_for_manual_reviewed_work", "--rationale", "test")
    measurements = write("measurements.json", [{"run_id": "run-0001", "point": {"x": 3},
        "status": "completed", "response": 5, "actual_cost": 3, "note": "synthetic"}])
    updated = tmp_path / "updated.json"
    run("feedback", *common, *selection, "--approval", approval, "--measurements", measurements,
        "--reviewer", "r", "--source", "test", "--batch-id", "c", "--sample-id", "cs1",
        "--output", updated)
    assert load(updated).spent == 3
    run("status", "--state", updated)
    assert json.loads(capsys.readouterr().out)["status"] == "requires_fresh_holdout"
    fresh = tmp_path / "fresh.csv"
    fresh.write_text("experiment_id,batch_id,sample_id,x,y\nd1,d,ds1,0,0\nd2,d,ds2,2,4\n",
                     encoding="utf-8")
    renewed = tmp_path / "renewed.json"
    run("renew", "--state", updated, "--input", fresh, "--source-kind", "synthetic",
        "--output", renewed)
    assert load(renewed).status == "ready"
    assert load(renewed).protocol_sha256 == load(frozen).protocol_sha256
