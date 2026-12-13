"""reports resource routes."""
import csv
from apps.api.services.evidence import replay_baseline, replay_experiment, replay_training_update
from .projects import get_report
from .datasets import get_dataset
from fastapi import APIRouter
from apps.api.schemas.errors import ApiError
from apps.api import state

router = APIRouter()

@router.get("/api/projects/{key}/reports/{report_id}/verify")
def verify_report(key: str, report_id: str):
    from ingot_core.artifacts import verify
    try:
        record = get_report(key, report_id)
        if (record["id"] != report_id or record["project_id"] != key
                or record.get("sha256") != state.store.digest(record)):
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
            replay_verified = replay_experiment(key, record, datasets, get_report=get_report,
                verify_report=verify_report, list_reports=state.store.reports)
        elif method == "training_update":
            replay_verified = replay_training_update(key, record, datasets,
                verify_report=verify_report, list_reports=state.store.reports)
    except (ValueError, KeyError, TypeError, AttributeError, ArithmeticError, csv.Error) as error:
        raise ApiError(409, "report_integrity_failure", "Report integrity check failed") from error
    return {"report_id": report_id, "sha256": record["sha256"], "report_integrity": True,
            "artifact_integrity": artifact_integrity,
            "replay_verified": replay_verified,
            "dataset_integrity": bool(ids), "dataset_ids": ids,
            "scientific_validity_verified": False}
