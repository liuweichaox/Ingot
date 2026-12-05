"""datasets resource routes."""
import csv
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from apps.api.schemas.research import DatasetRequest
from ingot_data.table import Schema, Variable, load_table
from .projects import get_project
from fastapi import APIRouter, HTTPException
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
        raise HTTPException(409, "Dataset integrity check failed") from error
    return checked_dataset(body["id"], stored)

@router.post("/api/projects/{key}/datasets", status_code=201)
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

@router.get("/api/projects/{key}/datasets")
def list_datasets(key: str):
    get_project(key)
    try:
        records = state.store.dataset_records(key)
    except ValueError as error:
        raise HTTPException(409, "Dataset integrity check failed") from error
    return [{k: v for k, v in checked_dataset(dataset_id, body).items() if k != "csv_text"}
            for dataset_id, body in records]

@router.get("/api/projects/{key}/datasets/{dataset_id}")
def get_dataset(key: str, dataset_id: str):
    get_project(key)
    try:
        body = state.store.dataset(key, dataset_id)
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
