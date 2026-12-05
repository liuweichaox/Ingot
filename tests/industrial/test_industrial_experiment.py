import pytest

from ingot_data.table import Schema, Variable
from ingot_industrial import BatchSplit, load_csv
from ingot_industrial.constraints import ConstraintSet, Parameter
from ingot_industrial.experiment import compare, propose
from ingot_industrial.workflow import Target, screen
from ingot_industrial.experiment import collect, review
from ingot_scientist.feedback import review as generic_review


def test_reviewed_industrial_feedback(tmp_path):
    path = tmp_path / "data.csv"
    rows = ["experiment_id,batch_id,sample_id,x,y"]
    for batch in ("a", "b"):
        for i in range(4):
            rows.append(f"{batch}{i},{batch},{batch}s{i},{i},{2*i}")
    path.write_text("\n".join(rows), encoding="utf-8")
    data = load_csv(path, ("x", "y"))
    split = BatchSplit(data.ref, tuple(f"a{i}" for i in range(4)),
                       tuple(f"b{i}" for i in range(4)), 0)
    constraints = ConstraintSet((Parameter("x", "1", 0, 3, 0, 1),), 3)
    report = screen(data, split, constraints, (Target("y", "maximize", 1),), (0., 3.))
    schema = Schema("id", (Variable("x", "1"), Variable("y", "1", "response")))
    proposal = propose(report, schema, 1, "synthetic protocol")
    with pytest.raises(ValueError, match="Unsupported"):
        generic_review(proposal, "reviewer", "rejected", "test")
    rejected = review(proposal, "reviewer", "rejected", "not accepted")
    approved = review(proposal, "reviewer", "accepted_for_manual_reviewed_work", "test")
    measurement = {"run_id": "run-0001", "point": {"x": 3.}, "status": "completed",
                   "response": 5., "actual_cost": 3., "note": "synthetic"}
    with pytest.raises(ValueError):
        collect(proposal, rejected, [measurement], schema, "r", "test", "synthetic")
    for record in (measurement, {**measurement, "status": "failed", "response": None}):
        feedback = collect(proposal, approved, [record], schema, "r", "test", "synthetic")
        result = compare(proposal, feedback)
        assert result["absolute_error"] == (1. if record["status"] == "completed" else None)
        assert result["execution_authorized"] is False
        assert result["source_kind"] == "synthetic"
