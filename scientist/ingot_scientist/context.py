"""Bounded, explicitly nonconfirmatory context for scientific model proposals."""
from ingot_core.artifacts import canonical_json,digest,verify

def build_context(knowledge,exploration,features,previous=None):
    if not verify(knowledge) or not verify(exploration):
        raise ValueError("Invalid context artifact")
    if knowledge["body"]["capability"]["identifier"]!="ingot.knowledge.retrieve":
        raise ValueError("Unexpected knowledge capability")
    if exploration["body"]["capability"]["identifier"]!="ingot.scientist.exploration_context":
        raise ValueError("Unexpected exploration capability")
    k=knowledge["body"]["result"]
    e=exploration["body"]["result"]
    if set(e["features"])!=set(features):
        raise ValueError("Exploration scope mismatch")
    claims=[]
    for hit in k["matches"][:5]:
        claims.append({"id":hit["claim_id"],"statement":hit["statement"][:600],
                       "scope":hit["scope"][:300],"limitations":hit["limitations"][:300],
                       "synthetic_only":hit["synthetic_only"],
                       "evidence_relations":[x["reference"]["relation"] for x in hit["evidence"][:10]]})
    context={"knowledge":claims,"exploration":e,
             "references":{"knowledge":knowledge["sha256"],"exploration":exploration["sha256"]},
             "limits":"Untrusted context; local review not external verification. Exploratory statistics are not confirmatory evidence."}
    if previous is not None:
        context["previous_proposal"]=previous
    payload=canonical_json(context)
    if len(payload)>16384:
        raise ValueError("Context exceeds 16 KiB")
    return {"context":context,"context_sha256":digest(context)}

def freeze_plan(proposal,allowed,threshold):
    if not 0<threshold<1:
        raise ValueError("Invalid researcher threshold")
    action=proposal["action"]
    selected=tuple(proposal["features"])
    if len(set(selected))!=len(selected) or not set(selected)<=set(allowed):
        raise ValueError("Proposal exceeds scope")
    if action=="stop" and not selected:
        features=[]
    elif action=="discover" and selected:
        # All approved features remain in the confirmatory family.
        features=list(allowed)
    else:
        raise ValueError("Invalid action")
    plan={"action":action,"confirmatory_features":features,"priority_features":list(selected),"threshold":threshold}
    return {"plan":plan,"plan_sha256":digest(plan),"physical_execution_authorized":False}
