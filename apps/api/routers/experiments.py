"""experiments resource routes."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
from apps.api.schemas.research import DatasetRequest
from ingot_data.table import Schema, Variable, load_table
from .datasets import get_dataset, dataset_body, checked_dataset
from .projects import get_report
from .reports import verify_report
from apps.api.services.experiments import ActiveRequest, active_artifact, DesignRequest, ReviewRequest, FeedbackRequest, design_artifact, review_artifact, feedback_artifact, BayesianRequest, bayesian_artifact
from fastapi import APIRouter, HTTPException
from apps.api import state

router = APIRouter()

@router.post("/api/projects/{key}/experiments", status_code=201)
def create_experiment(key: str, request: DesignRequest):
    dataset = get_dataset(key, request.dataset_id)
    try:
        artifact = design_artifact(dataset, request)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    return state.store.record(key, "experiment_designed", {"method": "experiment_design",
        "source_kind": dataset["source_kind"], "dataset_ids": [dataset["id"]], "report": artifact})

def experiment_record(key, proposal_id):
    proposal = get_report(key, proposal_id)
    if proposal["method"] != "experiment_design" or state.store.digest(proposal) != proposal.get("sha256"):
        raise HTTPException(409, "Invalid experiment proposal")
    verify_report(key, proposal_id)
    return proposal

@router.post("/api/projects/{key}/experiments/{proposal_id}/review")
def review_experiment(key: str, proposal_id: str, request: ReviewRequest):
    proposal = experiment_record(key, proposal_id)
    try:
        artifact = review_artifact(proposal["report"], request)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    try:
        return state.store.experiment_transition(key, proposal_id, [], {"method": "experiment_review",
            "source_kind": proposal["source_kind"], "dataset_ids": proposal["dataset_ids"], "report": artifact})
    except ValueError as error:
        raise HTTPException(409, str(error)) from error

@router.post("/api/projects/{key}/experiments/{proposal_id}/feedback")
def submit_experiment_feedback(key: str, proposal_id: str, request: FeedbackRequest):
    proposal = experiment_record(key, proposal_id)
    review = get_report(key, request.review_id)
    if review.get("proposal_id") != proposal_id or review["method"] != "experiment_review" or state.store.digest(review) != review.get("sha256"):
        raise HTTPException(409, "Review does not match proposal")
    verify_report(key, request.review_id)
    dataset = get_dataset(key, proposal["dataset_ids"][0])
    if dataset["source_kind"] == "synthetic" and request.source_kind != "synthetic":
        raise HTTPException(422, "Synthetic proposal requires synthetic feedback")
    try:
        artifact = feedback_artifact(dataset, proposal["report"], review["report"], request)
    except (ValueError, ArithmeticError) as error:
        raise HTTPException(422, str(error)) from error
    try:
        return state.store.experiment_transition(key, proposal_id, ["experiment_review"], {"method": "experiment_feedback",
            "source_kind": request.source_kind, "dataset_ids": proposal["dataset_ids"], "report": artifact})
    except ValueError as error:
        raise HTTPException(409, str(error)) from error


@router.post("/api/projects/{key}/experiments/{proposal_id}/training-snapshot")
def experiment_training_snapshot(key: str, proposal_id: str):
    from apps.api.services.training import augmented_csv
    from ingot_core.artifacts import verify
    proposal = experiment_record(key, proposal_id)
    feedback = next((r for r in state.store.reports(key) if r.get("proposal_id") == proposal_id
                     and r["method"] == "experiment_feedback"), None)
    if feedback is None:
        raise HTTPException(409, "Experiment feedback required")
    if state.store.digest(feedback) != feedback.get("sha256") or not verify(feedback["report"]):
        raise HTTPException(409, "Feedback integrity check failed")
    verify_report(key, feedback["id"])
    parent = get_dataset(key, proposal["dataset_ids"][0])
    result = feedback["report"]["body"]["result"]
    if result["budget_exceeded"]:
        raise HTTPException(409, "Budget overrun requires separate review")
    if (parent["source_kind"] == "synthetic") != (result["source_kind"] == "synthetic"):
        raise HTTPException(422, "Cannot mix synthetic and measured data")
    try:
        content, added = augmented_csv(parent, result["records"])
        request = DatasetRequest(**{**parent, "csv_text": content, "name": ("Training update " + parent["name"])[:200]})
        schema = Schema(request.observation_id, tuple(Variable(**v.model_dump()) for v in request.variables))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "training.csv"
            path.write_bytes(content.encode("utf-8"))
            table = load_table(path, schema)
            if len(table.rows) > 10000:
                raise ValueError("Training snapshot exceeds observation limit")
            dataset = dataset_body(request, table)
        return state.store.publish_training(key, proposal_id, dataset, parent["id"], feedback["id"], added,
                                      checked_dataset)
    except (ValueError, csv.Error) as error:
        raise HTTPException(422, str(error)) from error


@router.post("/api/projects/{key}/experiments/active", status_code=201)
def create_active_experiment(key: str, request: ActiveRequest):
    dataset = get_dataset(key, request.dataset_id)
    try:
        artifact = active_artifact(dataset, request)
    except (ValueError, ArithmeticError, csv.Error) as error:
        raise HTTPException(422, str(error)) from error
    return state.store.record(key, "experiment_designed", {"method": "experiment_design",
        "source_kind": dataset["source_kind"], "dataset_ids": [dataset["id"]], "report": artifact})

@router.post("/api/projects/{key}/experiments/bayesian",status_code=201)
def create_bayesian_experiment(key: str,request: BayesianRequest):
    dataset=get_dataset(key,request.dataset_id)
    try:
        artifact=bayesian_artifact(dataset,request)
    except (ValueError,ArithmeticError,csv.Error) as error:
        raise HTTPException(422,str(error)) from error
    return state.store.record(key,"experiment_designed",{"method":"experiment_design","source_kind":dataset["source_kind"],
        "dataset_ids":[dataset["id"]],"report":artifact})
