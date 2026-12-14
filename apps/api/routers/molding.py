import csv
import sqlite3
from fastapi import APIRouter
from apps.api import state
from apps.api.repositories import molding
from apps.api.schemas.errors import ApiError
from apps.api.schemas.molding import Cycle, Sample, Reading
from apps.api.services.molding import assess, trace_summary

router = APIRouter(prefix="/api/molding")


@router.post("", status_code=201)
def append_record(request: Cycle | Sample | Reading):
    record = request.model_dump()
    if isinstance(request, Cycle):
        try:
            record["signals"] = trace_summary(request.trace)
        except (ValueError, csv.Error) as error:
            raise ApiError(422, "invalid_trace", str(error)) from error
    try:
        with state.store.connection() as db:
            molding.insert(db, record)
    except (sqlite3.IntegrityError, ValueError) as error:
        raise ApiError(409, "molding_conflict", str(error)) from error
    return {"saved": True}


@router.get("")
def history(include_trace: bool = False):
    with state.store.connection() as db:
        cycles = molding.history(db, include_trace)
    for cycle in cycles:
        for sample in cycle["samples"]:
            sample["screening"] = assess(cycle, sample["readings"])
    return cycles


@router.get("/trace")
def signal(cycle: str, channel: str):
    from io import StringIO

    with state.store.connection() as db:
        raw = molding.trace(db, cycle)
    if not raw:
        raise ApiError(404, "not_found", "Missing trace")
    reader = csv.reader(StringIO(raw.lstrip("\ufeff")))
    header = next(reader)
    if channel not in header[1:]:
        raise ApiError(404, "not_found", "Unknown channel")
    column = header.index(channel)
    return [(float(row[0]), float(row[column])) for row in reader]
