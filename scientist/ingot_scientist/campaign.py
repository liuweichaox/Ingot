"""Pure campaign transition policy; execution remains external and manually reviewed."""
import math
from ingot_core.artifacts import digest,verify

def start(snapshot,schema,spec,budget,max_rounds,source_kind,target):
    if type(budget) not in (int,float) or not math.isfinite(budget) or budget<=0:
        raise ValueError("Positive finite campaign budget required")
    if type(max_rounds) is not int or not 1<=max_rounds<=100:
        raise ValueError("Invalid round limit")
    if source_kind not in ("synthetic","measured_attestation"):
        raise ValueError("Explicit campaign source kind required")
    if type(target) not in (int,float) or not math.isfinite(target):
        raise ValueError("Finite observed response target required")
    if spec["direction"] not in ("maximize","minimize"):
        raise ValueError("Invalid direction")
    return {"schema":"campaign/1","initial_snapshot":snapshot,"snapshot":snapshot,
        "schema_sha256":schema,"spec":spec,"budget":budget,"spent":0,"max_rounds":max_rounds,
        "source_kind":source_kind,"target":target,"rounds":[],"pending":None,"status":"ready"}

def remaining(state):
    return max(0,state["budget"]-state["spent"])

def offer(state,proposal):
    if state["status"]!="ready" or state["pending"] is not None:
        raise ValueError("Campaign not ready")
    if not verify(proposal) or proposal["body"]["capability"]["identifier"]!="ingot.compute.gaussian_process_acquisition":
        raise ValueError("Invalid campaign proposal")
    b=proposal["body"]
    if b["inputs"]["snapshot"]!=state["snapshot"] or b["inputs"]["schema_sha256"]!=state["schema_sha256"]:
        raise ValueError("Proposal snapshot mismatch")
    expected={**state["spec"],"budget":remaining(state)}
    if digest(b["parameters"]["spec"])!=digest(expected):
        raise ValueError("Proposal scope changed")
    if b["result"]["execution_authorized"] is not False:
        raise ValueError("Physical execution forbidden")
    if b["result"]["status"]=="blocked":
        return {**state,"status":"no_candidate"}
    selected=b["result"]["selected"]
    if b["result"]["status"]!="requires_review" or not 0<selected["cost"]<=remaining(state):
        raise ValueError("Invalid candidate or cost")
    return {**state,"pending":proposal,"status":"awaiting_feedback"}

def incorporate(state,feedback,new_snapshot):
    if state["status"]!="awaiting_feedback" or state["pending"] is None:
        raise ValueError("No outstanding proposal")
    if not verify(feedback) or feedback["body"]["capability"]["identifier"]!="ingot.scientist.experiment_feedback":
        raise ValueError("Invalid feedback")
    b=feedback["body"]
    r=b["result"]
    if b["inputs"]["proposal"]!=state["pending"]["sha256"] or b["inputs"]["schema_sha256"]!=state["schema_sha256"]:
        raise ValueError("Feedback does not match pending proposal")
    if r["source_kind"]!=state["source_kind"]:
        raise ValueError("Feedback source kind mismatch")
    if any(x["feedback"]==feedback["sha256"] for x in state["rounds"]):
        raise ValueError("Feedback already recorded")
    spent=math.fsum((state["spent"],r["actual_cost"]))
    if not math.isfinite(spent) or spent<state["spent"]:
        raise ValueError("Invalid cumulative spend")
    observations=[x["response"] for x in r["records"] if x["status"]=="completed"]
    hit=any((v>=state["target"] if state["spec"]["direction"]=="maximize" else v<=state["target"]) for v in observations)
    rounds=[*state["rounds"],{"proposal":state["pending"]["sha256"],"feedback":feedback["sha256"],
              "actual_cost":r["actual_cost"],"observations":observations,"snapshot":new_snapshot}]
    if spent>state["budget"] or r["budget_exceeded"]:
        status="budget_overrun"
    elif hit:
        status="observed_target_reached"
    elif not observations:
        status="measurement_failed"
    elif len(rounds)>=state["max_rounds"]:
        status="round_limit"
    elif spent>=state["budget"]:
        status="budget_exhausted"
    else:
        status="ready"
    return {**state,"snapshot":new_snapshot,"spent":spent,"rounds":rounds,"pending":None,"status":status}
