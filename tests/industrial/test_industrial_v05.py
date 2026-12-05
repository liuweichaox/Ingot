from dataclasses import replace

import pytest

from ingot_industrial import BatchSplit, load_csv, split_batches, validate_split


def test_batch_holdout(tmp_path):
    path = tmp_path / "experiments.csv"
    path.write_text(
        "experiment_id,batch_id,sample_id,y\n"
        "e1,b1,s1,1\ne2,b1,s1,2\ne3,b2,s2,3\ne4,b3,s3,4\n",
        encoding="utf-8",
    )
    dataset = load_csv(path, ("y",))
    split = split_batches(dataset, seed=42)
    assert split == split_batches(dataset, seed=42)
    validate_split(dataset, split)
    with pytest.raises(ValueError, match="batch_id"):
        validate_split(dataset, BatchSplit(dataset.ref, ("e1", "e3"), ("e2", "e4"), 0))
    with pytest.raises(ValueError, match="membership"):
        validate_split(dataset, replace(split, train_ids=()))
    with pytest.raises(ValueError):
        split_batches(dataset, test_fraction=float("nan"))


def test_cross_batch_sample_leakage(tmp_path):
    path = tmp_path / "experiments.csv"
    path.write_text(
        "experiment_id,batch_id,sample_id,y\ne1,b1,s1,1\ne2,b2,s1,2\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="sample_id"):
        split_batches(load_csv(path, ("y",)))


@pytest.mark.parametrize("rows", [
    "e1,b1,s1,nan\n",
    "e1,b1,s1,1\ne1,b2,s2,2\n",
    "e1,,s1,1\n",
    "e1,b1,s1\n",
])
def test_invalid_experiments(tmp_path, rows):
    path = tmp_path / "experiments.csv"
    path.write_text("experiment_id,batch_id,sample_id,y\n" + rows, encoding="utf-8")
    with pytest.raises(ValueError):
        load_csv(path, ("y",))
