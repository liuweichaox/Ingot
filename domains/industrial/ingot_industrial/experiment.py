"""Bridge screened candidates to the existing manual review/feedback contract."""
from dataclasses import asdict
import math

from ingot_core.artifacts import Capability, envelope, verify
from ingot_data.table import Schema
from ingot_scientist.feedback import FEEDBACK, collect as collect_feedback, review as review_proposal

from .workflow import ScreeningReport

CAPABILITY = Capability(
    "ingot.industrial.screening_proposal", "1", "industrial-screening/1",
    "experiment-proposal/1", ("Historical screening only", "Manual review required"),
)


def propose(report: ScreeningReport, schema: Schema, index: int, protocol: str) -> dict:
    if report.blockers or report.optimization is None or len(report.targets) != 1:
        raise ValueError("Single-response screened candidate required")
    if not protocol.strip() or type(index) is not int or not 0 <= index < len(report.optimization.front):
        raise ValueError("Invalid candidate or protocol")
    parameter = report.constraints.parameters[0]
    features = [v for v in schema.variables if v.role == "feature"]
    response = next(v for v in schema.variables if v.role == "response")
    if len(features) != 1 or features[0].name != parameter.name or features[0].unit != parameter.unit:
        raise ValueError("Feature schema mismatch")
    if response.name != report.targets[0].column:
        raise ValueError("Response schema mismatch")
    candidate = report.optimization.front[index]
    value = candidate.point[0]
    feature = features[0]
    if ((feature.minimum is not None and value < feature.minimum)
            or (feature.maximum is not None and value > feature.maximum)):
        raise ValueError("Candidate violates schema")
    check = report.constraints.assess(candidate.point)
    if not check.feasible or check.cost != candidate.cost:
        raise ValueError("Candidate violates declared constraints")
    return envelope(
        CAPABILITY, {"schema_sha256": schema.digest, "screening": report.sha256},
        {"spec": {"features": [parameter.name], "budget": report.constraints.budget,
                  "protocol": protocol}},
        {"status": "requires_review", "execution_authorized": False,
         "selected": {"point": candidate.point, "cost": candidate.cost},
         "predicted_response": candidate.predictions[0],
         "response": response.name, "response_unit": response.unit,
         "target": asdict(report.targets[0]),
         "limitations": ["Local review only; no equipment authorization",
                         "Historical screening is not prospective validation"]}, {},
    )


def compare(proposal: dict, feedback: dict) -> dict:
    """Summarize observed prediction error without promoting evidence."""
    if not verify(proposal) or not verify(feedback):
        raise ValueError("Invalid artifact integrity")
    p, f = proposal["body"], feedback["body"]
    if (p["capability"]["identifier"] != CAPABILITY.identifier
            or f["capability"]["identifier"] != FEEDBACK.identifier
            or f["inputs"]["proposal"] != proposal["sha256"]
            or f["inputs"]["schema_sha256"] != p["inputs"]["schema_sha256"]):
        raise ValueError("Feedback does not match proposal")
    records = f["result"]["records"]
    if len(records) != 1 or records[0]["run_id"] != "run-0001":
        raise ValueError("Expected one reviewed run")
    record = records[0]
    predicted = p["result"]["predicted_response"]
    observed = record["response"]
    error = abs(observed - predicted) if record["status"] == "completed" else None
    if error is not None and not math.isfinite(error):
        raise ValueError("Nonfinite prediction error")
    return {"proposal": proposal["sha256"], "feedback": feedback["sha256"],
            "predicted": predicted, "observed": observed, "absolute_error": error,
            "status": record["status"], "source_kind": f["result"]["source_kind"],
            "budget_exceeded": f["result"]["budget_exceeded"],
            "execution_authorized": False, "externally_verified": False}


def review(proposal, reviewer, decision, rationale):
    return review_proposal(proposal, reviewer, decision, rationale,
                           extra_capabilities=(CAPABILITY.identifier,))


def collect(proposal, approval, measurements, schema, reviewer, source, source_kind):
    return collect_feedback(proposal, approval, measurements, schema, reviewer, source,
                            source_kind, extra_capabilities=(CAPABILITY.identifier,))
