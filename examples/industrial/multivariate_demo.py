"""Synthetic multivariate CLI campaign, including evidence replay."""
import argparse
import json
from itertools import product
from pathlib import Path

from ingot_cli import main
from ingot_industrial.persistence import load


def run(output: Path):
    output.mkdir(parents=True, exist_ok=False)

    def cli(*args):
        action = str(args[0])
        group = (
            "experiment" if action in ("propose", "review", "feedback") else
            "evidence" if action in ("verify", "replay", "replay-history", "verify-source") else
            "discover" if action == "screen" else "research"
        )
        if main([group, *map(str, args)]) != 0:
            raise RuntimeError("Industrial command failed")

    def write(name, body):
        path = output / name
        path.write_text(json.dumps(body), encoding="utf-8")
        return path

    initial = output / "initial.csv"
    rows = ["experiment_id,batch_id,sample_id,x,z,y"]
    for batch in ("a", "b"):
        for i, (x, z) in enumerate(product((0, 1), repeat=2)):
            rows.append(f"{batch}{i},{batch},{batch}s{i},{x},{z},{2*x+3*z}")
    initial.write_text("\n".join(rows), encoding="utf-8")
    fresh = output / "fresh.csv"
    fresh.write_text("experiment_id,batch_id,sample_id,x,z,y\nd0,d,ds0,0,0,0\nd1,d,ds1,1,1,5", encoding="utf-8")
    schema = write("schema.json", {"version": "1", "observation_id": "id",
                   "variables": [{"name": n, "unit": "1", "role": r}
                                 for n, r in (("x", "feature"), ("z", "feature"), ("y", "response"))]})
    spec = write("spec.json", {"parameters": [{"name": n, "unit": "1", "lower": 0,
                 "upper": 1, "reference": 0, "change_cost": 1} for n in ("x", "z")],
                 "budget": 2, "targets": [{"column": "y", "direction": "maximize", "max_rmse": 1}],
                 "axes": [[0, 1], [0, 1]]})
    raw = output / "initial.json"
    state = output / "frozen.json"
    evidence = output / "evidence"
    common = ("--spec", spec, "--schema", schema, "--protocol", "Synthetic demonstration only")
    cli("init", "--input", initial, "--output", raw, "--column", "x", "--column", "z",
        "--column", "y", "--budget", 10, "--max-rounds", 2, "--source-kind", "synthetic")
    cli("freeze", "--state", raw, *common, "--output", state, "--evidence-dir", evidence)
    for number, batch in ((1, "c"), (2, "e")):
        report = output / f"report-{number}.json"
        cli("screen", "--state", state, *common, "--output", report)
        front = json.loads(report.read_text())["body"]["front"]
        index = next(i for i, c in enumerate(front) if c["point"] == [1, 1])
        proposal = output / f"proposal-{number}.json"
        approval = output / f"approval-{number}.json"
        updated = output / f"state-{number}.json"
        cli("propose", "--state", state, *common, "--index", index, "--output", proposal)
        cli("review", "--proposal", proposal, "--output", approval, "--reviewer", "synthetic",
            "--decision", "accepted_for_manual_reviewed_work", "--rationale", "Synthetic fixture")
        measurements = write(f"measurements-{number}.json", [{"run_id": "run-0001",
            "point": {"x": 1, "z": 1}, "status": "completed", "response": 4,
            "actual_cost": 2, "note": "Synthetic fixture"}])
        cli("feedback", "--state", state, *common, "--index", index, "--approval", approval,
            "--measurements", measurements, "--reviewer", "synthetic", "--source", "fixture",
            "--batch-id", batch, "--sample-id", batch+"s0", "--output", updated,
            "--evidence-dir", evidence)
        if number == 1:
            state = output / "renewed.json"
            cli("renew", "--state", updated, "--input", fresh, "--output", state,
                "--source-kind", "synthetic", "--evidence-dir", evidence)
    cli("replay-history", "--state", updated, "--evidence-dir", evidence)
    result = load(updated)
    if result.status != "round_limit" or result.spent != 4 or len(result.rounds) != 2:
        raise RuntimeError("Unexpected synthetic outcome")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
