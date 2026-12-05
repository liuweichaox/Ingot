"""assistant resource routes."""
from apps.api.services import assistant as ai, knowledge as kb
from apps.api.schemas.research import SuggestionReview
from .projects import get_project, get_report
from .datasets import get_dataset
from .tasks import ResearchTask, run_research_task
from fastapi import APIRouter, HTTPException
from apps.api import state

router = APIRouter()

@router.get("/api/settings")
def system_settings():
    return ai.settings()

@router.post("/api/settings/model/test")
def test_model_connection():
    if not ai.settings()["configured"]:
        raise HTTPException(409, "Model configuration is missing or invalid")
    try:
        return ai.test_connection()
    except Exception as error:
        raise HTTPException(502, "Model connection or response validation failed") from error


@router.post("/api/projects/{key}/assistant/suggest")
def assistant_suggest(key: str, request: ai.Suggestion):
    dataset=get_dataset(key,request.dataset_id)
    if not request.consent:
        raise HTTPException(422,"Explicit consent to send context to configured model required")
    if not ai.settings()["configured"]:
        raise HTTPException(503,"Model service is not configured")
    with state.store.connection() as db:
        snapshot=kb.current(db,key)
    try:
        result=ai.suggest(request,dataset,snapshot)
    except Exception as error:
        raise HTTPException(502,"Model request failed or returned an invalid proposal") from error
    return state.store.record(key,get_project(key)["status"],{"method":"ai_suggestion","source_kind":dataset["source_kind"],
        "dataset_ids":[dataset["id"]],"scientific_evidence":False,"report":result})



def checked_suggestion(key, suggestion_id):
    record = get_report(key,suggestion_id)
    if record["method"] != "ai_suggestion" or state.store.digest(record) != record.get("sha256"):
        raise HTTPException(409,"Invalid suggestion")
    return record

@router.post("/api/projects/{key}/assistant/{suggestion_id}/review")
def review_suggestion(key: str, suggestion_id: str, request: SuggestionReview):
    from ingot_core.artifacts import digest
    suggestion = checked_suggestion(key,suggestion_id)
    plan = suggestion["report"]["authorization"]["plan"]
    if not request.reviewer.strip() or not request.rationale.strip():
        raise HTTPException(422,"Reviewer and rationale required")
    ids = list(suggestion["dataset_ids"])
    if request.decision == "accepted" and plan["action"] == "discover":
        if not request.validation_id or request.validation_id == ids[0]:
            raise HTTPException(422,"Separate validation dataset required")
        train = get_dataset(key,ids[0])
        validation = get_dataset(key,request.validation_id)
        if train["schema_sha256"] != validation["schema_sha256"] or train["source_kind"] != validation["source_kind"]:
            raise HTTPException(422,"Validation schema or source mismatch")
        ids.append(request.validation_id)
    elif request.validation_id is not None:
        raise HTTPException(422,"Validation dataset not applicable")
    try:
        return state.store.experiment_transition(key,suggestion_id,[],{"method":"ai_review","source_kind":suggestion["source_kind"],
            "dataset_ids":ids,"scientific_evidence":False,"report":{**request.model_dump(),"plan_id":digest(plan),
            "suggestion_sha256":suggestion["sha256"],"plan":plan}})
    except ValueError as error:
        raise HTTPException(409,str(error)) from error

def execute_suggestion(key: str, suggestion_id: str):
    suggestion = checked_suggestion(key,suggestion_id)
    records = [r for r in state.store.reports(key) if r.get("proposal_id")==suggestion_id]
    review = next((r for r in records if r["method"]=="ai_review"),None)
    if review is None or state.store.digest(review)!=review.get("sha256") or review["report"]["decision"]!="accepted":
        raise HTTPException(409,"Accepted review required")
    plan = suggestion["report"]["authorization"]["plan"]
    if review["report"]["suggestion_sha256"]!=suggestion["sha256"] or review["report"]["plan"]!=plan or plan["action"]!="discover":
        raise HTTPException(409,"No approved discovery plan")
    previous = next((r for r in records if r["method"]=="ai_execution"),None)
    if previous is not None:
        if state.store.digest(previous)!=previous.get("sha256"):
            raise HTTPException(409,"Execution record integrity failure")
        return previous
    request = ResearchTask(training_id=review["dataset_ids"][0],validation_id=review["dataset_ids"][1],
                           features=plan["features"],threshold=plan["threshold"])
    result = run_research_task(key,request)
    if result.get("status") != "completed":
        return {"report":{"workflow":result}}
    try:
        return state.store.experiment_transition(key,suggestion_id,["ai_review"],{"method":"ai_execution",
            "source_kind":suggestion["source_kind"],"dataset_ids":review["dataset_ids"],
            "report":{"review_id":review["id"],"suggestion_id":suggestion_id,"workflow":result,
                      "scientific_validity_verified":False}})
    except ValueError as error:
        raise HTTPException(409,str(error)) from error
