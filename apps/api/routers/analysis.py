"""analysis resource routes."""
import csv
from apps.api.schemas.research import ProfileRequest, AnalysisRequest, DatasetRequest, DatasetPair, StoredAnalysis
from apps.api.services.tables import PartitionError, check_partitions, read_table
from apps.api.services.computation import profile as profile_service
from .datasets import get_dataset, checked_dataset, dataset_body
from fastapi import APIRouter, HTTPException
from apps.api.schemas.errors import ApiError
from apps.api import state

router = APIRouter()

def publish(key, status, report, datasets):
    try:
        return state.store.record(
            key, status, {**report, "dataset_ids": [body["id"] for body in datasets]},
            datasets=datasets, validate_dataset=checked_dataset,
        )
    except ValueError as error:
        raise ApiError(409, "dataset_integrity_failure", "Dataset integrity check failed") from error


@router.post("/api/projects/{key}/profile")
def profile(key: str, request: ProfileRequest):
    if state.store.project(key) is None:
        raise ApiError(404, "project_not_found", "Project not found")
    try:
        table = read_table(request.model_dump())
        report = profile_service(table)
        dataset = dataset_body(DatasetRequest(**request.model_dump(), name="Profile input"), table)
    except (ValueError, ArithmeticError, csv.Error) as error:
        raise HTTPException(422, str(error)) from error
    return publish(key, "profiled", {"method": "profile", "source_kind": request.source_kind, "report": report}, [dataset])



@router.post("/api/projects/{key}/analysis")
def analysis(key: str, request: AnalysisRequest):
    from apps.api.services import computation as services
    if state.store.project(key) is None:
        raise ApiError(404, "project_not_found", "Project not found")
    try:
        data = request.model_dump()
        allowed = {v.name for v in request.variables if v.role == "feature"}
        if len(set(request.features)) != len(request.features) or not set(request.features) <= allowed:
            raise ValueError("Select distinct schema features")
        if request.method == "regression" and len(request.features) != 1:
            raise ValueError("Regression requires one feature")
        train = read_table(data)
        validate = read_table({**data, "csv_text": request.validation_csv})
        partition_columns = check_partitions(train, validate)
        if request.method == "regression":
            report = services.regress(train, validate, request.features[0])
        elif request.method == "multivariate":
            report = services.adjust(train, validate, tuple(request.features))
        else:
            report = services.hypotheses(train, validate, tuple(request.features), request.threshold)
    except PartitionError as error:
        raise ApiError(422, error.code, str(error), error.context) from error
    except (ValueError, ArithmeticError, csv.Error) as error:
        raise HTTPException(422, str(error)) from error
    inputs = []
    for label, content, table in (("Training", request.csv_text, train), ("Validation", request.validation_csv, validate)):
        data = DatasetRequest(name=label, csv_text=content, observation_id=request.observation_id,
                              variables=request.variables, source_kind=request.source_kind)
        inputs.append(dataset_body(data, table))
    return publish(key, "analyzed", {"method": request.method, "source_kind": request.source_kind,
            "independence_verified": False, "observation_overlap_checked": True,
            "partition_columns_checked": partition_columns,
            "parameters": {"features": request.features, "threshold": request.threshold}, "report": report}, inputs)

@router.post("/api/projects/{key}/datasets/{dataset_id}/profile")
def profile_dataset(key: str, dataset_id: str):
    body = get_dataset(key, dataset_id)
    return profile(key, ProfileRequest(**body))


def stored_pair(key: str, request: DatasetPair):
    train = get_dataset(key, request.training_id)
    validate = get_dataset(key, request.validation_id)
    if train["schema_sha256"] != validate["schema_sha256"]:
        raise ApiError(422, "dataset_schema_mismatch", "Dataset schemas must match")
    if train["raw_sha256"] == validate["raw_sha256"]:
        raise ApiError(422, "same_dataset_content", "Training and validation data must differ")
    if train["source_kind"] != validate["source_kind"]:
        raise ApiError(422, "dataset_source_mismatch", "Dataset source classifications must match")
    return train, validate


@router.post("/api/projects/{key}/dataset-analysis/check")
def check_dataset_analysis(key: str, request: DatasetPair):
    train, validate = stored_pair(key, request)
    try:
        columns = check_partitions(read_table(train), read_table(validate))
    except PartitionError as error:
        raise ApiError(422, error.code, str(error), error.context) from error
    return {"partition_columns_checked": columns}


@router.post("/api/projects/{key}/dataset-analysis")
def analyze_datasets(key: str, request: StoredAnalysis):
    train, validate = stored_pair(key, request)
    return analysis(key, AnalysisRequest(**train, validation_csv=validate["csv_text"],
                    method=request.method, features=request.features, threshold=request.threshold))
