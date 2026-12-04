"""Descriptive association checks on independently held-out batches."""
from dataclasses import dataclass

from ingot_compute import METHOD, pearson

from .dataset import IndustrialDataset
from .splitting import BatchSplit, validate_split


@dataclass(frozen=True, slots=True)
class BatchAssociation:
    batch_id: str
    rows: int
    samples: int
    r: float | None
    reason: str | None


@dataclass(frozen=True, slots=True)
class AssociationReport:
    split: BatchSplit
    columns: tuple[str, str]
    method: str
    train: tuple[BatchAssociation, ...]
    test: tuple[BatchAssociation, ...]
    limitations: tuple[str, ...]


def assess_association(
    dataset: IndustrialDataset, split: BatchSplit, x: str, y: str
) -> AssociationReport:
    """Report within-batch descriptive correlations, not causal evidence."""
    validate_split(dataset, split)
    if x == y or x not in dataset.columns or y not in dataset.columns:
        raise ValueError("Choose two distinct measurement columns")
    xi, yi = dataset.columns.index(x), dataset.columns.index(y)

    def assess(ids: tuple[str, ...]) -> tuple[BatchAssociation, ...]:
        selected = set(ids)
        rows = [r for r in dataset.records if r.experiment_id in selected]
        results = []
        for batch in sorted({r.batch_id for r in rows}):
            group = [r for r in rows if r.batch_id == batch]
            samples = len({r.sample_id for r in group})
            result = pearson(tuple((r.values[xi], r.values[yi]) for r in group))
            results.append(BatchAssociation(batch, len(group), samples, result.r, result.reason))
        return tuple(results)

    return AssociationReport(
        split, (x, y), METHOD, assess(split.train_ids), assess(split.test_ids),
        (
            "Descriptive row-level correlations only; repeated samples may affect estimates.",
            "Confidence intervals omitted because within-batch independence is not established.",
            "Batch isolation does not establish causality or prospective validity.",
            "Holdout variables and split must be fixed before inspecting test results.",
        ),
    )
