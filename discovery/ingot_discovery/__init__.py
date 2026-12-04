"""Conservative assessment of an explicitly directional association."""
from dataclasses import dataclass
import math

@dataclass(frozen=True, slots=True)
class Assessment:
    status: str
    explanation: str

def assess(n: int, interval: tuple[float, float] | None, direction: str,
           minimum_effect: float) -> Assessment:
    if direction not in ("positive", "negative"):
        raise ValueError("Direction must be positive or negative")
    if not math.isfinite(minimum_effect) or not 0 < minimum_effect < 1:
        raise ValueError("Minimum effect must be between zero and one")
    if n < 8 or interval is None:
        return Assessment("inconclusive", "Insufficient usable observations or uncertainty unavailable.")
    lo, hi = interval
    if direction == "negative":
        lo, hi = -hi, -lo
    if lo >= minimum_effect:
        return Assessment("supported_association", "Interval meets the prespecified directional effect threshold.")
    if hi < minimum_effect:
        return Assessment("not_supported", "Interval excludes the prespecified directional effect threshold.")
    return Assessment("inconclusive", "Interval crosses the prespecified effect threshold.")
