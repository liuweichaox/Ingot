import pytest

from ingot_data.table import Schema, Variable
from ingot_industrial import BatchSplit, load_csv
from ingot_industrial.constraints import ConstraintSet, Parameter
from ingot_industrial.continuous import incorporate, start
from ingot_industrial.experiment import propose
from ingot_industrial.workflow import Target, screen
from ingot_scientist.feedback import review


def test_append_preserves_holdout(tmp_path):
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
    proposal = propose(report, schema, 1, "protocol")
    approval = review(proposal, "r", "accepted_for_manual_reviewed_work", "test")
    state = start(data, split, 10, 3, "synthetic")
    measurement = {"run_id": "run-0001", "point": {"x": 3.}, "status": "completed",
                   "response": 5., "actual_cost": 3., "note": "synthetic"}
    def update(s, m, batch="c"):
        return incorporate(s, report, schema, 1, "protocol", approval,
                           [m], "r", "test", batch, "new-sample")
    updated = update(state, measurement)
    assert updated.status == "requires_fresh_holdout"
    assert updated.dataset.ref != data.ref
    assert updated.split.test_ids == split.test_ids
    assert len(updated.split.train_ids) == 5
    assert updated.spent == 3
    assert updated.rounds[0].absolute_error == 1
    with pytest.raises(ValueError):
        update(updated, measurement)
    with pytest.raises(ValueError):
        update(state, measurement, "b")
    failed = update(state, {**measurement, "status": "failed", "response": None})
    assert failed.dataset == data
    assert failed.status == "measurement_failed"
    assert failed.spent == 3
