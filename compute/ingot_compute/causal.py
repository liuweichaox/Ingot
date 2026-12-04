"""Linear adjustment estimator with HC3 heteroskedasticity-robust uncertainty."""
from dataclasses import dataclass
import numpy as np
from ingot_core.artifacts import Capability
from .multivariate import arrays

CAPABILITY=Capability("ingot.compute.linear_backdoor_hc3","1.0.0","finite-treatment-controls-outcome/1","linear-effect-hc3/1",
    ("Correct supplied DAG and valid backdoor set","Consistency, positivity and no interference",
     "Correct additive linear conditional mean","Independent observations; asymptotic normal HC3 interval"))

@dataclass(frozen=True,slots=True)
class Effect:
    n: int
    estimate: float
    robust_se: float
    interval95: tuple[float,float]
    condition_number: float

def estimate(rows):
    x,y=arrays(rows)
    n,p=x.shape
    if n<max(20,p+3):
        raise ValueError("Insufficient observations for HC3 baseline")
    center=x.mean(axis=0)
    scale=x.std(axis=0)
    if np.any(scale==0) or not np.isfinite(scale).all():
        raise ValueError("Constant or invalid predictor")
    a=np.column_stack((np.ones(n),(x-center)/scale))
    u,s,vt=np.linalg.svd(a,full_matrices=False)
    if s[-1]<=0 or s[0]/s[-1]>1e8:
        raise ValueError("Rank deficient or ill-conditioned design")
    pinv=(vt.T/s)@u.T
    beta=pinv@y
    residual=y-a@beta
    leverage=(u*u).sum(axis=1)
    if np.any(1-leverage<1e-8):
        raise ValueError("Extreme leverage prevents HC3 inference")
    effect=float(beta[1]/scale[0])
    se=float(np.linalg.norm(pinv[1,:]*residual/(1-leverage))/scale[0])
    if not np.isfinite(effect) or not np.isfinite(se):
        raise ValueError("Nonfinite causal estimate")
    if se<=1e-14*max(1,abs(effect)):
        raise ValueError("Degenerate residual uncertainty; no reliable interval")
    return Effect(n,effect,se,(effect-1.959963984540054*se,effect+1.959963984540054*se),float(s[0]/s[-1]))
