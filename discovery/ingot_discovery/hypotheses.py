"""Immutable, falsifiable interval hypotheses and evidence assessment."""
from dataclasses import dataclass
import math
from ingot_core.artifacts import digest

@dataclass(frozen=True,slots=True)
class Hypothesis:
    feature: str
    response: str
    kind: str
    threshold: float

    def __post_init__(self):
        if not all(isinstance(v,str) and v.strip() for v in (self.feature,self.response)) or self.feature==self.response:
            raise ValueError("Distinct named variables are required")
        if self.kind not in ("positive","negative","negligible"):
            raise ValueError("Unknown hypothesis kind")
        if isinstance(self.threshold,bool) or not isinstance(self.threshold,(int,float)) or not math.isfinite(self.threshold) or not 0<self.threshold<1:
            raise ValueError("Threshold must be between zero and one")

    @property
    def identifier(self):
        return digest({"schema":"hypothesis/1","feature":self.feature,"response":self.response,
                       "kind":self.kind,"threshold":float(self.threshold)})

    @property
    def region(self):
        t=self.threshold
        if self.kind=="positive":
            return (t,1.)
        if self.kind=="negative":
            return (-1.,-t)
        return (-t,t)

@dataclass(frozen=True,slots=True)
class EvidenceAssessment:
    status: str
    reason: str

def assess_interval(hypothesis,n,interval,min_n=8):
    if n<min_n or interval is None:
        return EvidenceAssessment("inconclusive","Insufficient observations or interval unavailable")
    lo,hi=interval
    if not all(math.isfinite(v) for v in (lo,hi)) or not -1<=lo<=hi<=1:
        raise ValueError("Invalid correlation interval")
    a,b=hypothesis.region
    # Strict containment avoids declaring two competing regions supported at shared boundaries.
    if lo>a and hi<b:
        return EvidenceAssessment("supported","Interval is strictly inside the prespecified region")
    if hi<a or lo>b:
        return EvidenceAssessment("counterevidence","Interval excludes the prespecified region")
    return EvidenceAssessment("inconclusive","Interval overlaps a decision boundary")

def combine(assessments):
    states=tuple(a.status for a in assessments)
    if len(states)!=2:
        raise ValueError("Exploration and validation assessments required")
    if "supported" in states and "counterevidence" in states:
        return "conflicting_evidence"
    if all(s=="supported" for s in states):
        return "replicated_association"
    if "counterevidence" in states:
        return "not_supported"
    return "inconclusive"
