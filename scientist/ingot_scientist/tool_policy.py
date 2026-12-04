"""Researcher-owned scientific scope and deterministic applicability checks."""
from ingot_core.artifacts import digest

def authorize_tool(selection,tools,scope,complete_counts,has_holdout):
    name=selection.tool
    if name=="stop":
        return {"status":"stopped","tool":"stop","physical_execution_authorized":False}
    if name not in tools:
        raise ValueError("Tool outside approved scope")
    features=tuple(scope["features"])
    if not features or len(set(features))!=len(features):
        raise ValueError("Invalid feature scope")
    reason=None
    if name=="association":
        if not has_holdout:
            reason="independent_holdout_required"
        elif not 0<scope["threshold"]<1:
            reason="invalid_effect_threshold"
        elif any(complete_counts.get(f,0)<8 for f in features):
            reason="insufficient_exploration_pairs"
    elif name=="regression":
        if not has_holdout:
            reason="independent_holdout_required"
        elif complete_counts.get("joint",0)<=len(features)+1:
            reason="insufficient_residual_degrees_of_freedom"
    elif name!="profile":
        raise ValueError("No scientific applicability policy for tool")
    if reason:
        return {"status":"blocked","tool":name,"reason":reason,"physical_execution_authorized":False}
    plan={"tool":name,"features":list(features),"threshold":scope["threshold"]}
    return {"status":"authorized_local_analysis","tool":name,"plan":plan,"plan_sha256":digest(plan),
            "physical_execution_authorized":False}
