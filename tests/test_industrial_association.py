import pytest

from ingot_industrial import load_csv, split_batches
from ingot_industrial.validation import assess_association


def test_batch_confounding_is_not_pooled(tmp_path):
    path = tmp_path / "data.csv"
    rows = ["experiment_id,batch_id,sample_id,x,y"]
    for batch in range(4):
        for i in range(4):
            rows.append(f"e{batch}-{i},b{batch},s{batch}-{i},{100*batch+i},{100*batch-i}")
    path.write_text("\n".join(rows), encoding="utf-8")
    dataset = load_csv(path, ("x", "y"))
    split = split_batches(dataset, seed=7)
    report = assess_association(dataset, split, "x", "y")
    assert len(report.train) == 3
    assert len(report.test) == 1
    assert all(b.r == pytest.approx(-1) for b in (*report.train, *report.test))
    assert all(b.rows == b.samples == 4 for b in (*report.train, *report.test))
    assert report.split == split
    with pytest.raises(ValueError):
        assess_association(dataset, split, "x", "x")


def test_insufficient_data_retained(tmp_path):
    path = tmp_path / "data.csv"
    path.write_text(
        "experiment_id,batch_id,sample_id,x,y\ne1,b1,s1,1,2\ne2,b2,s2,2,3\n",
        encoding="utf-8",
    )
    dataset = load_csv(path, ("x", "y"))
    report = assess_association(dataset, split_batches(dataset), "x", "y")
    assert all(b.r is None for b in (*report.train, *report.test))
    assert all(b.reason for b in (*report.train, *report.test))
