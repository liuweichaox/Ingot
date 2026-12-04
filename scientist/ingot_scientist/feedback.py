"""Local experiment review and measurement attestation; never authorizes equipment."""
import math
from ingot_core.artifacts import Capability,envelope,verify,digest

REVIEW=Capability("ingot.scientist.experiment_review","1","experiment-proposal/1","review-record/1",("Local unauthenticated reviewer attestation",))
FEEDBACK=Capability("ingot.scientist.experiment_feedback","1","reviewed-measurement/1","feedback-record/1",("Measurement provenance is declared, not independently verified",))
SUPPORTED={"ingot.compute.factorial_design","ingot.compute.active_design","ingot.compute.gaussian_process_acquisition"}

def text(value):
    if not isinstance(value,str) or not value.strip() or len(value)>2000:
        raise ValueError("Nonempty bounded attestation text required")
    return value

def planned_runs(proposal, *, extra_capabilities=()):
    if not verify(proposal):
        raise ValueError("Invalid proposal integrity")
    body=proposal["body"]
    kind=body["capability"]["identifier"]
    result=body["result"]
    spec=body["parameters"]["spec"]
    if (kind not in SUPPORTED and kind not in extra_capabilities) or result["status"]!="requires_review" or result["execution_authorized"] is not False:
        raise ValueError("Unsupported or blocked experiment proposal")
    if kind=="ingot.compute.factorial_design":
        factors=spec["factors"]
        runs=[{"run_id":r["run_id"],"point":dict(zip(factors,r["levels"])), "estimated_cost":spec["cost_per_run"]} for r in result["runs"]]
    else:
        factors=spec["features"]
        selected=result["selected"]
        if isinstance(selected,dict):
            selected=[selected]
        runs=[{"run_id":f"run-{i+1:04d}","point":dict(zip(factors,r["point"])),"estimated_cost":r["cost"]} for i,r in enumerate(selected)]
    if not runs or len({r["run_id"] for r in runs})!=len(runs):
        raise ValueError("Invalid planned runs")
    return runs

def review(proposal,reviewer,decision,rationale, *, extra_capabilities=()):
    planned_runs(proposal, extra_capabilities=extra_capabilities)
    if decision not in ("accepted_for_manual_reviewed_work","rejected"):
        raise ValueError("Invalid review decision")
    return envelope(REVIEW,{"proposal":proposal["sha256"]},{},
        {"reviewer":text(reviewer),"decision":decision,"rationale":text(rationale),
         "execution_authorized":False,"authenticated":False},{})

def collect(proposal,approval,measurements,schema,reviewer,source,source_kind, *, extra_capabilities=()):
    runs=planned_runs(proposal, extra_capabilities=extra_capabilities)
    if not verify(approval) or approval["body"]["capability"]["identifier"]!=REVIEW.identifier or approval["body"]["inputs"]["proposal"]!=proposal["sha256"]:
        raise ValueError("Review does not match proposal")
    if approval["body"]["result"]["decision"]!="accepted_for_manual_reviewed_work":
        raise ValueError("Proposal not accepted")
    if proposal["body"]["inputs"]["schema_sha256"]!=schema.digest:
        raise ValueError("Schema mismatch")
    features={v.name for v in schema.variables if v.role=="feature"}
    response=next(v for v in schema.variables if v.role=="response")
    expected={r["run_id"]:r for r in runs}
    if source_kind not in ("synthetic","measured_attestation"):
        raise ValueError("Explicit source kind required")
    if not isinstance(measurements,list) or len(measurements)!=len(runs):
        raise ValueError("Complete batch including failed runs required")
    records=[]
    seen=set()
    for m in measurements:
        if set(m)!={"run_id","point","status","response","actual_cost","note"}:
            raise ValueError("Invalid measurement fields")
        key=m["run_id"]
        if key in seen or key not in expected:
            raise ValueError("Unknown or duplicate run")
        seen.add(key)
        if set(m["point"])!=features or m["point"]!=expected[key]["point"] or any(type(v) not in (int,float) or not math.isfinite(v) for v in m["point"].values()):
            raise ValueError("Measured settings must exactly match full planned settings")
        cost=m["actual_cost"]
        if type(cost) not in (int,float) or not math.isfinite(cost) or cost<0:
            raise ValueError("Invalid actual cost")
        if m["status"]=="completed":
            v=m["response"]
            if type(v) not in (int,float) or not math.isfinite(v) or (response.minimum is not None and v<response.minimum) or (response.maximum is not None and v>response.maximum):
                raise ValueError("Invalid measured response")
        elif m["status"]=="failed":
            if m["response"] is not None:
                raise ValueError("Failed run cannot contribute response")
        else:
            raise ValueError("Unknown run status")
        text(m["note"])
        records.append({**m,"observation_id":digest({"proposal":proposal["sha256"],"run":key})})
    records.sort(key=lambda v:v["run_id"])
    spent=math.fsum(r["actual_cost"] for r in records)
    budget=proposal["body"]["parameters"]["spec"]["budget"]
    return envelope(FEEDBACK,{"proposal":proposal["sha256"],"review":approval["sha256"],"schema_sha256":schema.digest},{},
        {"records":records,"source":text(source),"source_kind":source_kind,"reviewer":text(reviewer),
         "externally_verified":False,"actual_cost":spent,"budget":budget,"budget_exceeded":spent>budget,
         "remaining_budget":max(0,budget-spent),"execution_authorized":False,
         "next_step":"review_budget_overrun" if spent>budget else "review_and_update_training_data",
         "limitations":["Local attestations are not authenticated or independent validation",
             "Failed runs retained but excluded from numeric training rows",
             "No automatic causal claim, equipment control, or knowledge promotion"]},{})
