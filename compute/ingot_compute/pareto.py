"""Deterministic Pareto front for finite minimization objectives."""
import math


def nondominated(values: tuple[tuple[float, ...], ...]) -> tuple[int, ...]:
    """Return indices of nondominated vectors; retain equal objective vectors."""
    if not values:
        return ()
    width = len(values[0])
    if not width or any(len(v) != width or not all(map(math.isfinite, v)) for v in values):
        raise ValueError("Finite, equally sized objective vectors required")
    if len(values) > 2000:
        raise ValueError("Pareto search exceeds 2000 candidates")
    return tuple(
        i for i, a in enumerate(values)
        if not any(
            all(x <= y for x, y in zip(b, a))
            and any(x < y for x, y in zip(b, a))
            for j, b in enumerate(values) if j != i
        )
    )
