"""datasets resource routes."""
import csv
from dataclasses import asdict
from hashlib import sha256
from apps.api.schemas.research import DatasetRequest
from apps.api.services.tables import read_table
from .projects import get_project
from fastapi import APIRouter
from apps.api.schemas.errors import ApiError
from apps.api import state

router = APIRouter()

def dataset_body(request, table):
    # Source classification is part of the stored identity.
    identity = sha256((table.snapshot_id + ":" + request.source_kind).encode()).hexdigest()
    return {**request.model_dump(), "id": identity, "snapshot_id": table.snapshot_id,
            "raw_sha256": table.ref.sha256, "schema_sha256": table.schema.digest,
            "row_count": len(table.rows)}

def save_checked_dataset(key, body):
    try:
        stored = state.store.save_dataset(key, body)
    except ValueError as error:
        raise ApiError(409, "dataset_integrity_failure", "Dataset integrity check failed") from error
    return checked_dataset(body["id"], stored)

def read_dataset(request: DatasetRequest):
    try:
        return read_table(request.model_dump())
    except (ValueError, ArithmeticError, csv.Error) as error:
        raise ApiError(422, "invalid_dataset_csv", str(error)) from error


@router.post("/api/projects/{key}/datasets/inspect")
def inspect_dataset(key: str, request: DatasetRequest):
    get_project(key)
    table = read_dataset(request)
    return {"row_count": len(table.rows), "issue_count": len(table.issues),
            "issues": [asdict(issue) for issue in table.issues[:25]]}


@router.post("/api/projects/{key}/datasets", status_code=201)
def create_dataset(key: str, request: DatasetRequest):
    get_project(key)
    body = dataset_body(request, read_dataset(request))
    return {k:v for k,v in save_checked_dataset(key, body).items() if k != "csv_text"}

@router.get("/api/projects/{key}/datasets")
def list_datasets(key: str):
    get_project(key)
    try:
        records = state.store.dataset_records(key)
    except ValueError as error:
        raise ApiError(409, "dataset_integrity_failure", "Dataset integrity check failed") from error
    return [{k: v for k, v in checked_dataset(dataset_id, body).items() if k != "csv_text"}
            for dataset_id, body in records]

@router.get("/api/projects/{key}/datasets/{dataset_id}")
def get_dataset(key: str, dataset_id: str):
    get_project(key)
    try:
        body = state.store.dataset(key, dataset_id)
    except ValueError as error:
        raise ApiError(409, "dataset_integrity_failure", "Dataset integrity check failed") from error
    if body is None:
        raise ApiError(404, "dataset_not_found", "Dataset not found")
    return checked_dataset(dataset_id, body)

def checked_dataset(dataset_id, body):
    try:
        request = DatasetRequest(**body)
        table = read_table(request.model_dump())
        expected = dataset_body(request, table)
        if type(body["row_count"]) is not int:
            raise ValueError("Invalid stored observation count")
        if expected["id"] != dataset_id or any(body[k] != expected[k] for k in
                ("id", "snapshot_id", "raw_sha256", "schema_sha256", "row_count")):
            raise ValueError("Dataset metadata mismatch")
    except (ValueError, KeyError, TypeError, csv.Error) as error:
        raise ApiError(409, "dataset_integrity_failure", "Dataset integrity check failed") from error
    return body
