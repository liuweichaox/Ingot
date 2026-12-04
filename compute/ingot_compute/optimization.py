"""Bounded deterministic grid search over a predictive linear surrogate."""
from itertools import product
import math
from ingot_core.artifacts import Capability

CAPABILITY=Capability("ingot.compute.bounded_grid_search","1.0.0","linear-surrogate-grid/1","candidate-ranking/1",
    ("Finite prespecified grid","Predictive surrogate is not an intervention model",
     "Marginal training bounds do not establish joint support"))

def search(model, axes, reference, costs, direction, budget, limit=10):
    p=len(model.coefficients)
    axes=tuple(tuple(a) for a in axes)
    if len(axes)!=p or len(reference)!=p or len(costs)!=p or direction not in ("maximize","minimize"):
        raise ValueError("Invalid search dimensions or objective")
    if not isinstance(limit,int) or not 1<=limit<=100:
        raise ValueError("Candidate limit must be 1–100")
    if not math.isfinite(budget) or budget<0 or any(not math.isfinite(c) or c<0 for c in costs):
        raise ValueError("Invalid cost budget")
    if any(not a or len(set(a))!=len(a) for a in axes):
        raise ValueError("Each grid axis must be nonempty and unique")
    if math.prod(map(len,axes))>100000:
        raise ValueError("Grid exceeds 100000 combinations")
    for i,axis in enumerate(axes):
        if any(not math.isfinite(v) or not model.minimum[i]<=v<=model.maximum[i] for v in (*axis,reference[i])):
            raise ValueError("Grid or reference outside marginal training bounds")
    candidates=[]
    rejected=0
    for point in product(*axes):
        cost=math.fsum(c*abs(v-r) for c,v,r in zip(costs,point,reference))
        if not math.isfinite(cost):
            raise ValueError("Nonfinite candidate cost")
        if cost>budget:
            rejected+=1
            continue
        predicted=model.intercept+math.fsum(c*v for c,v in zip(model.coefficients,point))
        if not math.isfinite(predicted):
            raise ValueError("Nonfinite prediction")
        candidates.append({"point":point,"predicted_response":predicted,"change_cost":cost})
    sign=-1 if direction=="maximize" else 1
    candidates.sort(key=lambda c:(sign*c["predicted_response"],c["change_cost"],c["point"]))
    reference_prediction=model.intercept+math.fsum(c*v for c,v in zip(model.coefficients,reference))
    if not math.isfinite(reference_prediction):
        raise ValueError("Nonfinite reference prediction")
    return {"evaluated":math.prod(map(len,axes)),"budget_rejected":rejected,
            "feasible_count":len(candidates),"reference_prediction":reference_prediction,
            "candidates":candidates[:limit]}
