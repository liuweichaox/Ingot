"""Recompute archived rounds without writing evidence or executing experiments."""
from pathlib import Path

from ingot_data.table import Schema, Variable

from .constraints import ConstraintSet, LinearLimit, Parameter
from .continuous import incorporate
from .evidence import load, verify_round
from .experiment import propose
from .persistence import restore_state
from .workflow import Target, screen


def replay_round(root: Path, checksum: str) -> dict:
    verified = verify_round(root, checksum)
    m = load(root, checksum)
    state = restore_state(load(root, m["before"]))
    archived = load(root, m["screening"])
    c = archived["constraints"]
    constraints = ConstraintSet(
        tuple(Parameter(**p) for p in c["parameters"]), c["budget"],
        tuple(LinearLimit(r["name"], tuple(r["coefficients"]), r["upper"])
              for r in c["limits"]), c["fixed_cost"],
    )
    schema_raw = load(root, m["measurement_schema"])
    schema = Schema(schema_raw["observation_id"],
                    tuple(Variable(**v) for v in schema_raw["variables"]),
                    schema_raw["version"])
    report = screen(state.dataset, state.split, constraints,
                    tuple(Target(**t) for t in archived["targets"]), tuple(archived["axis"]))
    if report.sha256 != m["screening"]:
        raise ValueError("Screening replay mismatch")
    proposal = propose(report, schema, m["candidate_index"], m["procedure"])
    if proposal["sha256"] != m["proposal"]:
        raise ValueError("Proposal replay mismatch")
    approval = {"sha256": m["review"], "body": load(root, m["review"])}
    updated = incorporate(state, report, schema, m["candidate_index"], m["procedure"],
                          approval, load(root, m["measurements"])["records"],
                          m["reviewer"], m["source"], m["batch_id"], m["sample_id"])
    if updated.sha256 != m["after"] or updated.rounds[-1].feedback != m["feedback"]:
        raise ValueError("State or feedback replay mismatch")
    return {**verified, "replayed": True}
