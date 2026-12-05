"""jobs resource routes."""
from threading import Lock
from fastapi import BackgroundTasks
from apps.api.repositories import jobs
from apps.api.schemas.research import QueueRecovery
from .projects import get_project
from .datasets import get_dataset
from .tasks import ResearchTask, run_research_task
from .assistant import checked_suggestion, execute_suggestion
from fastapi import APIRouter, HTTPException
from apps.api import state

router = APIRouter()

queue_lock = Lock()

def execute_job(key,inputs):
    if "suggestion_id" in inputs:
        record=execute_suggestion(key,inputs["suggestion_id"])
        return {**record["report"]["workflow"],"execution_record_id":record.get("id"),"suggestion_id":inputs["suggestion_id"]}
    return run_research_task(key,ResearchTask(**inputs))

def drain_jobs():
    with queue_lock:
        while jobs.work_one(state.store,execute_job):
            pass

@router.post("/api/projects/{key}/research-jobs",status_code=202)
def enqueue_research_job(key: str,request: ResearchTask,background: BackgroundTasks):
    get_dataset(key,request.training_id)
    get_dataset(key,request.validation_id)
    try:
        identity=jobs.enqueue(state.store,key,request.model_dump())
    except ValueError as error:
        raise HTTPException(409,str(error)) from error
    background.add_task(drain_jobs)
    return {"job_id":identity}

@router.get("/api/projects/{key}/research-jobs")
def list_research_jobs(key: str):
    get_project(key)
    return jobs.list_jobs(state.store,key)

@router.post("/api/projects/{key}/research-jobs/{identity}/cancel")
def cancel_research_job(key: str,identity: str):
    get_project(key)
    if not jobs.cancel(state.store,key,identity):
        raise HTTPException(409,"Only queued jobs can be cancelled")
    return {"state":"cancelled"}

@router.post("/api/projects/{key}/research-jobs/resume",status_code=202)
def resume_queue(key: str,background: BackgroundTasks):
    get_project(key)
    background.add_task(drain_jobs)
    return {"state":"scheduled"}



@router.post("/api/projects/{key}/research-jobs/{identity}/interrupt")
def interrupt_research_job(key: str,identity: str,request: QueueRecovery,background: BackgroundTasks):
    get_project(key)
    if not request.confirmed_abandoned:
        raise HTTPException(422,"Confirm the previous executor has stopped")
    if not queue_lock.acquire(blocking=False):
        raise HTTPException(409,"Local executor is active")
    try:
        if not jobs.interrupt(state.store,key,identity):
            raise HTTPException(409,"No running claim for this project and job")
    finally:
        queue_lock.release()
    background.add_task(drain_jobs)
    return {"state":"interrupted"}


@router.post("/api/projects/{key}/assistant/{suggestion_id}/execute",status_code=202)
def enqueue_suggestion(key: str,suggestion_id: str,background: BackgroundTasks):
    suggestion=checked_suggestion(key,suggestion_id)
    review=next((r for r in state.store.reports(key) if r.get("proposal_id")==suggestion_id and r["method"]=="ai_review"),None)
    if review is None or state.store.digest(review)!=review.get("sha256") or review["report"]["decision"]!="accepted":
        raise HTTPException(409,"Accepted review required")
    plan=suggestion["report"]["authorization"]["plan"]
    if review["report"]["suggestion_sha256"]!=suggestion["sha256"] or review["report"]["plan"]!=plan or plan["action"]!="discover":
        raise HTTPException(409,"No approved discovery plan")
    try:
        identity=jobs.enqueue(state.store,key,{"suggestion_id":suggestion_id})
    except ValueError as error:
        raise HTTPException(409,str(error)) from error
    background.add_task(drain_jobs)
    return {"job_id":identity}
