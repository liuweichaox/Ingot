"""Bounded industrial Pareto search over declared predictive surrogates."""
from dataclasses import dataclass
from itertools import product
import math

from ingot_compute.pareto import nondominated
from ingot_core import DatasetRef

from .constraints import ConstraintSet


@dataclass(frozen=True, slots=True)
class Objective:
    name: str
    direction: str
    intercept: float
    coefficients: tuple[float, ...]
    training_bounds: tuple[tuple[float, float], ...]
    source: DatasetRef

    def __post_init__(self):
        if not self.name.strip() or self.direction not in ("minimize", "maximize"):
            raise ValueError("Invalid objective")
        if not self.coefficients or len(self.coefficients) != len(self.training_bounds):
            raise ValueError("Invalid surrogate dimensions")
        if not all(math.isfinite(v) for v in (self.intercept, *self.coefficients)):
            raise ValueError("Nonfinite surrogate")
        if any(not math.isfinite(a) or not math.isfinite(b) or a > b
               for a, b in self.training_bounds):
            raise ValueError("Invalid training bounds")


@dataclass(frozen=True, slots=True)
class Candidate:
    point: tuple[float, ...]
    predictions: tuple[float, ...]
    cost: float


@dataclass(frozen=True, slots=True)
class ParetoReport:
    constraints: ConstraintSet
    objectives: tuple[Objective, ...]
    axes: tuple[tuple[float, ...], ...]
    evaluated: int
    rejected_constraints: int
    rejected_extrapolation: int
    feasible_count: int
    front: tuple[Candidate, ...]
    limitations: tuple[str, ...]


def search(
    constraints: ConstraintSet,
    objectives: tuple[Objective, ...],
    axes: tuple[tuple[float, ...], ...],
) -> ParetoReport:
    """Include cost as a minimization objective; never authorize experiments."""
    width = len(constraints.parameters)
    if (not objectives or len({o.name for o in objectives}) != len(objectives)
            or any(len(o.coefficients) != width for o in objectives)):
        raise ValueError("Invalid objectives")
    if len(axes) != width or any(
        not a or len(set(a)) != len(a) or not all(map(math.isfinite, a)) for a in axes
    ):
        raise ValueError("Invalid grid")
    count = math.prod(map(len, axes))
    if count > 2000:
        raise ValueError("Grid exceeds 2000 candidates")
    candidates = []
    rejected = extrapolation = 0
    for point in product(*axes):
        check = constraints.assess(point)
        if not check.feasible:
            rejected += 1
            continue
        if any(not lo <= v <= hi for o in objectives
               for v, (lo, hi) in zip(point, o.training_bounds)):
            extrapolation += 1
            continue
        predictions = tuple(o.intercept + math.fsum(c * v for c, v in
                            zip(o.coefficients, point)) for o in objectives)
        if not all(map(math.isfinite, predictions)):
            raise ValueError("Nonfinite prediction")
        candidates.append(Candidate(point, predictions, check.cost))
    vectors = tuple(
        (*tuple(-v if o.direction == "maximize" else v
                for o, v in zip(objectives, c.predictions)), c.cost)
        for c in candidates
    )
    front = tuple(candidates[i] for i in nondominated(vectors))
    return ParetoReport(
        constraints, objectives, axes, count, rejected, extrapolation, len(candidates),
        front, (
            "Surrogate coefficients and dataset references are caller supplied, not verified.",
            "Marginal training bounds do not establish joint support.",
            "Predictions are not causal effects; no uncertainty estimates.",
            "Declared feasibility is not experiment approval or safety certification.",
        ),
    )
