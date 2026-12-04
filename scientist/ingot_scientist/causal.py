"""Conditional causal identification and estimation via injected ports."""
from dataclasses import asdict
import platform
from ingot_core.artifacts import envelope

def causal_report(table,graph,treatment,outcome,controls,identify,check,estimate,capability,environment):
    names=[v.name for v in table.schema.variables]
    if not set(graph.observed)<=set(names):
        raise ValueError("Observed graph nodes must be numeric schema variables")
    if controls is None:
        controls=identify(graph,treatment,outcome)
    result={"status":"not_identified","effect":None}
    excluded=None
    if controls is None:
        result["reason"]="no_observed_backdoor_set_found"
    else:
        controls=tuple(controls)
        ok,reason=check(graph,treatment,outcome,controls)
        result["reason"]=reason
        if ok:
            indices=[names.index(v) for v in (treatment,*controls,outcome)]
            rows=tuple(tuple(row[i] for i in indices) for row in table.rows if all(row[i] is not None for i in indices))
            excluded=len(table.rows)-len(rows)
            result={"status":"estimated_under_assumptions","reason":reason,"effect":asdict(estimate(rows)),
                    "effect_unit":table.schema.variables[names.index(outcome)].unit+" / "+table.schema.variables[names.index(treatment)].unit}
    result["limitations"]=["Graph correctness and absence of omitted common causes are not established by data",
        "Backdoor validity is conditional on supplied graph; no front-door or instrumental-variable identification",
        "Constant additive linear effect per treatment unit; no nonlinear or heterogeneous effect estimation",
        "HC3 interval is asymptotic, not exact; no guarantee under dependence or small samples",
        "Positivity, consistency, interference and missingness assumptions require external assessment",
        "No mechanism proof or intervention recommendation"]
    return envelope(capability,{"snapshot":table.snapshot_id,"raw_sha256":table.ref.sha256,"schema_sha256":table.schema.digest,"excluded":excluded},
        {"graph":asdict(graph),"treatment":treatment,"outcome":outcome,"controls":controls},result,
        {"python":platform.python_version(),**environment})
