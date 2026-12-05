from ingot_industrial import BatchSplit, load_csv
from ingot_industrial.constraints import ConstraintSet, Parameter
from ingot_industrial.workflow import Target, screen


def test_screening_gate_and_reproducibility(tmp_path):
    path = tmp_path / "data.csv"
    for shift in (0, 10):
        rows = ["experiment_id,batch_id,sample_id,x,y"]
        for batch in ("a", "b"):
            for i in range(4):
                y = 2*i + (shift if batch == "b" else 0)
                rows.append(f"{batch}{i},{batch},{batch}s{i},{i},{y}")
        path.write_text("\n".join(rows), encoding="utf-8")
        data = load_csv(path, ("x", "y"))
        split = BatchSplit(data.ref, tuple(f"a{i}" for i in range(4)),
                           tuple(f"b{i}" for i in range(4)), 0)
        constraints = ConstraintSet((Parameter("x", "1", 0, 3, 0, 1),), 3)
        args = (data, split, constraints, (Target("y", "maximize", 1),), (0., 1., 2., 3.))
        report = screen(*args)
        assert report.sha256 == screen(*args).sha256
        if shift:
            assert report.optimization is None
            assert "y:b:error_threshold" in report.blockers
        else:
            assert not report.blockers
            assert report.optimization is not None
            assert report.optimization.front[-1].predictions == (6.,)
            assert report.optimization.objectives[0].source == data.ref
