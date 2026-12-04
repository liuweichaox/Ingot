"""Propose one review-only nonlinear experiment from a frozen snapshot."""
import math
import platform
from ingot_core.artifacts import envelope,digest

def propose(table,spec,recommend,capability,environment):
    features=tuple(spec["features"])
    variables={v.name:v for v in table.schema.variables}
    if not features or len(set(features))!=len(features) or set(features)!={v.name for v in table.schema.variables if v.role=="feature"}:
        raise ValueError("Specify every schema feature")
    for key in ("question","protocol"):
        if not isinstance(spec[key],str) or not spec[key].strip():
            raise ValueError("Question and protocol required")
    response=next(v.name for v in table.schema.variables if v.role=="response")
    names=list(variables)
    indices=[names.index(f) for f in (*features,response)]
    rows=[tuple(row[i] for i in indices) for row in table.rows if all(row[i] is not None for i in indices)]
    points,costs=[],[]
    for candidate in spec["candidates"]:
        if set(candidate)!={"point","cost"} or set(candidate["point"])!=set(features):
            raise ValueError("Complete explicit candidate required")
        point=[]
        for f in features:
            x=candidate["point"][f]
            v=variables[f]
            if type(x) not in (int,float) or not math.isfinite(x) or (v.minimum is not None and x<v.minimum) or (v.maximum is not None and x>v.maximum):
                raise ValueError("Candidate violates schema bounds")
            point.append(x)
        points.append(point)
        costs.append(candidate["cost"])
    result=recommend(rows,points,costs,*(spec[k] for k in ("budget","direction","acquisition","length_scale","noise","beta","xi")))
    result["selection_status"]=result.pop("status")
    result["status"]="requires_review" if result["selected"] else "blocked"
    result["execution_authorized"]=False
    result["response"]=response
    result["factor_units"]={f:variables[f].unit for f in features}
    result["limitations"]=["Single-step finite-candidate acquisition, not global optimization",
        "Fixed standardized hyperparameters; no fitting or calibration of uncertainty",
        "EI uses posterior-mean incumbent; UCB uses nonnegative improvement divided by cost",
        "Latent uncertainty excludes future measurement noise",
        "Predictive improvement is not causal or experimentally validated",
        "Marginal range checks do not guarantee joint support or safety",
        "Human review required; no equipment control or feedback update"]
    result["proposal_id"]=digest({"snapshot":table.snapshot_id,"spec":spec,"selected":result["selected"]})
    return envelope(capability,{"snapshot":table.snapshot_id,"raw_sha256":table.ref.sha256,
        "schema_sha256":table.schema.digest,"complete_rows":len(rows),"excluded":len(table.rows)-len(rows)},
        {"spec":spec},result,{"python":platform.python_version(),**environment})
