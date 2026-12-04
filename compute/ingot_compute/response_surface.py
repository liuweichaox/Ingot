"""Quadratic predictive surfaces with training-only scaling."""
from dataclasses import dataclass
import numpy as np
from ingot_core.artifacts import Capability
from .multivariate import Model, arrays, fit

CAPABILITY = Capability("ingot.compute.response_surface", "1.0.0",
                        "finite-feature-matrix/1", "quadratic-surface/1",
                        ("Prespecified polynomial terms", "No causal interpretation"))


@dataclass(frozen=True, slots=True)
class Surface:
    center: tuple[float, ...]
    scale: tuple[float, ...]
    terms: tuple[tuple[int, int], ...]
    model: Model
    minimum: tuple[float, ...]
    maximum: tuple[float, ...]


def _expand(z, terms):
    return np.column_stack([z, *(z[:, i] * z[:, j] for i, j in terms)])


def fit_surface(rows, *, squares: bool = True, interactions: bool = True) -> Surface:
    x, y = arrays(rows)
    n, p = x.shape
    if not 1 <= p <= 20:
        raise ValueError("Expected one to twenty predictors")
    terms = tuple((i, j) for i in range(p) for j in range(i, p)
                  if (i == j and squares) or (i != j and interactions))
    if n <= p + len(terms) + 1:
        raise ValueError("Insufficient residual degrees of freedom")
    center, scale = x.mean(axis=0), x.std(axis=0)
    if not np.isfinite(center).all() or not np.isfinite(scale).all() or np.any(scale <= 0):
        raise ValueError("Invalid predictor scaling")
    expanded = _expand((x - center) / scale, terms)
    model = fit(np.column_stack((expanded, y)))
    return Surface(tuple(map(float, center)), tuple(map(float, scale)), terms, model,
                   tuple(map(float, x.min(axis=0))), tuple(map(float, x.max(axis=0))))


def predict(surface: Surface, features) -> tuple[float, ...]:
    x = np.asarray(features, dtype=float)
    if x.ndim != 2 or x.shape[1] != len(surface.center) or not np.isfinite(x).all():
        raise ValueError("Invalid prediction features")
    z = _expand((x - surface.center) / surface.scale, surface.terms)
    y = surface.model.intercept + z @ np.asarray(surface.model.coefficients)
    if not np.isfinite(y).all():
        raise ValueError("Nonfinite prediction")
    return tuple(map(float, y))


def evaluate_surface(surface: Surface, rows) -> dict:
    x, y = arrays(rows)
    if len(y) < 2:
        raise ValueError("At least two evaluation rows required")
    residual = y - np.asarray(predict(surface, x))
    baseline = y - surface.model.training_mean
    metrics = {"n": len(y), "mae": float(np.mean(np.abs(residual))),
               "rmse": float(np.linalg.norm(residual) / np.sqrt(len(y))),
               "training_mean_baseline_rmse": float(np.linalg.norm(baseline) / np.sqrt(len(y))),
               "outside_training_range": int(np.any((x < surface.minimum) | (x > surface.maximum), axis=1).sum())}
    if not all(np.isfinite(v) for v in metrics.values()):
        raise ValueError("Nonfinite evaluation metrics")
    return metrics
