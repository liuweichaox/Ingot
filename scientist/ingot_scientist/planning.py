"""Research policy remains outside the model; freeze a proposal into a narrow plan."""
from ingot_core.artifacts import digest

def authorize(proposal,allowed_features,threshold):
    if not 0<threshold<1:
        raise ValueError("Invalid researcher-specified effect threshold")
    action=proposal["action"]
    features=tuple(proposal["features"])
    if action not in ("discover","stop") or len(set(features))!=len(features) or not set(features)<=set(allowed_features):
        raise ValueError("Proposal violates research scope")
    if action=="stop":
        if features:
            raise ValueError("Stop cannot contain feature selection")
        plan={"action":"stop","features":[],"threshold":threshold}
    else:
        if not features:
            raise ValueError("Discovery requires features")
        plan={"action":"discover","features":list(features),"threshold":threshold}
    return {"plan":plan,"plan_id":digest(plan),"execution_authorized":False,
            "requires_researcher_review":True,"model_output_is_evidence":False}
