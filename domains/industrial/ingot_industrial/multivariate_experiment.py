"""Bind multivariate screening to the existing single-response review contract."""
from dataclasses import asdict
import math

from ingot_core.artifacts import Capability, envelope, verify
from ingot_scientist.feedback import FEEDBACK, collect as collect_feedback, review as review_proposal
from ingot_data.table import Schema

from .dataset import IndustrialDataset
from .multivariate_screening import MultivariateScreening, screen_multivariate

CAPABILITY = Capability("ingot.industrial.multivariate_proposal", "1",
                        "industrial-multivariate-screening/1", "experiment-proposal/1",
                        ("Historical screening only", "Manual review required"))


def propose(dataset: IndustrialDataset, report: MultivariateScreening,
            schema: Schema, index: int, protocol: str) -> dict:
    if report.blockers or len(report.targets) != 1 or len(report.validation) != 1:
        raise ValueError("Single-response screened candidate required")
    if type(index) is not int or not 0 <= index < len(report.front) or not protocol.strip():
        raise ValueError("Invalid candidate or protocol")
    fresh = screen_multivariate(dataset, report.validation[0].split,
                                report.constraints, report.targets, report.axes)
    if fresh.sha256 != report.sha256:
        raise ValueError("Screening recomputation mismatch")
    features = tuple(v for v in schema.variables if v.role == "feature")
    response = next(v for v in schema.variables if v.role == "response")
    parameters = report.constraints.parameters
    if tuple((v.name, v.unit) for v in features) != tuple((p.name, p.unit) for p in parameters):
        raise ValueError("Feature schema mismatch")
    if response.name != report.targets[0].column:
        raise ValueError("Response schema mismatch")
    for v in (*features, response):
        col = dataset.columns.index(v.name)
        if any((v.minimum is not None and r.values[col] < v.minimum)
               or (v.maximum is not None and r.values[col] > v.maximum) for r in dataset.records):
            raise ValueError("Historical data violates schema")
    candidate = fresh.front[index]
    if any((v.minimum is not None and x < v.minimum)
           or (v.maximum is not None and x > v.maximum) for v, x in zip(features, candidate.point)):
        raise ValueError("Candidate violates schema")
    check = report.constraints.assess(candidate.point)
    if not check.feasible or check.cost != candidate.cost:
        raise ValueError("Candidate violates constraints")
    return envelope(CAPABILITY,
                    {"schema_sha256": schema.digest, "screening": fresh.sha256,
                     "dataset_sha256": dataset.ref.sha256},
                    {"spec": {"features": [v.name for v in features],
                              "budget": report.constraints.budget, "protocol": protocol}},
                    {"status": "requires_review", "execution_authorized": False,
                     "selected": {"point": candidate.point, "cost": candidate.cost},
                     "predicted_response": candidate.predictions[0],
                     "response": response.name, "response_unit": response.unit,
                     "target": asdict(report.targets[0]),
                     "limitations": ["Local review only", "No prospective validation"]}, {})


def review(proposal, reviewer, decision, rationale):
    return review_proposal(proposal, reviewer, decision, rationale,
                           extra_capabilities=(CAPABILITY.identifier,))


def collect(proposal, approval, measurements, schema, reviewer, source, source_kind):
    return collect_feedback(proposal, approval, measurements, schema, reviewer, source,
                            source_kind, extra_capabilities=(CAPABILITY.identifier,))


def compare(proposal: dict, feedback: dict) -> dict:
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
    error = abs(observed-predicted) if record["status"] == "completed" else None
    if error is not None and not math.isfinite(error):
        raise ValueError("Nonfinite prediction error")
    return {"proposal": proposal["sha256"], "feedback": feedback["sha256"],
            "predicted": predicted, "observed": observed, "absolute_error": error,
            "status": record["status"], "source_kind": f["result"]["source_kind"],
            "budget_exceeded": f["result"]["budget_exceeded"],
            "execution_authorized": False, "externally_verified": False}
