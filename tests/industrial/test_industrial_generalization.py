from dataclasses import replace

import pytest

from ingot_industrial import BatchSplit, load_csv
from ingot_industrial.generalization import assess_generalization


def test_training_only_fit_and_batch_shift(tmp_path):
    path = tmp_path / "experiments.csv"
    path.write_text(
        "experiment_id,batch_id,sample_id,x,y\n"
        "a1,a,s1,0,1\na2,a,s2,1,3\na3,a,s3,2,5\n"
        "b1,b,s4,1,13\nb2,b,s5,3,17\nc1,c,s6,0,1\n",
        encoding="utf-8",
    )
    data = load_csv(path, ("x", "y"))
    split = BatchSplit(data.ref, ("a1", "a2", "a3"), ("b1", "b2", "c1"), 0)
    report = assess_generalization(data, split, "x", "y")
    assert report.model.slope == pytest.approx(2)
    assert report.model.intercept == pytest.approx(1)
    b, c = report.batches
    assert b.rmse == pytest.approx(10)
    assert b.mae == pytest.approx(10)
    assert b.outside_training_range == 1
    assert c.rmse is None and c.reason
    assert report.split == split
    with pytest.raises(ValueError):
        assess_generalization(data, replace(split, test_ids=("a1",)), "x", "y")
