"""Build a review-only design from a declared research scope."""
from ingot_core.artifacts import envelope,digest
import platform

def propose_design(schema,spec,design,capability):
    factors=tuple(spec["factors"])
    if not factors or len(set(factors))!=len(factors):
        raise ValueError("Unique factors required")
    variables={v.name:v for v in schema.variables}
    if not set(factors)<={v.name for v in schema.variables if v.role=="feature"}:
        raise ValueError("Factors must be declared schema features")
    if set(spec["levels"])!=set(factors):
        raise ValueError("Levels must match factors")
    if not isinstance(spec["question"],str) or not spec["question"].strip():
        raise ValueError("Research question required")
    if not isinstance(spec["protocol"],str) or not spec["protocol"].strip():
        raise ValueError("Measurement protocol reference required")
    for name in factors:
        v=variables[name]
        for x in spec["levels"][name]:
            if (v.minimum is not None and x<v.minimum) or (v.maximum is not None and x>v.maximum):
                raise ValueError("Factor level violates declared schema bounds")
    result=design([spec["levels"][f] for f in factors],spec["replicates"],spec["seed"],spec["cost_per_run"],spec["budget"])
    result["design_status"]=result.pop("status")
    result["status"]="requires_review" if result["design_status"]=="designed" else "blocked"
    result["execution_authorized"]=False
    result["response"]=next(v.name for v in schema.variables if v.role=="response")
    result["factor_units"]={f:variables[f].unit for f in factors}
    result["required_review"]=["physical feasibility of every combination","independent experimental units",
        "measurement protocol and calibration","hazards and operational limits","sample size and power justification",
        "randomization feasibility and potential batch effects"]
    result["limitations"]=["Full factorial design, not adaptive optimization",
        "Replication count is researcher supplied, not derived from statistical power",
        "Declared numeric bounds are not verified physical safety limits",
        "Randomization does not itself guarantee independence or eliminate interference",
        "No experiment has been performed and no equipment is controlled"]
    result["design_id"]=digest({"schema":schema.digest,"spec":spec,"runs":result["runs"]})
    return envelope(capability,{"schema_sha256":schema.digest},{"spec":spec},result,{"python":platform.python_version()})
