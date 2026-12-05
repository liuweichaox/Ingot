"""Local, single-user research workbench composition root."""
import csv
from hashlib import sha256
import os
from apps.api.storage import Store
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from ingot_data.table import Schema, Variable, load_table
from apps.api.services import profile as profile_service

app = FastAPI(title="Ingot Research API", version="0.1")
store = Store(os.environ.get('INGOT_DB_PATH', str(Path.home() / '.ingot' / 'research.sqlite3')))

class Project(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    question: str = Field(min_length=1, max_length=2000)

class Column(BaseModel):
    name: str
    unit: str
    role: str = "feature"
    minimum: float | None = None
    maximum: float | None = None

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
    return store.list_projects()

@app.post("/api/projects", status_code=201)
def create_project(request: Project):
    if not request.title.strip() or not request.question.strip():
        raise HTTPException(422, "Title and question must not be blank")
    key = uuid4().hex
    project = {"id": key, **request.model_dump(), "status": "created"}
    try:
        store.create(project)
    except ValueError as error:
        raise HTTPException(409, str(error)) from error
    return project

@app.post("/api/projects/{key}/profile")
def profile(key: str, request: ProfileRequest):
    if store.project(key) is None:
        raise HTTPException(404, "Project not found")
    try:
        schema = Schema(request.observation_id, tuple(Variable(**v.model_dump()) for v in request.variables))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "input.csv"
            path.write_bytes(request.csv_text.encode("utf-8"))
            table = load_table(path, schema)
            if not table.rows or len(table.rows) > 10000:
                raise ValueError("Expected 1 to 10000 observations")
            report = profile_service(table)
    except (ValueError, ArithmeticError, csv.Error) as error:
        raise HTTPException(422, str(error)) from error
    return store.record(key, "profiled", {"method": "profile", "source_kind": request.source_kind, "report": report})


class AnalysisRequest(ProfileRequest):
    validation_csv: str = Field(min_length=1, max_length=1000000)
    method: str = Field(pattern="^(regression|multivariate|hypotheses)$")
    features: list[str] = Field(min_length=1, max_length=29)
    threshold: float = Field(default=0.3, gt=0, lt=1)

@app.post("/api/projects/{key}/analysis")
def analysis(key: str, request: AnalysisRequest):
    from apps.api import services
    if store.project(key) is None:
        raise HTTPException(404, "Project not found")
    try:
        schema = Schema(request.observation_id, tuple(Variable(**v.model_dump()) for v in request.variables))
        allowed = {v.name for v in request.variables if v.role == "feature"}
        if len(set(request.features)) != len(request.features) or not set(request.features) <= allowed:
            raise ValueError("Select distinct schema features")
        if request.method == "regression" and len(request.features) != 1:
            raise ValueError("Regression requires one feature")
        with TemporaryDirectory() as folder:
            tables = []
            for name, content in (("train", request.csv_text), ("validation", request.validation_csv)):
                path = Path(folder) / (name + ".csv")
                path.write_bytes(content.encode("utf-8"))
                table = load_table(path, schema)
                if not 1 <= len(table.rows) <= 10000:
                    raise ValueError("Expected 1 to 10000 observations per dataset")
                tables.append(table)
            train, validate = tables
            if request.method == "regression":
                report = services.regress(train, validate, request.features[0])
            elif request.method == "multivariate":
                report = services.adjust(train, validate, tuple(request.features))
            else:
                report = services.hypotheses(train, validate, tuple(request.features), request.threshold)
    except (ValueError, ArithmeticError, csv.Error) as error:
        raise HTTPException(422, str(error)) from error
    return store.record(key, "analyzed", {"method": request.method, "source_kind": request.source_kind,
            "independence_verified": False, "report": report})


@app.get("/api/projects/{key}")
def get_project(key: str):
    project = store.project(key)
    if project is None:
        raise HTTPException(404, "Project not found")
    return project

@app.get("/api/projects/{key}/reports")
def list_reports(key: str):
    get_project(key)
    return store.reports(key)

@app.get("/api/projects/{key}/reports/{report_id}")
def get_report(key: str, report_id: str):
    get_project(key)
    report = store.report(key, report_id)
    if report is None:
        raise HTTPException(404, "Report not found")
    return report


class DatasetRequest(ProfileRequest):
    name: str = Field(min_length=1, max_length=200)

def dataset_body(request, table):
    # Source classification is part of the stored identity.
    identity = sha256((table.snapshot_id + ":" + request.source_kind).encode()).hexdigest()
    return {**request.model_dump(), "id": identity, "snapshot_id": table.snapshot_id,
            "raw_sha256": table.ref.sha256, "schema_sha256": table.schema.digest,
            "row_count": len(table.rows)}

@app.post("/api/projects/{key}/datasets", status_code=201)
def create_dataset(key: str, request: DatasetRequest):
    get_project(key)
    try:
        schema = Schema(request.observation_id, tuple(Variable(**v.model_dump()) for v in request.variables))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "input.csv"
            path.write_bytes(request.csv_text.encode("utf-8"))
            table = load_table(path, schema)
            if not 1 <= len(table.rows) <= 10000:
                raise ValueError("Expected 1 to 10000 observations")
            body = dataset_body(request, table)
    except (ValueError, ArithmeticError, csv.Error) as error:
        raise HTTPException(422, str(error)) from error
    return {k:v for k,v in store.save_dataset(key, body).items() if k != "csv_text"}

@app.get("/api/projects/{key}/datasets")
def list_datasets(key: str):
    get_project(key)
    return store.datasets(key)

@app.get("/api/projects/{key}/datasets/{dataset_id}")
def get_dataset(key: str, dataset_id: str):
    get_project(key)
    body = store.dataset(key, dataset_id)
    if body is None:
        raise HTTPException(404, "Dataset not found")
    if sha256(body["csv_text"].encode("utf-8")).hexdigest() != body["raw_sha256"]:
        raise HTTPException(409, "Dataset integrity check failed")
    return body

@app.post("/api/projects/{key}/datasets/{dataset_id}/profile")
def profile_dataset(key: str, dataset_id: str):
    body = get_dataset(key, dataset_id)
    return profile(key, ProfileRequest(**body))

class StoredAnalysis(BaseModel):
    training_id: str
    validation_id: str
    method: str = Field(pattern="^(regression|multivariate|hypotheses)$")
    features: list[str] = Field(min_length=1, max_length=29)
    threshold: float = Field(default=0.3, gt=0, lt=1)

@app.post("/api/projects/{key}/dataset-analysis")
def analyze_datasets(key: str, request: StoredAnalysis):
    train = get_dataset(key, request.training_id)
    validate = get_dataset(key, request.validation_id)
    if train["schema_sha256"] != validate["schema_sha256"]:
        raise HTTPException(422, "Dataset schemas must match")
    if train["raw_sha256"] == validate["raw_sha256"]:
        raise HTTPException(422, "Training and validation data must differ")
    if train["source_kind"] != validate["source_kind"]:
        raise HTTPException(422, "Dataset source classifications must match")
    return analysis(key, AnalysisRequest(**train, validation_csv=validate["csv_text"],
                    method=request.method, features=request.features, threshold=request.threshold))
