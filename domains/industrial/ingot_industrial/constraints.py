"""Explicit industrial feasibility checks; never authorize equipment operation."""
from dataclasses import dataclass
import math


@dataclass(frozen=True, slots=True)
class Parameter:
    name: str
    unit: str
    lower: float
    upper: float
    reference: float
    change_cost: float

    def __post_init__(self):
        if not self.name.strip() or not self.unit.strip():
            raise ValueError("Parameter name and unit required")
        if not all(math.isfinite(v) for v in (
            self.lower, self.upper, self.reference, self.change_cost
        )) or not self.lower <= self.reference <= self.upper or self.change_cost < 0:
            raise ValueError("Invalid parameter bounds, reference or cost")


@dataclass(frozen=True, slots=True)
class LinearLimit:
    name: str
    coefficients: tuple[float, ...]
    upper: float

    def __post_init__(self):
        if not self.name.strip() or not self.coefficients or not all(
            math.isfinite(v) for v in (*self.coefficients, self.upper)
        ):
            raise ValueError("Invalid linear limit")


@dataclass(frozen=True, slots=True)
class Feasibility:
    point: tuple[float, ...]
    cost: float
    violations: tuple[str, ...]

    @property
    def feasible(self) -> bool:
        return not self.violations


@dataclass(frozen=True, slots=True)
class ConstraintSet:
    parameters: tuple[Parameter, ...]
    budget: float
    limits: tuple[LinearLimit, ...] = ()
    fixed_cost: float = 0.0

    def __post_init__(self):
        if not self.parameters or len({p.name for p in self.parameters}) != len(self.parameters):
            raise ValueError("Unique parameters required")
        if not all(math.isfinite(v) and v >= 0 for v in (self.budget, self.fixed_cost)):
            raise ValueError("Invalid budget or fixed cost")
        if any(len(rule.coefficients) != len(self.parameters) for rule in self.limits):
            raise ValueError("Linear limit dimension mismatch")
        if len({rule.name for rule in self.limits}) != len(self.limits):
            raise ValueError("Duplicate linear limit name")

    def assess(self, point: tuple[float, ...]) -> Feasibility:
        """Check declared limits only, in the declared parameter order and units."""
        if len(point) != len(self.parameters) or not all(math.isfinite(v) for v in point):
            raise ValueError("Invalid candidate point")
        violations = []
        for p, value in zip(self.parameters, point):
            if not p.lower <= value <= p.upper:
                violations.append(f"bounds:{p.name}")
        cost = self.fixed_cost + math.fsum(
            p.change_cost * abs(value - p.reference)
            for p, value in zip(self.parameters, point)
        )
        if not math.isfinite(cost):
            raise ValueError("Nonfinite candidate cost")
        if cost > self.budget:
            violations.append("budget")
        for rule in self.limits:
            total = math.fsum(c * v for c, v in zip(rule.coefficients, point))
            if not math.isfinite(total):
                raise ValueError("Nonfinite constraint evaluation")
            if total > rule.upper:
                violations.append(f"linear:{rule.name}")
        return Feasibility(point, cost, tuple(violations))
