"""Descriptive multivariable analysis; not inference or model selection."""
from dataclasses import dataclass
import math
import statistics
from . import pearson

@dataclass(frozen=True, slots=True)
class Summary:
    n: int
    minimum: float | None
    maximum: float | None
    mean: float | None
    median: float | None
    sample_sd: float | None

def summarize(values):
    vals = tuple(values)
    if any(not math.isfinite(v) for v in vals):
        raise ValueError("Finite values required")
    if not vals:
        return Summary(0,None,None,None,None,None)
    median = statistics.median(vals)
    if not math.isfinite(median):
        # For an overflowing middle-pair sum, halve both values before adding.
        # Keep the standard result whenever it is finite for report replay.
        ordered = sorted(vals)
        middle = len(ordered) // 2
        median = ordered[middle - 1] / 2 + ordered[middle] / 2
    sd = statistics.stdev(vals) if len(vals)>1 else None
    if sd is not None and not math.isfinite(sd):
        sd = None
    return Summary(len(vals),min(vals),max(vals),statistics.mean(vals),median,sd)

def associations(rows, names):
    """Pairwise complete observations; report each denominator."""
    if len(set(names)) != len(names) or any(len(row)!=len(names) for row in rows):
        raise ValueError("Invalid table dimensions")
    output = []
    for i,x in enumerate(names):
        for j in range(i+1,len(names)):
            pairs = tuple((row[i],row[j]) for row in rows if row[i] is not None and row[j] is not None)
            result = pearson(pairs)
            # This screen is descriptive. No unadjusted confidence intervals or significance claims.
            output.append({"x":x,"y":names[j],"n":result.n,"r":result.r,"reason":result.reason if result.r is None else None})
    return output
