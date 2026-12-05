"""projects resource routes."""
from uuid import uuid4
from apps.api.schemas.research import Project
from fastapi import APIRouter, HTTPException
from apps.api import state

router = APIRouter()

@router.get("/api/health")
def health():
    return {"status": "ready", "scope": "local-single-user"}

@router.get("/api/projects")
def list_projects():
    return state.store.list_projects()

@router.post("/api/projects", status_code=201)
def create_project(request: Project):
    if not request.title.strip() or not request.question.strip():
        raise HTTPException(422, "Title and question must not be blank")
    key = uuid4().hex
    project = {"id": key, **request.model_dump(), "status": "created"}
    try:
        state.store.create(project)
    except ValueError as error:
        raise HTTPException(409, str(error)) from error
    return project

@router.get("/api/projects/{key}")
def get_project(key: str):
    project = state.store.project(key)
    if project is None:
        raise HTTPException(404, "Project not found")
    return project

@router.get("/api/projects/{key}/reports")
def list_reports(key: str):
    get_project(key)
    return state.store.reports(key)

@router.get("/api/projects/{key}/reports/{report_id}")
def get_report(key: str, report_id: str):
    get_project(key)
    report = state.store.report(key, report_id)
    if report is None:
        raise HTTPException(404, "Report not found")
    return report
