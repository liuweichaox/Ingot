"""Reproducible single-parameter industrial screening workflow."""
from dataclasses import asdict, dataclass
import math
import platform

from ingot_core.artifacts import digest

from .constraints import ConstraintSet
from .dataset import IndustrialDataset
from .generalization import GeneralizationReport, assess_generalization
from .optimization import Objective, ParetoReport, search
from .splitting import BatchSplit, validate_split
from .validation import AssociationReport, assess_association


@dataclass(frozen=True, slots=True)
class Target:
    column: str
    direction: str
    max_rmse: float

    def __post_init__(self):
        if (not self.column.strip() or self.direction not in ("maximize", "minimize")
                or not math.isfinite(self.max_rmse) or self.max_rmse < 0):
            raise ValueError("Invalid target or acceptance threshold")


@dataclass(frozen=True, slots=True)
class ScreeningReport:
    targets: tuple[Target, ...]
    associations: tuple[AssociationReport, ...]
    validation: tuple[GeneralizationReport, ...]
    blockers: tuple[str, ...]
    optimization: ParetoReport | None
    constraints: ConstraintSet
    axis: tuple[float, ...]
    python_version: str
    schema: str = "industrial-screening/1"

    @property
    def sha256(self) -> str:
        return digest(asdict(self))


def screen(
    dataset: IndustrialDataset, split: BatchSplit, constraints: ConstraintSet,
    targets: tuple[Target, ...], axis: tuple[float, ...],
) -> ScreeningReport:
    """Require all held-out batches to pass prespecified descriptive gates.

    This is historical screening, not independent prospective validation.
    No experiment approval, equipment control or automatic feedback.
    """
    validate_split(dataset, split)
    if len(constraints.parameters) != 1:
        raise ValueError("Initial workflow supports one predictor")
    x = constraints.parameters[0].name
    if not targets or len({t.column for t in targets}) != len(targets):
        raise ValueError("Unique targets required")
    if not axis or len(axis) > 2000 or len(set(axis)) != len(axis) or not all(
        math.isfinite(v) for v in axis
    ):
        raise ValueError("Invalid candidate axis")
    associations = []
    reports = []
    objectives = []
    blockers = []
    for target in targets:
        associations.append(assess_association(dataset, split, x, target.column))
        report = assess_generalization(dataset, split, x, target.column)
        reports.append(report)
        for batch in report.batches:
            prefix = f"{target.column}:{batch.batch_id}"
            if batch.rmse is None or batch.baseline_rmse is None or batch.samples < 2:
                blockers.append(f"{prefix}:insufficient_evidence")
                continue
            if batch.outside_training_range:
                blockers.append(f"{prefix}:extrapolation")
            if batch.rmse > target.max_rmse:
                blockers.append(f"{prefix}:error_threshold")
            if batch.rmse >= batch.baseline_rmse:
                blockers.append(f"{prefix}:baseline_not_improved")
        model = report.model
        objectives.append(Objective(
            target.column, target.direction, model.intercept, (model.slope,),
            ((model.x_min, model.x_max),), dataset.ref,
        ))
    optimization = None if blockers else search(constraints, tuple(objectives), (axis,))
    return ScreeningReport(
        targets, tuple(associations), tuple(reports), tuple(blockers), optimization,
        constraints, axis, platform.python_version(),
    )
