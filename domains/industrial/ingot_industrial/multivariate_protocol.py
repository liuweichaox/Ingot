"""Prespecified single-response multivariate campaign settings."""
from dataclasses import asdict, dataclass
import math

from ingot_core import DatasetRef
from ingot_core.artifacts import digest

from .constraints import ConstraintSet
from .dataset import IndustrialDataset
from .multivariate_screening import MultivariateScreening, screen_multivariate
from .splitting import BatchSplit
from .workflow import Target


@dataclass(frozen=True, slots=True)
class MultivariateProtocol:
    constraints: ConstraintSet
    targets: tuple[Target, ...]
    axes: tuple[tuple[float, ...], ...]
    schema_sha256: str
    procedure: str
    version: str = "industrial-multivariate-protocol/1"

    def __post_init__(self):
        DatasetRef(self.schema_sha256)
        width = len(self.constraints.parameters)
        if (self.version != "industrial-multivariate-protocol/1" or not self.procedure.strip()
                or not 2 <= width <= 20 or len(self.targets) != 1
                or len(self.axes) != width):
            raise ValueError("Invalid multivariate protocol")
        if any(not a or len(set(a)) != len(a) or not all(map(math.isfinite, a))
               for a in self.axes) or math.prod(map(len, self.axes)) > 2000:
            raise ValueError("Invalid candidate grid")

    @property
    def sha256(self) -> str:
        return digest(asdict(self))

    def evaluate(self, dataset: IndustrialDataset, split: BatchSplit) -> MultivariateScreening:
        return screen_multivariate(dataset, split, self.constraints, self.targets, self.axes)
