"""Deterministic numerical baseline; no database or model dependencies."""
from dataclasses import dataclass
import math
import statistics

METHOD = "pearson-fisher-z/1"

@dataclass(frozen=True, slots=True)
class Correlation:
    n: int
    r: float | None
    ci95: tuple[float, float] | None
    reason: str | None = None

def pearson(pairs: tuple[tuple[float, float], ...]) -> Correlation:
    n = len(pairs)
    if n < 4:
        return Correlation(n, None, None, "fewer_than_four_complete_pairs")
    x, y = zip(*pairs)
    if any(not math.isfinite(v) for v in (*x, *y)):
        raise ValueError("Computation requires finite values")
    if min(x) == max(x) or min(y) == max(y):
        return Correlation(n, None, None, "constant_variable")
    # Scale before centering to avoid overflow for large finite values.
    sx, sy = max(map(abs, x)), max(map(abs, y))
    a, b = tuple(v/sx for v in x), tuple(v/sy for v in y)
    if min(a) == max(a) or min(b) == max(b):
        return Correlation(n, None, None, "numerically_indistinguishable_values")
    r = max(-1.0, min(1.0, statistics.correlation(a, b)))
    # Fisher interval is approximate; perfect sample correlation is a boundary
    # at which the transform is undefined. Do not fabricate an interval.
    if abs(r) >= 1.0 - 1e-15:
        return Correlation(n, r, None, "fisher_interval_undefined_at_boundary")
    z = math.atanh(r)
    margin = 1.959963984540054 / math.sqrt(n - 3)
    return Correlation(n, r, (math.tanh(z-margin), math.tanh(z+margin)))
