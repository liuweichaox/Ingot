"""Frozen screening settings, not proof of prospective registration."""
from dataclasses import asdict, dataclass
import math

from ingot_core.artifacts import digest

from .constraints import ConstraintSet
from .dataset import IndustrialDataset
from .splitting import BatchSplit
from .workflow import ScreeningReport, Target, screen


@dataclass(frozen=True, slots=True)
class ResearchProtocol:
    constraints: ConstraintSet
    targets: tuple[Target, ...]
    axis: tuple[float, ...]
    schema_sha256: str
    procedure: str
    version: str = "industrial-protocol/1"

    def __post_init__(self):
        from ingot_core import DatasetRef
        DatasetRef(self.schema_sha256)
        if self.version != "industrial-protocol/1" or not self.procedure.strip():
            raise ValueError("Invalid protocol")
        if len(self.constraints.parameters) != 1 or not self.targets:
            raise ValueError("Invalid screening scope")
        if len({t.column for t in self.targets}) != len(self.targets):
            raise ValueError("Duplicate target")
        if (not self.axis or len(self.axis) > 2000 or len(set(self.axis)) != len(self.axis)
                or not all(math.isfinite(v) for v in self.axis)):
            raise ValueError("Invalid candidate axis")

    @property
    def sha256(self) -> str:
        return digest(asdict(self))

    def evaluate(self, dataset: IndustrialDataset, split: BatchSplit) -> ScreeningReport:
        return screen(dataset, split, self.constraints, self.targets, self.axis)
