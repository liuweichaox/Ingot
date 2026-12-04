"""Evidence-gated candidate assessment; never authorizes physical execution."""
from dataclasses import dataclass
import math
from ingot_core.artifacts import digest

@dataclass(frozen=True,slots=True)
class SolutionPolicy:
    maximum_validation_rmse: float
    minimum_improvement: float

    def __post_init__(self):
        for v in (self.maximum_validation_rmse,self.minimum_improvement):
            if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v<0:
                raise ValueError("Policy thresholds must be finite nonnegative numbers")

def gate(metrics,policy):
    if metrics["rmse"]>policy.maximum_validation_rmse:
        return False,"validation_rmse_exceeds_limit"
    if metrics["rmse"]>=metrics["training_mean_baseline_rmse"]:
        return False,"model_does_not_beat_constant_baseline"
    return True,"predictive_gate_passed"

def assess_candidates(search_result,direction,policy,context):
    sign=1 if direction=="maximize" else -1
    result=[]
    for row in search_result["candidates"]:
        improvement=sign*(row["predicted_response"]-search_result["reference_prediction"])
        if improvement<=0 or improvement<policy.minimum_improvement:
            continue
        result.append({**row,"id":digest({"context":context,"point":row["point"]}),
                       "predicted_improvement":improvement,"status":"requires_experimental_validation",
                       "execution_authorized":False})
    return result
