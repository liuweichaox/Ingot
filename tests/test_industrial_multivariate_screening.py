from itertools import product

from ingot_industrial import BatchSplit, load_csv
from ingot_industrial.constraints import ConstraintSet, Parameter
from ingot_industrial.multivariate_screening import screen_multivariate
from ingot_industrial.workflow import Target


def test_screening(tmp_path):
    path = tmp_path / "data.csv"
    rows = ["experiment_id,batch_id,sample_id,x,z,y"]
    for batch, points in (("a", tuple(product((0, 1), repeat=2))),
                          ("b", ((0, 0), (1, 1)))):
        for i, (x, z) in enumerate(points):
            rows.append(f"{batch}{i},{batch},{batch}s{i},{x},{z},{2*x+3*z}")
    path.write_text("\n".join(rows), encoding="utf-8")
    data = load_csv(path, ("x", "z", "y"))
    split = BatchSplit(data.ref, tuple(f"a{i}" for i in range(4)), ("b0", "b1"), 0)
    constraints = ConstraintSet((Parameter("x", "1", 0, 2, 0, 1),
                                 Parameter("z", "1", 0, 2, 0, 1)), 2)
    targets = (Target("y", "maximize", 0.01),)
    axes = ((0., 1., 2.), (0., 1.))
    report = screen_multivariate(data, split, constraints, targets, axes)
    assert not report.blockers
    assert report.evaluated == 6
    assert report.rejected_constraints == 1
    assert report.rejected_support == 1
    assert report.feasible_count == 4
    assert any(c.point == (1., 1.) for c in report.front)
    assert report.sha256 == screen_multivariate(data, split, constraints, targets, axes).sha256
    path.write_text("\n".join(rows[:-1] + ["b1,b,bs1,1,1,50"]), encoding="utf-8")
    changed = load_csv(path, ("x", "z", "y"))
    changed_split = BatchSplit(changed.ref, split.train_ids, split.test_ids, 0)
    blocked = screen_multivariate(changed, changed_split, constraints, targets, axes)
    assert blocked.blockers and not blocked.front and blocked.evaluated == 0
