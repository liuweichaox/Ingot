"""Conditional OLS standard errors, not calibrated prediction guarantees."""
from dataclasses import dataclass
import math

import numpy as np

from .multivariate import arrays, fit


@dataclass(frozen=True, slots=True)
class Prediction:
    mean: float
    mean_se: float
    observation_se: float
    leverage: float
    above_training_leverage: bool
    outside_marginal_range: bool


@dataclass(frozen=True, slots=True)
class UncertaintyReport:
    residual_variance: float
    residual_df: int
    coefficient_se: tuple[float, ...]
    training_max_leverage: float
    predictions: tuple[Prediction, ...]
    limitations: tuple[str, ...]


def assess(rows, candidates) -> UncertaintyReport:
    """Fit a prespecified additive model and quantify conditional uncertainty.

    Coefficient standard errors use standardized predictor units, intercept first.
    Leverage is a joint design diagnostic, not a convex hull membership test.
    """
    x, y = arrays(rows)
    fit(rows)  # Existing rank, conditioning and sample-size gate.
    n, p = x.shape
    center, scale = x.mean(axis=0), x.std(axis=0)
    design = np.column_stack((np.ones(n), (x-center)/scale))
    u, s, vt = np.linalg.svd(design, full_matrices=False)
    beta = vt.T @ ((u.T @ y)/s)
    residual = y-design@beta
    df = n-p-1
    variance = float(np.dot(residual, residual)/df)
    inverse_factor = vt.T/s
    coefficient_se = np.sqrt(variance)*np.linalg.norm(inverse_factor, axis=1)
    maximum = float(np.max(np.sum(u*u, axis=1)))
    points = np.asarray(candidates, dtype=float)
    if (points.ndim != 2 or points.shape[1] != p or not len(points)
            or not np.isfinite(points).all()):
        raise ValueError("Invalid candidate matrix")
    query = np.column_stack((np.ones(len(points)), (points-center)/scale))
    leverage = np.sum((query@inverse_factor)**2, axis=1)
    means = query@beta
    predictions = []
    for point, mean, h in zip(points, means, leverage):
        predictions.append(Prediction(
            float(mean), math.sqrt(variance*float(h)),
            math.sqrt(variance*(1+float(h))), float(h),
            bool(h > maximum*(1+1e-12)),
            bool(np.any((point < x.min(axis=0)) | (point > x.max(axis=0)))),
        ))
    if not all(math.isfinite(v) for v in (variance, maximum, *coefficient_se,
            *(v for q in predictions for v in (q.mean, q.mean_se, q.observation_se, q.leverage)))):
        raise ValueError("Nonfinite uncertainty")
    return UncertaintyReport(variance, df, tuple(map(float, coefficient_se)), maximum,
                             tuple(predictions), (
        "Standard errors assume correct linear specification and independent homoscedastic errors.",
        "No calibrated confidence level or prediction coverage is claimed.",
        "High leverage flags joint design risk; low leverage does not prove joint support.",
        "No causal or prospective industrial validity is established.",
    ))
