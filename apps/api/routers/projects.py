"""projects resource routes."""
import csv
from typing import Literal
from uuid import uuid4
from apps.api.services.example import example_evidence
from apps.api.schemas.research import Project
from fastapi import APIRouter, HTTPException
from apps.api.schemas.errors import ApiError
from apps.api import state
from apps.api.repositories.storage import ProjectHasActiveJobs, ProjectLimitReached

router = APIRouter()

@router.get("/api/health")
def health():
    return {"status": "ready", "scope": "local-single-user"}

@router.get("/api/projects")
def list_projects():
    return state.store.list_projects()

@router.get("/api/projects/deleted")
def list_deleted_projects():
    return state.store.deleted_projects()

@router.delete("/api/projects/{key}")
def delete_project(key: str):
    try:
        if not state.store.delete_project(key):
            raise ApiError(404, "project_not_found", "Project not found")
    except ProjectHasActiveJobs as error:
        raise ApiError(409, "project_has_active_jobs", str(error)) from error
    return {"status": "deleted"}

@router.post("/api/projects/{key}/restore")
def restore_project(key: str):
    try:
        if not state.store.restore_project(key):
            raise ApiError(404, "project_not_found", "Deleted project not found")
    except ProjectLimitReached as error:
        raise ApiError(409, "project_limit_reached", str(error)) from error
    return {"status": "restored"}

@router.post("/api/projects", status_code=201)
def create_project(request: Project):
    if not request.title.strip() or not request.question.strip():
        raise ApiError(422, "project_fields_required", "Title and question must not be blank")
    key = uuid4().hex
    project = {"id": key, **request.model_dump(), "status": "created"}
    try:
        state.store.create(project)
    except ProjectLimitReached as error:
        raise ApiError(409, "project_limit_reached", str(error)) from error
    return project

@router.get("/api/projects/{key}")
def get_project(key: str):
    project = state.store.project(key)
    if project is None:
        raise ApiError(404, "project_not_found", "Project not found")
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


@router.post("/api/projects/example", status_code=201)
def create_example(locale: Literal["en", "zh-CN"] = "en"):
    """Compute all evidence before committing a new, isolated project."""
    project = {
        "id": uuid4().hex, "status": "analyzed",
        "title": "合成示例 · 工艺响应" if locale == "zh-CN" else "Synthetic example · Process response",
        "question": ("温度和压力能否比训练集均值更准确地预测验证集的响应指数？"
                     if locale == "zh-CN" else
                     "Do temperature and pressure predict the held-out response index better than the training mean?"),
    }
    try:
        datasets, reports = example_evidence()
        state.store.create(project, datasets=datasets, reports=reports)
    except ProjectLimitReached as error:
        raise ApiError(409, "project_limit_reached", str(error)) from error
    except (OSError, KeyError, ValueError, ArithmeticError, csv.Error) as error:
        raise ApiError(500, "example_unavailable", "Could not build the synthetic example") from error
    return project
