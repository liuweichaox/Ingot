"""analysis resource routes."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
from apps.api.schemas.research import ProfileRequest, AnalysisRequest, DatasetRequest, StoredAnalysis
from ingot_data.table import Schema, Variable, load_table
from apps.api.services.computation import profile as profile_service
from .datasets import get_dataset, save_checked_dataset, dataset_body
from fastapi import APIRouter, HTTPException
from apps.api import state

router = APIRouter()

@router.post("/api/projects/{key}/profile")
def profile(key: str, request: ProfileRequest):
    if state.store.project(key) is None:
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
    return state.store.record(key, "profiled", {"method": "profile", "source_kind": request.source_kind, "dataset_ids": [dataset["id"]], "report": report})



@router.post("/api/projects/{key}/analysis")
def analysis(key: str, request: AnalysisRequest):
    from apps.api.services import computation as services
    if state.store.project(key) is None:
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
    return state.store.record(key, "analyzed", {"method": request.method, "source_kind": request.source_kind,
            "independence_verified": False, "observation_overlap_checked": True,
            "dataset_ids": inputs, "parameters": {"features": request.features, "threshold": request.threshold}, "report": report})

@router.post("/api/projects/{key}/datasets/{dataset_id}/profile")
def profile_dataset(key: str, dataset_id: str):
    body = get_dataset(key, dataset_id)
    return profile(key, ProfileRequest(**body))


@router.post("/api/projects/{key}/dataset-analysis")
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
