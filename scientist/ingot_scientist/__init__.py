"""Research orchestration and report assembly via injected capabilities."""
from dataclasses import asdict, dataclass
import math
import platform
import sys
from typing import Callable, Protocol
from ingot_core import DatasetRef

class Snapshot(Protocol):
    ref: DatasetRef
    columns: tuple[str, str]
    pairs: tuple[tuple[float, float], ...]
    quality: object

@dataclass(frozen=True, slots=True)
class Question:
    text: str
    direction: str
    minimum_effect: float

    def __post_init__(self):
        if not self.text.strip():
            raise ValueError("Research question is required")
        if self.direction not in ("positive", "negative"):
            raise ValueError("Invalid direction")
        if not math.isfinite(self.minimum_effect) or not 0 < self.minimum_effect < 1:
            raise ValueError("Minimum effect must be between zero and one")

def investigate(explore: Snapshot, validation: Snapshot, question: Question,
                compute: Callable, assess: Callable, method: str) -> dict:
    if explore.columns != validation.columns:
        raise ValueError("Dataset columns differ")
    if explore.ref == validation.ref:
        raise ValueError("Exploration and validation datasets must differ")
    if set(explore.pairs).intersection(validation.pairs):
        raise ValueError("Exact numeric pairs overlap; possible validation leakage")
    stages = {}
    for label, dataset in (("exploration", explore), ("validation", validation)):
        result = compute(dataset.pairs)
        assessment = assess(result.n, result.ci95, question.direction, question.minimum_effect)
        stages[label] = {"dataset": asdict(dataset.ref), "quality": asdict(dataset.quality),
                         "result": asdict(result), "assessment": asdict(assessment)}
    e, v = (stages[k]["assessment"]["status"] for k in ("exploration", "validation"))
    outcome = ("supported_association" if e == v == "supported_association" else
               "not_supported" if "not_supported" in (e, v) else "inconclusive")
    return {
        "report_schema": "1", "question": asdict(question), "columns": list(explore.columns),
        "method": method, "environment": {"python": platform.python_version(),
            "implementation": platform.python_implementation(), "platform": sys.platform},
        "stages": stages, "outcome": outcome,
        "assumptions": ["Independent paired observations within and across datasets",
                        "Approximately bivariate normal sampling for Fisher intervals",
                        "Direction and effect threshold fixed before inspecting validation data"],
        "limitations": ["Association is not causation", "Independence and preregistration are user assertions, not proven by file checks",
                        "Complete-case analysis may be biased by missingness", "No adjustment for confounding, batch effects or multiple testing",
                        "Exact pair overlap check is conservative and cannot establish independence"],
        "next_step": "Seek domain review and independent experimental evidence before making a scientific or operational claim."
    }
