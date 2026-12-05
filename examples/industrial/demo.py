"""Two synthetic industrial rounds; never execute physical experiments."""
import argparse
from pathlib import Path

from ingot_cli import main
from ingot_industrial.persistence import load

ROOT = Path(__file__).resolve().parent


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

    state = output / "initial.json"
    cli("init", "--input", ROOT / "initial.csv", "--output", state,
        "--column", "x", "--column", "y", "--budget", 10,
        "--max-rounds", 2, "--source-kind", "synthetic")
    for number, batch in ((1, "c"), (2, "e")):
        common = ("--state", state, "--spec", ROOT / "spec.json")
        selection = ("--schema", ROOT / "demo-schema.json", "--index", 1,
                     "--protocol", "Synthetic demonstration only")
        proposal = output / f"proposal-{number}.json"
        approval = output / f"approval-{number}.json"
        updated = output / f"state-{number}.json"
        cli("screen", *common, "--output", output / f"report-{number}.json")
        cli("propose", *common, *selection, "--output", proposal)
        # Simulated review for this synthetic fixture, never real approval.
        cli("review", "--proposal", proposal, "--output", approval,
            "--reviewer", "synthetic-demo", "--decision",
            "accepted_for_manual_reviewed_work", "--rationale", "Synthetic fixture only")
        cli("feedback", *common, *selection, "--approval", approval,
            "--measurements", ROOT / "measurements.json", "--reviewer", "synthetic-demo",
            "--source", "synthetic fixture", "--batch-id", batch, "--sample-id", batch + "s1",
            "--output", updated)
        if number == 1:
            state = output / "renewed.json"
            cli("renew", "--state", updated, "--input", ROOT / "fresh.csv",
                "--source-kind", "synthetic", "--output", state)
    cli("status", "--state", updated)
    result = load(updated)
    if result.status != "round_limit" or result.spent != 6 or len(result.rounds) != 2:
        raise RuntimeError("Unexpected synthetic outcome")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
