"""Local, single-user research workbench composition root."""
import csv
from typing import Literal
from hashlib import sha256
import os
from apps.api.storage import Store
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
from fastapi import FastAPI, HTTPException, BackgroundTasks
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
            dataset = save_checked_dataset(key, dataset_body(DatasetRequest(**request.model_dump(), name='Profile input'), table))
    except (ValueError, ArithmeticError, csv.Error) as error:
        raise HTTPException(422, str(error)) from error
    return store.record(key, "profiled", {"method": "profile", "source_kind": request.source_kind, "dataset_ids": [dataset["id"]], "report": report})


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
            if train.ref.sha256 == validate.ref.sha256 or set(train.ids) & set(validate.ids):
                raise ValueError('Training and validation observations must not overlap')
            if request.method == "regression":
                report = services.regress(train, validate, request.features[0])
            elif request.method == "multivariate":
                report = services.adjust(train, validate, tuple(request.features))
            else:
                report = services.hypotheses(train, validate, tuple(request.features), request.threshold)
    except (ValueError, ArithmeticError, csv.Error) as error:
        raise HTTPException(422, str(error)) from error
    inputs = []
    for label, content, table in (("Training", request.csv_text, train), ("Validation", request.validation_csv, validate)):
        data = DatasetRequest(name=label, csv_text=content, observation_id=request.observation_id,
                              variables=request.variables, source_kind=request.source_kind)
        inputs.append(save_checked_dataset(key, dataset_body(data, table))["id"])
    return store.record(key, "analyzed", {"method": request.method, "source_kind": request.source_kind,
            "independence_verified": False, "observation_overlap_checked": True,
            "dataset_ids": inputs, "parameters": {"features": request.features, "threshold": request.threshold}, "report": report})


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

def save_checked_dataset(key, body):
    try:
        stored = store.save_dataset(key, body)
    except ValueError as error:
        raise HTTPException(409, "Dataset integrity check failed") from error
    return checked_dataset(body["id"], stored)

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
    return {k:v for k,v in save_checked_dataset(key, body).items() if k != "csv_text"}

@app.get("/api/projects/{key}/datasets")
def list_datasets(key: str):
    get_project(key)
    try:
        records = store.dataset_records(key)
    except ValueError as error:
        raise HTTPException(409, "Dataset integrity check failed") from error
    return [{k: v for k, v in checked_dataset(dataset_id, body).items() if k != "csv_text"}
            for dataset_id, body in records]

@app.get("/api/projects/{key}/datasets/{dataset_id}")
def get_dataset(key: str, dataset_id: str):
    get_project(key)
    try:
        body = store.dataset(key, dataset_id)
    except ValueError as error:
        raise HTTPException(409, "Dataset integrity check failed") from error
    if body is None:
        raise HTTPException(404, "Dataset not found")
    return checked_dataset(dataset_id, body)

def checked_dataset(dataset_id, body):
    try:
        request = DatasetRequest(**body)
        schema = Schema(request.observation_id, tuple(Variable(**v.model_dump()) for v in request.variables))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "input.csv"
            path.write_bytes(request.csv_text.encode("utf-8"))
            table = load_table(path, schema)
        expected = dataset_body(request, table)
        if not 1 <= len(table.rows) <= 10000 or type(body["row_count"]) is not int:
            raise ValueError("Invalid stored observation count")
        if expected["id"] != dataset_id or any(body[k] != expected[k] for k in
                ("id", "snapshot_id", "raw_sha256", "schema_sha256", "row_count")):
            raise ValueError("Dataset metadata mismatch")
    except (ValueError, KeyError, TypeError, csv.Error) as error:
        raise HTTPException(409, "Dataset integrity check failed") from error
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


def replay_baseline(record, datasets):
    from apps.api import services
    from ingot_core.artifacts import canonical_json
    method = record["method"]
    if method not in ("profile", "regression", "multivariate", "hypotheses"):
        return None
    tables = []
    with TemporaryDirectory() as folder:
        for index, dataset in enumerate(datasets):
            schema = Schema(dataset["observation_id"], tuple(Variable(**v) for v in dataset["variables"]))
            path = Path(folder) / f"{index}.csv"
            path.write_bytes(dataset["csv_text"].encode("utf-8"))
            tables.append(load_table(path, schema))
    if method == "profile":
        actual = services.profile(tables[0])
        saved = record["report"]
    else:
        params = record["parameters"]
        features = params["features"]
        if method == "regression":
            if len(features) != 1:
                raise ValueError("Regression requires one feature")
            actual = services.regress(*tables, features[0])["body"]
        elif method == "multivariate":
            actual = services.adjust(*tables, tuple(features))["body"]
        else:
            actual = services.hypotheses(*tables, tuple(features), params["threshold"])["body"]
        saved = record["report"]["body"]
    if canonical_json(actual["environment"]) != canonical_json(saved["environment"]):
        return None
    if canonical_json(actual) != canonical_json(saved):
        raise ValueError("Scientific result does not reproduce")
    return True


def replay_experiment(key, record, datasets):
    from ingot_core.artifacts import canonical_json, verify
    from apps.api.experiments import schema_for
    from ingot_scientist.feedback import review, collect
    method = record["method"]
    if method not in ("experiment_design", "experiment_review", "experiment_feedback"):
        return None
    if len(datasets) != 1:
        raise ValueError("Experiment requires one dataset")
    dataset = datasets[0]
    artifact = record["report"]
    body = artifact["body"]
    if method == "experiment_design":
        inputs = body["inputs"]
        if (inputs["schema_sha256"] != dataset["schema_sha256"]
                or record["source_kind"] != dataset["source_kind"]):
            raise ValueError("Experiment dataset mismatch")
        spec = {**body["parameters"]["spec"], "dataset_id": dataset["id"]}
        kind = body["capability"]["identifier"]
        if kind == "ingot.compute.factorial_design":
            actual = design_artifact(dataset, DesignRequest(**spec))
        elif kind == "ingot.compute.active_design":
            actual = active_artifact(dataset, ActiveRequest(**spec))
        elif kind == "ingot.compute.gaussian_process_acquisition":
            actual = bayesian_artifact(dataset, BayesianRequest(**spec))
        else:
            raise ValueError("Unknown experiment capability")
    else:
        proposal = get_report(key, record["proposal_id"])
        if (proposal["method"] != "experiment_design"
                or proposal["dataset_ids"] != record["dataset_ids"]
                or proposal["id"] != record["proposal_id"]):
            raise ValueError("Experiment proposal mismatch")
        verify_report(key, proposal["id"])
        result = body["result"]
        if method == "experiment_review":
            if record["source_kind"] != proposal["source_kind"]:
                raise ValueError("Review source mismatch")
            actual = review(proposal["report"], result["reviewer"], result["decision"], result["rationale"])
        else:
            approvals = [r for r in store.reports(key) if r.get("proposal_id") == proposal["id"]
                         and r["method"] == "experiment_review"]
            if len(approvals) != 1:
                raise ValueError("Unique experiment review required")
            approval = approvals[0]
            verify_report(key, approval["id"])
            if (not verify(approval["report"]) or record["source_kind"] != result["source_kind"]
                    or (dataset["source_kind"] == "synthetic" and result["source_kind"] != "synthetic")):
                raise ValueError("Feedback source mismatch")
            measurements = [{k:v for k,v in row.items() if k != "observation_id"} for row in result["records"]]
            actual = collect(proposal["report"], approval["report"], measurements, schema_for(dataset),
                             result["reviewer"], result["source"], result["source_kind"])
    if canonical_json(actual["body"]["environment"]) != canonical_json(body["environment"]):
        return None
    if canonical_json(actual) != canonical_json(artifact):
        raise ValueError("Experiment evidence does not reproduce")
    return True


@app.get("/api/projects/{key}/reports/{report_id}/verify")
def verify_report(key: str, report_id: str):
    from ingot_core.artifacts import verify
    try:
        record = get_report(key, report_id)
        if (record["id"] != report_id or record["project_id"] != key
                or record.get("sha256") != store.digest(record)):
            raise ValueError("Report identity or digest mismatch")
        ids = record.get("dataset_ids", [])
        if not isinstance(ids, list) or any(not isinstance(i, str) for i in ids):
            raise ValueError("Invalid dataset references")
        report = record["report"]
        artifact_integrity = None
        if record["method"] in ("regression", "multivariate", "hypotheses",
                                "experiment_design", "experiment_review", "experiment_feedback"):
            if not verify(report) or report["body"]["schema"] != "computation-artifact/1":
                raise ValueError("Invalid computation artifact")
            artifact_integrity = True
        datasets = [get_dataset(key, dataset_id) for dataset_id in ids]
        method = record["method"]
        if method == "profile":
            if len(datasets) != 1:
                raise ValueError("Profile requires one dataset")
            dataset = datasets[0]
            if (report["report_schema"] != "profile/1"
                    or report["method"] != "descriptive-pairwise-pearson/1"
                    or report["snapshot_id"] != dataset["snapshot_id"]
                    or report["dataset"]["sha256"] != dataset["raw_sha256"]
                    or report["schema_sha256"] != dataset["schema_sha256"]
                    or report["row_count"] != dataset["row_count"]
                    or record["source_kind"] != dataset["source_kind"]):
                raise ValueError("Profile dataset lineage mismatch")
        elif method in ("regression", "multivariate", "hypotheses"):
            from dataclasses import asdict
            from ingot_compute import regression, multivariate, inference
            from ingot_core.artifacts import canonical_json
            capability = {"regression": regression.CAPABILITY,
                          "multivariate": multivariate.CAPABILITY,
                          "hypotheses": inference.CAPABILITY}[method]
            if canonical_json(report["body"]["capability"]) != canonical_json(asdict(capability)):
                raise ValueError("Analysis capability mismatch")
            inputs = report["body"]["inputs"]
            if len(datasets) != 2:
                raise ValueError("Analysis requires two datasets")
            if method == "multivariate":
                references = [(inputs[role + "_snapshot"], inputs[role + "_raw_sha256"])
                              for role in ("train", "validation")]
            else:
                roles = ("training" if method == "regression" else "exploration", "validation")
                references = [(inputs[role]["snapshot"], inputs[role]["raw_sha256"]) for role in roles]
            for (snapshot, raw), dataset in zip(references, datasets):
                if (snapshot != dataset["snapshot_id"] or raw != dataset["raw_sha256"]
                        or dataset["schema_sha256"] != inputs["schema_sha256"]
                        or dataset["source_kind"] != record["source_kind"]):
                    raise ValueError("Analysis dataset lineage mismatch")
        replay_verified = replay_baseline(record, datasets)
        if method in ("experiment_design", "experiment_review", "experiment_feedback"):
            replay_verified = replay_experiment(key, record, datasets)
    except (ValueError, KeyError, TypeError, AttributeError, ArithmeticError, csv.Error) as error:
        raise HTTPException(409, "Report integrity check failed") from error
    return {"report_id": report_id, "report_integrity": True,
            "artifact_integrity": artifact_integrity,
            "replay_verified": replay_verified,
            "dataset_integrity": bool(ids), "dataset_ids": ids,
            "scientific_validity_verified": False}



from apps.api.experiments import ActiveRequest, active_artifact, DesignRequest, ReviewRequest, FeedbackRequest, design_artifact, review_artifact, feedback_artifact

@app.post("/api/projects/{key}/experiments", status_code=201)
def create_experiment(key: str, request: DesignRequest):
    dataset = get_dataset(key, request.dataset_id)
    try:
        artifact = design_artifact(dataset, request)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    return store.record(key, "experiment_designed", {"method": "experiment_design",
        "source_kind": dataset["source_kind"], "dataset_ids": [dataset["id"]], "report": artifact})

def experiment_record(key, proposal_id):
    proposal = get_report(key, proposal_id)
    if proposal["method"] != "experiment_design" or store.digest(proposal) != proposal.get("sha256"):
        raise HTTPException(409, "Invalid experiment proposal")
    verify_report(key, proposal_id)
    return proposal

@app.post("/api/projects/{key}/experiments/{proposal_id}/review")
def review_experiment(key: str, proposal_id: str, request: ReviewRequest):
    proposal = experiment_record(key, proposal_id)
    try:
        artifact = review_artifact(proposal["report"], request)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    try:
        return store.experiment_transition(key, proposal_id, [], {"method": "experiment_review",
            "source_kind": proposal["source_kind"], "dataset_ids": proposal["dataset_ids"], "report": artifact})
    except ValueError as error:
        raise HTTPException(409, str(error)) from error

@app.post("/api/projects/{key}/experiments/{proposal_id}/feedback")
def submit_experiment_feedback(key: str, proposal_id: str, request: FeedbackRequest):
    proposal = experiment_record(key, proposal_id)
    review = get_report(key, request.review_id)
    if review.get("proposal_id") != proposal_id or review["method"] != "experiment_review" or store.digest(review) != review.get("sha256"):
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
        return store.experiment_transition(key, proposal_id, ["experiment_review"], {"method": "experiment_feedback",
            "source_kind": request.source_kind, "dataset_ids": proposal["dataset_ids"], "report": artifact})
    except ValueError as error:
        raise HTTPException(409, str(error)) from error


@app.post("/api/projects/{key}/experiments/{proposal_id}/training-snapshot")
def experiment_training_snapshot(key: str, proposal_id: str):
    from apps.api.training import augmented_csv
    from ingot_core.artifacts import verify
    proposal = experiment_record(key, proposal_id)
    feedback = next((r for r in store.reports(key) if r.get("proposal_id") == proposal_id
                     and r["method"] == "experiment_feedback"), None)
    if feedback is None:
        raise HTTPException(409, "Experiment feedback required")
    if store.digest(feedback) != feedback.get("sha256") or not verify(feedback["report"]):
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
        return store.publish_training(key, proposal_id, dataset, parent["id"], feedback["id"], added,
                                      checked_dataset)
    except (ValueError, csv.Error) as error:
        raise HTTPException(422, str(error)) from error


@app.post("/api/projects/{key}/experiments/active", status_code=201)
def create_active_experiment(key: str, request: ActiveRequest):
    dataset = get_dataset(key, request.dataset_id)
    try:
        artifact = active_artifact(dataset, request)
    except (ValueError, ArithmeticError, csv.Error) as error:
        raise HTTPException(422, str(error)) from error
    return store.record(key, "experiment_designed", {"method": "experiment_design",
        "source_kind": dataset["source_kind"], "dataset_ids": [dataset["id"]], "report": artifact})


from apps.api.tasks import ResearchTask, workflow

@app.post("/api/projects/{key}/research-tasks")
def run_research_task(key: str, request: ResearchTask):
    train = get_dataset(key, request.training_id)
    validation = get_dataset(key, request.validation_id)
    try:
        result = workflow(key, request, train, validation, store.path)
    except (ValueError, ArithmeticError, csv.Error) as error:
        raise HTTPException(422, str(error)) from error
    return result

@app.get("/api/projects/{key}/research-tasks")
def list_research_tasks(key: str):
    import json
    get_project(key)
    with store.connection() as db:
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


from apps.api import knowledge as kb

@app.get("/api/projects/{key}/knowledge")
def get_knowledge(key: str):
    get_project(key)
    with store.connection() as db:
        return kb.view(kb.current(db,key))

@app.post("/api/projects/{key}/knowledge/claims")
def add_knowledge(key: str, request: kb.Entry):
    get_project(key)
    try:
        return kb.change(store,key,request)
    except RuntimeError as error:
        raise HTTPException(409,str(error)) from error
    except ValueError as error:
        raise HTTPException(422,str(error)) from error

@app.post("/api/projects/{key}/knowledge/reviews")
def review_knowledge(key: str, request: kb.ReviewEntry):
    return add_knowledge(key,request)

@app.post("/api/projects/{key}/knowledge/search")
def search_knowledge(key: str, request: kb.Search):
    get_project(key)
    try:
        with store.connection() as db:
            return kb.retrieve(kb.current(db,key),request.query)
    except ValueError as error:
        raise HTTPException(422,str(error)) from error


from apps.api import assistant as ai

@app.get("/api/settings")
def system_settings():
    return ai.settings()

@app.post("/api/projects/{key}/assistant/suggest")
def assistant_suggest(key: str, request: ai.Suggestion):
    dataset=get_dataset(key,request.dataset_id)
    if not request.consent:
        raise HTTPException(422,"Explicit consent to send context to configured model required")
    if not ai.settings()["configured"]:
        raise HTTPException(503,"Model service is not configured")
    with store.connection() as db:
        snapshot=kb.current(db,key)
    try:
        result=ai.suggest(request,dataset,snapshot)
    except Exception as error:
        raise HTTPException(502,"Model request failed or returned an invalid proposal") from error
    return store.record(key,get_project(key)["status"],{"method":"ai_suggestion","source_kind":dataset["source_kind"],
        "dataset_ids":[dataset["id"]],"scientific_evidence":False,"report":result})


class SuggestionReview(BaseModel):
    reviewer: str = Field(min_length=1,max_length=200)
    rationale: str = Field(min_length=1,max_length=2000)
    decision: Literal["accepted","rejected"]
    validation_id: str | None = None

def checked_suggestion(key, suggestion_id):
    record = get_report(key,suggestion_id)
    if record["method"] != "ai_suggestion" or store.digest(record) != record.get("sha256"):
        raise HTTPException(409,"Invalid suggestion")
    return record

@app.post("/api/projects/{key}/assistant/{suggestion_id}/review")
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
        return store.experiment_transition(key,suggestion_id,[],{"method":"ai_review","source_kind":suggestion["source_kind"],
            "dataset_ids":ids,"scientific_evidence":False,"report":{**request.model_dump(),"plan_id":digest(plan),
            "suggestion_sha256":suggestion["sha256"],"plan":plan}})
    except ValueError as error:
        raise HTTPException(409,str(error)) from error

def execute_suggestion(key: str, suggestion_id: str):
    suggestion = checked_suggestion(key,suggestion_id)
    records = [r for r in store.reports(key) if r.get("proposal_id")==suggestion_id]
    review = next((r for r in records if r["method"]=="ai_review"),None)
    if review is None or store.digest(review)!=review.get("sha256") or review["report"]["decision"]!="accepted":
        raise HTTPException(409,"Accepted review required")
    plan = suggestion["report"]["authorization"]["plan"]
    if review["report"]["suggestion_sha256"]!=suggestion["sha256"] or review["report"]["plan"]!=plan or plan["action"]!="discover":
        raise HTTPException(409,"No approved discovery plan")
    previous = next((r for r in records if r["method"]=="ai_execution"),None)
    if previous is not None:
        if store.digest(previous)!=previous.get("sha256"):
            raise HTTPException(409,"Execution record integrity failure")
        return previous
    request = ResearchTask(training_id=review["dataset_ids"][0],validation_id=review["dataset_ids"][1],
                           features=plan["features"],threshold=plan["threshold"])
    result = run_research_task(key,request)
    if result.get("status") != "completed":
        return {"report":{"workflow":result}}
    try:
        return store.experiment_transition(key,suggestion_id,["ai_review"],{"method":"ai_execution",
            "source_kind":suggestion["source_kind"],"dataset_ids":review["dataset_ids"],
            "report":{"review_id":review["id"],"suggestion_id":suggestion_id,"workflow":result,
                      "scientific_validity_verified":False}})
    except ValueError as error:
        raise HTTPException(409,str(error)) from error



from apps.api import jobs

from threading import Lock

queue_lock = Lock()

def execute_job(key,inputs):
    if "suggestion_id" in inputs:
        record=execute_suggestion(key,inputs["suggestion_id"])
        return {**record["report"]["workflow"],"execution_record_id":record.get("id"),"suggestion_id":inputs["suggestion_id"]}
    return run_research_task(key,ResearchTask(**inputs))

def drain_jobs():
    with queue_lock:
        while jobs.work_one(store,execute_job):
            pass

@app.post("/api/projects/{key}/research-jobs",status_code=202)
def enqueue_research_job(key: str,request: ResearchTask,background: BackgroundTasks):
    get_dataset(key,request.training_id)
    get_dataset(key,request.validation_id)
    try:
        identity=jobs.enqueue(store,key,request.model_dump())
    except ValueError as error:
        raise HTTPException(409,str(error)) from error
    background.add_task(drain_jobs)
    return {"job_id":identity}

@app.get("/api/projects/{key}/research-jobs")
def list_research_jobs(key: str):
    get_project(key)
    return jobs.list_jobs(store,key)

@app.post("/api/projects/{key}/research-jobs/{identity}/cancel")
def cancel_research_job(key: str,identity: str):
    get_project(key)
    if not jobs.cancel(store,key,identity):
        raise HTTPException(409,"Only queued jobs can be cancelled")
    return {"state":"cancelled"}

@app.post("/api/projects/{key}/research-jobs/resume",status_code=202)
def resume_queue(key: str,background: BackgroundTasks):
    get_project(key)
    background.add_task(drain_jobs)
    return {"state":"scheduled"}


class QueueRecovery(BaseModel):
    confirmed_abandoned: bool

@app.post("/api/projects/{key}/research-jobs/{identity}/interrupt")
def interrupt_research_job(key: str,identity: str,request: QueueRecovery,background: BackgroundTasks):
    get_project(key)
    if not request.confirmed_abandoned:
        raise HTTPException(422,"Confirm the previous executor has stopped")
    if not queue_lock.acquire(blocking=False):
        raise HTTPException(409,"Local executor is active")
    try:
        if not jobs.interrupt(store,key,identity):
            raise HTTPException(409,"No running claim for this project and job")
    finally:
        queue_lock.release()
    background.add_task(drain_jobs)
    return {"state":"interrupted"}


@app.post("/api/projects/{key}/assistant/{suggestion_id}/execute",status_code=202)
def enqueue_suggestion(key: str,suggestion_id: str,background: BackgroundTasks):
    suggestion=checked_suggestion(key,suggestion_id)
    review=next((r for r in store.reports(key) if r.get("proposal_id")==suggestion_id and r["method"]=="ai_review"),None)
    if review is None or store.digest(review)!=review.get("sha256") or review["report"]["decision"]!="accepted":
        raise HTTPException(409,"Accepted review required")
    plan=suggestion["report"]["authorization"]["plan"]
    if review["report"]["suggestion_sha256"]!=suggestion["sha256"] or review["report"]["plan"]!=plan or plan["action"]!="discover":
        raise HTTPException(409,"No approved discovery plan")
    try:
        identity=jobs.enqueue(store,key,{"suggestion_id":suggestion_id})
    except ValueError as error:
        raise HTTPException(409,str(error)) from error
    background.add_task(drain_jobs)
    return {"job_id":identity}


from apps.api.experiments import BayesianRequest,bayesian_artifact

@app.post("/api/projects/{key}/experiments/bayesian",status_code=201)
def create_bayesian_experiment(key: str,request: BayesianRequest):
    dataset=get_dataset(key,request.dataset_id)
    try:
        artifact=bayesian_artifact(dataset,request)
    except (ValueError,ArithmeticError,csv.Error) as error:
        raise HTTPException(422,str(error)) from error
    return store.record(key,"experiment_designed",{"method":"experiment_design","source_kind":dataset["source_kind"],
        "dataset_ids":[dataset["id"]],"report":artifact})
