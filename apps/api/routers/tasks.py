"""tasks resource routes."""
import csv
from apps.api.services.tasks import ResearchTask, workflow
from .datasets import get_dataset
from .projects import get_project
from fastapi import APIRouter, HTTPException
from apps.api import state

router = APIRouter()

@router.post("/api/projects/{key}/research-tasks")
def run_research_task(key: str, request: ResearchTask):
    train = get_dataset(key, request.training_id)
    validation = get_dataset(key, request.validation_id)
    try:
        result = workflow(key, request, train, validation, state.store.path)
    except (ValueError, ArithmeticError, csv.Error) as error:
        raise HTTPException(422, str(error)) from error
    return result

@router.get("/api/projects/{key}/research-tasks")
def list_research_tasks(key: str):
    import json
    get_project(key)
    with state.store.connection() as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='runs'").fetchone():
            return []
        result = []
        for run_id, manifest in db.execute("SELECT id,manifest FROM runs ORDER BY rowid DESC"):
            inputs = json.loads(manifest)["inputs"]
            if inputs.get("project_id") != key:
                continue
            attempts = [{"task":task,"number":number,"state":state} for task,number,state in db.execute(
                "SELECT task,number,state FROM attempts WHERE run_id=? ORDER BY number", (run_id,))]
            result.append({"run_id":run_id,"inputs":inputs,"attempts":attempts})
        return result
