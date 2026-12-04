"""Prespecified predictive gate followed by bounded proposal search."""
from dataclasses import asdict
import math
import platform
from ingot_core.artifacts import envelope,digest

def solve(train,validation,spec,policy,fit,evaluate,search,gate,assess,capability,environment):
    features=tuple(spec["features"])
    if not features or len(set(features))!=len(features):
        raise ValueError("Unique feature names required")
    if train.schema.digest!=validation.schema.digest:
        raise ValueError("Schema mismatch")
    if train.ref==validation.ref or set(train.ids)&set(validation.ids):
        raise ValueError("Training and validation observations overlap")
    names=[v.name for v in train.schema.variables]
    if not set(features)<={v.name for v in train.schema.variables if v.role=="feature"}:
        raise ValueError("Unknown feature")
    response=next(v.name for v in train.schema.variables if v.role=="response")
    indices=[names.index(v) for v in (*features,response)]
    def complete(table):
        return tuple(tuple(row[i] for i in indices) for row in table.rows if all(row[i] is not None for i in indices))
    a,b=complete(train),complete(validation)
    model=fit(a)
    metrics=evaluate(model,b)
    if set(spec["axes"])!=set(features) or set(spec["reference"])!=set(features) or set(spec["costs"])!=set(features):
        raise ValueError("Grid, reference and costs must match selected features")
    for f in features:
        v=train.schema.variables[names.index(f)]
        for x in (*spec["axes"][f],spec["reference"][f]):
            if isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) or (v.minimum is not None and x<v.minimum) or (v.maximum is not None and x>v.maximum):
                raise ValueError("Candidate violates schema bounds")
    ok,reason=gate(metrics,policy)
    inputs={"train_snapshot":train.snapshot_id,"validation_snapshot":validation.snapshot_id,
            "schema_sha256":train.schema.digest,"train_excluded":len(train.rows)-len(a),
            "validation_excluded":len(validation.rows)-len(b)}
    parameters={"spec":spec,"policy":asdict(policy),"response":response}
    result={"status":"model_rejected","reason":reason,"model":asdict(model),"validation":metrics,
            "candidates":[],"search":None}
    if ok:
        grid=search(model,[spec["axes"][f] for f in features],[spec["reference"][f] for f in features],
                    [spec["costs"][f] for f in features],spec["direction"],spec["budget"],spec.get("limit",10))
        proposals=assess(grid,spec["direction"],policy,digest({"inputs":inputs,"parameters":parameters,"model":asdict(model)}))
        result.update(status="proposals_for_review" if proposals else "no_qualifying_candidate",
                      search={k:v for k,v in grid.items() if k!="candidates"},candidates=proposals)
    result["limitations"]=["Predicted changes are not causal effects or measured improvements",
        "Held-out prediction metrics do not validate an optimized candidate",
        "Marginal range checks do not guarantee joint data support or physical feasibility",
        "Costs are user-specified linear change penalties, not verified monetary costs",
        "One response objective with a cost constraint; no general multiobjective optimizer",
        "Human review and prospective experiments required; no device control",
        "Do not retune the model or thresholds on the same holdout"]
    return envelope(capability,inputs,parameters,result,{"python":platform.python_version(),**environment})
