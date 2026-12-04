"""Prespecified multivariate predictive validation on unseen batches."""
from dataclasses import dataclass

from ingot_compute.multivariate import CAPABILITY, Model, evaluate, fit

from .dataset import IndustrialDataset
from .generalization import BatchMetrics
from .splitting import BatchSplit, validate_split


@dataclass(frozen=True, slots=True)
class MultivariateReport:
    split: BatchSplit
    features: tuple[str, ...]
    response: str
    model: Model
    method_version: str
    batches: tuple[BatchMetrics, ...]
    limitations: tuple[str, ...]


def assess_multivariate(dataset: IndustrialDataset, split: BatchSplit,
                        features: tuple[str, ...], response: str) -> MultivariateReport:
    validate_split(dataset, split)
    columns = (*features, response)
    if not 2 <= len(features) <= 100 or len(set(columns)) != len(columns):
        raise ValueError("Distinct predictors and response required")
    if any(c not in dataset.columns for c in columns):
        raise ValueError("Unknown measurement column")
    indices = tuple(dataset.columns.index(c) for c in columns)
    train_ids, test_ids = set(split.train_ids), set(split.test_ids)
    train = [r for r in dataset.records if r.experiment_id in train_ids]
    if len({r.sample_id for r in train}) <= len(features) + 1:
        raise ValueError("Insufficient distinct training samples")
    model = fit(tuple(tuple(r.values[i] for i in indices) for r in train))
    held = [r for r in dataset.records if r.experiment_id in test_ids]
    batches = []
    for batch in sorted({r.batch_id for r in held}):
        records = [r for r in held if r.batch_id == batch]
        rows = tuple(tuple(r.values[i] for i in indices) for r in records)
        samples = len({r.sample_id for r in records})
        outside = sum(any(not lo <= v <= hi for v, lo, hi in
                          zip(row[:-1], model.minimum, model.maximum)) for row in rows)
        if samples < 2:
            batches.append(BatchMetrics(batch, len(rows), samples, None, None, None,
                                        outside, "fewer_than_two_distinct_samples"))
            continue
        m = evaluate(model, rows)
        batches.append(BatchMetrics(batch, len(rows), samples, m["mae"], m["rmse"],
                                    m["training_mean_baseline_rmse"], outside))
    return MultivariateReport(split, features, response, model, CAPABILITY.version,
                              tuple(batches), (
        "Additive OLS; no causal interpretation or interaction estimation.",
        "Row-weighted errors; distinct sample counts do not prove independence.",
        "Marginal range checks do not establish joint support.",
        "Historical validation is not prospective industrial evidence.",
    ))
