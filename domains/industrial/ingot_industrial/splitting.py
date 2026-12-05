"""Deterministic batch holdouts; reject cross-partition sample leakage."""
import math
import random
from dataclasses import dataclass

from ingot_core import DatasetRef

from .dataset import IndustrialDataset

PARTITION_COLUMNS = ("batch_id", "sample_id")


@dataclass(frozen=True, slots=True)
class BatchSplit:
    ref: DatasetRef
    train_ids: tuple[str, ...]
    test_ids: tuple[str, ...]
    seed: int


def validate_split(dataset: IndustrialDataset, split: BatchSplit) -> None:
    if dataset.ref != split.ref:
        raise ValueError("Dataset reference mismatch")
    train, test = set(split.train_ids), set(split.test_ids)
    if (not train or not test or train & test
            or len(train) != len(split.train_ids) or len(test) != len(split.test_ids)
            or train | test != {r.experiment_id for r in dataset.records}):
        raise ValueError("Invalid partition membership")
    for field in PARTITION_COLUMNS:
        left = {getattr(r, field) for r in dataset.records if r.experiment_id in train}
        right = {getattr(r, field) for r in dataset.records if r.experiment_id in test}
        validate_identifier_partition(field, left, right)


def validate_identifier_partition(field: str, left: set[str], right: set[str]) -> None:
    if not left or not right or "" in left or "" in right:
        raise ValueError(f"Missing partition identifiers: {field}")
    if left & right:
        raise ValueError(f"Partition leakage: {field}")


def split_batches(
    dataset: IndustrialDataset, *, test_fraction: float = 0.25, seed: int = 0
) -> BatchSplit:
    """Hold out whole batches; fraction refers to batches, not rows.

    Samples must have globally stable identifiers. If a sample spans the
    selected partitions, fail closed rather than claiming independence.
    """
    if not math.isfinite(test_fraction) or not 0 < test_fraction < 1:
        raise ValueError("Test fraction must be between zero and one")
    batches = sorted({r.batch_id for r in dataset.records})
    if len(batches) < 2:
        raise ValueError("At least two batches are required")
    random.Random(seed).shuffle(batches)
    count = max(1, min(len(batches) - 1, math.ceil(len(batches) * test_fraction)))
    held_out = set(batches[:count])
    split = BatchSplit(
        dataset.ref,
        tuple(sorted(r.experiment_id for r in dataset.records if r.batch_id not in held_out)),
        tuple(sorted(r.experiment_id for r in dataset.records if r.batch_id in held_out)),
        seed,
    )
    validate_split(dataset, split)
    return split
