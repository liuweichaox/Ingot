"""Local, single-user research workbench composition root."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from ingot_data.table import Schema, Variable, load_table
from ingot_compute.profile import summarize, associations
from ingot_scientist.profile import profile_table

app = FastAPI(title="Ingot Research API", version="0.1")
projects: dict[str, dict] = {}

class Project(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    question: str = Field(min_length=1, max_length=2000)

class Column(BaseModel):
    name: str
    unit: str
    role: str = "feature"

class ProfileRequest(BaseModel):
    csv_text: str = Field(min_length=1, max_length=1000000)
    observation_id: str
    variables: list[Column] = Field(min_length=2, max_length=30)
    source_kind: str = Field(pattern="^(synthetic|user_supplied)$")

@app.get("/api/health")
def health():
    return {"status": "ready", "scope": "local-single-user"}

@app.get("/api/projects")
def list_projects():
    return list(projects.values())

@app.post("/api/projects", status_code=201)
def create_project(request: Project):
    if not request.title.strip() or not request.question.strip():
        raise HTTPException(422, "Title and question must not be blank")
    if len(projects) >= 100:
        raise HTTPException(409, "Local project limit reached")
    key = uuid4().hex
    project = {"id": key, **request.model_dump(), "status": "created"}
    projects[key] = project
    return project

@app.post("/api/projects/{key}/profile")
def profile(key: str, request: ProfileRequest):
    if key not in projects:
        raise HTTPException(404, "Project not found")
    try:
        schema = Schema(request.observation_id, tuple(Variable(**v.model_dump()) for v in request.variables))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "input.csv"
            path.write_bytes(request.csv_text.encode("utf-8"))
            table = load_table(path, schema)
            if not table.rows or len(table.rows) > 10000:
                raise ValueError("Expected 1 to 10000 observations")
            report = profile_table(table, summarize, associations)
    except (ValueError, ArithmeticError, csv.Error) as error:
        raise HTTPException(422, str(error)) from error
    projects[key]["status"] = "profiled"
    return {"source_kind": request.source_kind, "report": report}
