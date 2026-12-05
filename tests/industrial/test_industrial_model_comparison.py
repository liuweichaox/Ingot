from itertools import product

import pytest

from ingot_industrial import BatchSplit, load_csv
from ingot_industrial.model_comparison import compare


def test_paired_comparison(tmp_path):
    path = tmp_path / "data.csv"
    rows = ["experiment_id,batch_id,sample_id,x,z,y"]
    for batch, points in (("a", tuple(product((-1, 0, 1), repeat=2))),
                          ("b", ((0.5, 0.5), (-0.5, 0.5))),
                          ("c", ((0, 0),))):
        for i, (x, z) in enumerate(points):
            rows.append(f"{batch}{i},{batch},{batch}s{i},{x},{z},{1+2*x+3*z+4*x*z+x*x}")
    path.write_text("\n".join(rows), encoding="utf-8")
    data = load_csv(path, ("x", "z", "y"))
    split = BatchSplit(data.ref, tuple(f"a{i}" for i in range(9)),
                       ("b0", "b1", "c0"), 0)
    report = compare(data, split, ("x", "z"), "y")
    assert report.quadratic.model.n == report.linear.model.n == 9
    assert report.batches[0].rmse == pytest.approx(0, abs=1e-12)
    assert report.rmse_improvements[0] > 0
    assert report.rmse_improvements[1] is None
    assert report.batches[1].rmse is None
    assert report.batches[0].batch_id == report.linear.batches[0].batch_id
