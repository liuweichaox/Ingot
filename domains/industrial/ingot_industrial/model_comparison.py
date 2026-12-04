"""Descriptive comparison on shared held-out batches, not model selection."""
from dataclasses import dataclass

from ingot_compute.response_surface import CAPABILITY, Surface, evaluate_surface, fit_surface

from .dataset import IndustrialDataset
from .generalization import BatchMetrics
from .multivariate_validation import MultivariateReport, assess_multivariate
from .splitting import BatchSplit


@dataclass(frozen=True, slots=True)
class Comparison:
    linear: MultivariateReport
    quadratic: Surface
    quadratic_version: str
    batches: tuple[BatchMetrics, ...]
    rmse_improvements: tuple[float | None, ...]
    limitations: tuple[str, ...]


def compare(dataset: IndustrialDataset, split: BatchSplit,
            features: tuple[str, ...], response: str) -> Comparison:
    if not 2 <= len(features) <= 20:
        raise ValueError("Expected two to twenty predictors")
    linear = assess_multivariate(dataset, split, features, response)
    indices = tuple(dataset.columns.index(c) for c in (*features, response))
    train_ids = set(split.train_ids)
    train = [r for r in dataset.records if r.experiment_id in train_ids]
    p = len(features)
    k = (p+1)*(p+2)//2
    if len({r.sample_id for r in train}) <= k:
        raise ValueError("Insufficient distinct samples for quadratic model")
    surface = fit_surface(tuple(tuple(r.values[i] for i in indices) for r in train))
    test_ids = set(split.test_ids)
    batches = []
    improvements = []
    for baseline in linear.batches:
        if baseline.rmse is None:
            batches.append(baseline)
            improvements.append(None)
            continue
        rows = tuple(tuple(r.values[i] for i in indices) for r in dataset.records
                     if r.experiment_id in test_ids and r.batch_id == baseline.batch_id)
        metrics = evaluate_surface(surface, rows)
        batches.append(BatchMetrics(baseline.batch_id, baseline.rows, baseline.samples,
                                    metrics["mae"], metrics["rmse"],
                                    metrics["training_mean_baseline_rmse"],
                                    metrics["outside_training_range"]))
        improvements.append(baseline.rmse - metrics["rmse"])
    return Comparison(linear, surface, CAPABILITY.version, tuple(batches),
                      tuple(improvements), (
        "Positive RMSE improvement favors quadratic prediction descriptively.",
        "No automatic winner or statistical significance is claimed.",
        "Any model selected using these batches requires fresh validation.",
        "Sample identifiers do not establish independent errors.",
    ))
