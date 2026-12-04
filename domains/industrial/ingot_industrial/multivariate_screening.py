"""Prespecified additive models, held-out gates and constrained candidate search."""
from dataclasses import asdict, dataclass
from itertools import product
import math

from ingot_compute.pareto import nondominated
from ingot_compute.uncertainty import assess
from ingot_core.artifacts import digest

from .constraints import ConstraintSet
from .dataset import IndustrialDataset
from .multivariate_validation import MultivariateReport, assess_multivariate
from .optimization import Candidate
from .splitting import BatchSplit
from .workflow import Target


@dataclass(frozen=True, slots=True)
class MultivariateScreening:
    constraints: ConstraintSet
    targets: tuple[Target, ...]
    axes: tuple[tuple[float, ...], ...]
    validation: tuple[MultivariateReport, ...]
    blockers: tuple[str, ...]
    evaluated: int
    rejected_constraints: int
    rejected_support: int
    feasible_count: int
    front: tuple[Candidate, ...]
    limitations: tuple[str, ...]
    schema: str = "industrial-multivariate-screening/1"

    @property
    def sha256(self) -> str:
        return digest(asdict(self))


def screen_multivariate(dataset: IndustrialDataset, split: BatchSplit,
                        constraints: ConstraintSet, targets: tuple[Target, ...],
                        axes: tuple[tuple[float, ...], ...]) -> MultivariateScreening:
    features = tuple(p.name for p in constraints.parameters)
    if not 2 <= len(features) <= 20 or not targets or len({t.column for t in targets}) != len(targets):
        raise ValueError("Invalid screening scope")
    if len(axes) != len(features) or any(
        not a or len(set(a)) != len(a) or not all(map(math.isfinite, a)) for a in axes
    ) or math.prod(map(len, axes)) > 2000:
        raise ValueError("Invalid candidate grid")
    validation = tuple(assess_multivariate(dataset, split, features, t.column) for t in targets)
    blockers = []
    for target, report in zip(targets, validation):
        for batch in report.batches:
            if (batch.rmse is None or batch.baseline_rmse is None
                    or batch.rmse > target.max_rmse or batch.rmse >= batch.baseline_rmse
                    or batch.outside_training_range):
                blockers.append(f"{target.column}:{batch.batch_id}:validation_gate")
    candidates: list[Candidate] = []
    evaluated = rejected = unsupported = 0
    if not blockers:
        points = []
        costs = []
        for point in product(*axes):
            evaluated += 1
            check = constraints.assess(point)
            if check.feasible:
                points.append(point)
                costs.append(check.cost)
            else:
                rejected += 1
        if points:
            train_ids = set(split.train_ids)
            diagnostics = []
            for target in targets:
                indices = tuple(dataset.columns.index(c) for c in (*features, target.column))
                rows = tuple(tuple(r.values[i] for i in indices) for r in dataset.records
                             if r.experiment_id in train_ids)
                diagnostics.append(assess(rows, points).predictions)
            for i, point in enumerate(points):
                predictions = tuple(d[i] for d in diagnostics)
                if any(p.above_training_leverage or p.outside_marginal_range for p in predictions):
                    unsupported += 1
                    continue
                candidates.append(Candidate(point, tuple(p.mean for p in predictions), costs[i]))
    vectors = tuple((*tuple(-v if t.direction == "maximize" else v
                           for t, v in zip(targets, c.predictions)), c.cost) for c in candidates)
    front = tuple(candidates[i] for i in nondominated(vectors)) if vectors else ()
    return MultivariateScreening(constraints, targets, axes, validation, tuple(blockers),
                                 evaluated, rejected, unsupported, len(candidates), front, (
        "Prespecified additive OLS only; no automatic model selection.",
        "Marginal range and leverage filters do not establish joint support.",
        "Predictions are not causal effects or calibrated guarantees.",
        "Candidate screening does not authorize experiments.",
    ))
