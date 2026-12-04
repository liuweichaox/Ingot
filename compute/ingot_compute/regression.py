"""Single-feature least-squares predictive baseline with held-out metrics."""
from dataclasses import dataclass
import math
import statistics
from ingot_core.artifacts import Capability

CAPABILITY=Capability("ingot.compute.linear_regression","1.0.0","finite-pairs/1","linear-model-and-metrics/1",
    ("Linear prediction with intercept","Independent observations for generalization","No causal interpretation"))

@dataclass(frozen=True,slots=True)
class LinearModel:
    intercept: float
    slope: float
    training_mean: float
    n: int
    x_min: float
    x_max: float

def fit(pairs):
    pairs=tuple(pairs)
    if len(pairs)<3:
        raise ValueError("At least three training pairs are required")
    x,y=zip(*pairs)
    if not all(math.isfinite(v) for v in (*x,*y)):
        raise ValueError("Finite observations required")
    if min(x)==max(x):
        raise ValueError("Constant predictor")
    slope,intercept=statistics.linear_regression(x,y)
    mean=statistics.mean(y)
    if not all(math.isfinite(v) for v in (slope,intercept,mean)):
        raise ValueError("Nonfinite model")
    return LinearModel(intercept,slope,mean,len(pairs),min(x),max(x))

def evaluate(model,pairs):
    pairs=tuple(pairs)
    if len(pairs)<2:
        raise ValueError("At least two evaluation pairs required")
    if not all(math.isfinite(v) for pair in pairs for v in pair):
        raise ValueError("Finite observations required")
    residuals=[y-(model.intercept+model.slope*x) for x,y in pairs]
    baseline=[y-model.training_mean for _,y in pairs]
    def rmse(errors):
        return math.hypot(*errors)/math.sqrt(len(errors))
    result={"n":len(pairs),"mae":statistics.mean(map(abs,residuals)),
            "rmse":rmse(residuals),"training_mean_baseline_rmse":rmse(baseline),
            "outside_training_range":sum(not model.x_min<=x<=model.x_max for x,_ in pairs)}
    if not all(math.isfinite(v) for v in result.values()):
        raise ValueError("Nonfinite evaluation metric")
    return result
