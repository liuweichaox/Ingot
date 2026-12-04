"""Deterministic research decisions; model proposals never establish findings."""
from ingot_core.artifacts import verify

def decide(artifact,features):
    if not verify(artifact):
        raise ValueError("Invalid evidence artifact")
    body=artifact["body"]
    if body["capability"]["identifier"]!="ingot.compute.correlation_inference":
        raise ValueError("Unexpected evidence capability")
    if tuple(body["parameters"]["features"])!=tuple(features):
        raise ValueError("Evidence scope mismatch")
    rows=body["result"]["hypotheses"]
    expected={(f,k) for f in features for k in ("positive","negative","negligible")}
    actual=[(r["hypothesis"]["feature"],r["hypothesis"]["kind"]) for r in rows]
    if len(actual)!=len(expected) or set(actual)!=expected:
        raise ValueError("Incomplete competing hypothesis family")
    outcomes={r["outcome"] for r in rows}
    if not outcomes<={"conflicting_evidence","replicated_association","not_supported","inconclusive"}:
        raise ValueError("Unknown scientific assessment")
    if "conflicting_evidence" in outcomes:
        status,next_step="conflicting_evidence","review_sampling_and_collect_fresh_evidence"
    elif "inconclusive" in outcomes:
        status,next_step="evidence_gap","review_uncertainty_and_design_fresh_validation"
    elif "replicated_association" in outcomes:
        status,next_step="association_supported","review_domain_assumptions_before_causal_study"
    else:
        status,next_step="no_supported_hypothesis","review_question_and_assumptions"
    return {"status":status,"next_step":next_step,"evidence_sha256":artifact["sha256"],
            "hypotheses":[{"id":r["id"],"outcome":r["outcome"]} for r in rows],
            "stop":True,"reason":"Frozen holdout evaluated once; further tests require a new study",
            "causal_claim":False,"experiment_authorized":False}
