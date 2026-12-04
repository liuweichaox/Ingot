"""Review-only active experiment proposals grounded in a frozen data snapshot."""
import math
import platform
from ingot_core.artifacts import envelope,digest

def propose(table,spec,select,capability,environment):
    features=tuple(spec["features"])
    variables={v.name:v for v in table.schema.variables}
    # Unmodeled controllable variables must not silently disappear from the design.
    if not features or len(set(features))!=len(features) or set(features)!={v.name for v in table.schema.variables if v.role=="feature"}:
        raise ValueError("Specify every schema feature for this baseline")
    for key in ("question","protocol"):
        if not isinstance(spec[key],str) or not spec[key].strip():
            raise ValueError("Question and protocol required")
    names=list(variables)
    response=next(v.name for v in table.schema.variables if v.role=="response")
    indices=[names.index(f) for f in features]
    yi=names.index(response)
    rows=[tuple(row[i] for i in indices) for row in table.rows if all(row[i] is not None for i in (*indices,yi))]
    candidates=[]
    costs=[]
    for candidate in spec["candidates"]:
        if set(candidate)!={"point","cost"} or set(candidate["point"])!=set(features):
            raise ValueError("Explicit complete candidate settings required")
        point=[]
        for f in features:
            value=candidate["point"][f]
            v=variables[f]
            if type(value) not in (int,float) or not math.isfinite(value) or (v.minimum is not None and value<v.minimum) or (v.maximum is not None and value>v.maximum):
                raise ValueError("Candidate violates schema bounds")
            point.append(value)
        candidates.append(point)
        costs.append(candidate["cost"])
    result=select(rows,candidates,costs,spec["budget"],spec["max_runs"])
    result["selection_status"]=result.pop("status")
    result["status"]="requires_review" if result["selected"] else "blocked"
    result["execution_authorized"]=False
    result["response"]=response
    result["factor_units"]={f:variables[f].unit for f in features}
    result["limitations"]=["Greedy local batch selection, not a guaranteed globally optimal design",
        "Log-determinant gain measures linear-model design information, not measured scientific improvement",
        "Assumes independent homoskedastic observations and a fixed additive model",
        "Marginal observed ranges do not establish joint support or physical feasibility",
        "No experimental measurements, feedback updates, or equipment control",
        "Human review of costs, feasibility, hazards, protocol and independent units required"]
    result["proposal_id"]=digest({"snapshot":table.snapshot_id,"spec":spec,"selected":result["selected"]})
    return envelope(capability,{"snapshot":table.snapshot_id,"raw_sha256":table.ref.sha256,
        "schema_sha256":table.schema.digest,"complete_rows":len(rows),"excluded":len(table.rows)-len(rows)},
        {"spec":spec},result,{"python":platform.python_version(),**environment})
