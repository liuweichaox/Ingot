import pytest

from ingot_industrial import BatchSplit, load_csv
from ingot_industrial.multivariate_validation import assess_multivariate


def test_multivariate_batches(tmp_path):
    path = tmp_path / "data.csv"
    rows = ["experiment_id,batch_id,sample_id,x,z,y"]
    for batch, points in (
        ("a", ((0, 0), (0, 1), (1, 0), (1, 1))),
        ("b", ((0, 1), (1, 0))),
        ("c", ((2, 1), (1, 1))),
    ):
        for i, (x, z) in enumerate(points):
            rows.append(f"{batch}{i},{batch},{batch}s{i},{x},{z},{2*x+3*z+1}")
    path.write_text("\n".join(rows), encoding="utf-8")
    data = load_csv(path, ("x", "z", "y"))
    split = BatchSplit(data.ref, ("a0", "a1", "a2", "a3"),
                       ("b0", "b1", "c0", "c1"), 0)
    report = assess_multivariate(data, split, ("x", "z"), "y")
    assert report.model.coefficients == pytest.approx((2, 3))
    assert report.model.n == 4
    assert report.batches[0].rmse == pytest.approx(0, abs=1e-12)
    assert report.batches[0].outside_training_range == 0
    assert report.batches[1].outside_training_range == 1
    with pytest.raises(ValueError):
        assess_multivariate(data, split, ("x", "x"), "y")


def test_rank_deficient_training(tmp_path):
    path = tmp_path / "data.csv"
    rows = ["experiment_id,batch_id,sample_id,x,z,y"]
    for batch in ("a", "b"):
        for i in range(4):
            rows.append(f"{batch}{i},{batch},{batch}s{i},{i},{2*i},{3*i}")
    path.write_text("\n".join(rows), encoding="utf-8")
    data = load_csv(path, ("x", "z", "y"))
    split = BatchSplit(data.ref, tuple(f"a{i}" for i in range(4)),
                       tuple(f"b{i}" for i in range(4)), 0)
    with pytest.raises(ValueError, match="Rank deficient"):
        assess_multivariate(data, split, ("x", "z"), "y")
