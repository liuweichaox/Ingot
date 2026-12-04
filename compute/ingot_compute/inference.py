"""Approximate simultaneous Fisher intervals for prespecified correlations."""
from dataclasses import dataclass
from statistics import NormalDist
import math
from . import pearson
from ingot_core.artifacts import Capability

CAPABILITY=Capability("ingot.compute.correlation_inference","1.0.0","finite-pairs-family/1","correlation-interval-family/1",
    ("Independent paired observations","Approximate bivariate normal sampling",
     "Prespecified family and Bonferroni correction within each dataset"))

@dataclass(frozen=True,slots=True)
class Estimate:
    n: int
    r: float | None
    interval: tuple[float,float] | None
    reason: str | None

def estimate(pairs, family_size, alpha=0.05):
    if not isinstance(family_size,int) or isinstance(family_size,bool) or not 1<=family_size<=1000:
        raise ValueError("Family size must be 1–1000")
    if not 0<alpha<1:
        raise ValueError("Invalid alpha")
    result=pearson(pairs)
    if result.ci95 is None:
        return Estimate(result.n,result.r,None,result.reason)
    z=math.atanh(result.r)
    critical=NormalDist().inv_cdf(1-alpha/(2*family_size))
    margin=critical/math.sqrt(result.n-3)
    return Estimate(result.n,result.r,(math.tanh(z-margin),math.tanh(z+margin)),None)
