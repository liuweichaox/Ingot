"""Evaluate a fixed training-only baseline on unseen industrial batches."""
from dataclasses import dataclass

from ingot_compute.regression import LinearModel, evaluate, fit

from .dataset import IndustrialDataset
from .splitting import BatchSplit, validate_split


@dataclass(frozen=True, slots=True)
class BatchMetrics:
    batch_id: str
    rows: int
    samples: int
    mae: float | None
    rmse: float | None
    baseline_rmse: float | None
    outside_training_range: int
    reason: str | None = None


@dataclass(frozen=True, slots=True)
class GeneralizationReport:
    split: BatchSplit
    columns: tuple[str, str]
    model: LinearModel
    method_version: str
    batches: tuple[BatchMetrics, ...]
    limitations: tuple[str, ...]


def assess_generalization(
    dataset: IndustrialDataset, split: BatchSplit, x: str, y: str
) -> GeneralizationReport:
    """Fit once on training rows and report each test batch separately."""
    validate_split(dataset, split)
    if x == y or x not in dataset.columns or y not in dataset.columns:
        raise ValueError("Choose two distinct measurement columns")
    xi, yi = dataset.columns.index(x), dataset.columns.index(y)
    train_ids = set(split.train_ids)
    test_ids = set(split.test_ids)
    train = tuple((r.values[xi], r.values[yi]) for r in dataset.records
                  if r.experiment_id in train_ids)
    model = fit(train)
    held_out = [r for r in dataset.records if r.experiment_id in test_ids]
    results = []
    for batch in sorted({r.batch_id for r in held_out}):
        rows = [r for r in held_out if r.batch_id == batch]
        pairs = tuple((r.values[xi], r.values[yi]) for r in rows)
        samples = len({r.sample_id for r in rows})
        outside = sum(not model.x_min <= a <= model.x_max for a, _ in pairs)
        if len(rows) < 2:
            results.append(BatchMetrics(batch, len(rows), samples, None, None, None,
                                        outside, "fewer_than_two_evaluation_rows"))
            continue
        metrics = evaluate(model, pairs)
        results.append(BatchMetrics(batch, len(rows), samples, float(metrics["mae"]),
                                    float(metrics["rmse"]),
                                    float(metrics["training_mean_baseline_rmse"]), outside))
    return GeneralizationReport(
        split, (x, y), model, "linear-regression/1.0.0", tuple(results),
        (
            "Row-weighted descriptive errors; repeated samples may affect estimates.",
            "No confidence intervals or causal interpretation.",
            "Freeze variables and split before evaluation; do not tune on held-out batches.",
            "Unseen historical batches do not establish prospective industrial validity.",
        ),
    )
