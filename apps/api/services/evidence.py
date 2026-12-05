"""Replay stored scientific evidence using explicit report access callbacks."""
from pathlib import Path
from tempfile import TemporaryDirectory
from ingot_data.table import Schema, Variable, load_table
from apps.api.services.experiments import (DesignRequest, ActiveRequest, BayesianRequest,
    design_artifact, active_artifact, bayesian_artifact)

def replay_baseline(record, datasets):
    from apps.api.services import computation as services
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


def replay_experiment(key, record, datasets, *, get_report, verify_report, list_reports):
    from ingot_core.artifacts import canonical_json, verify
    from apps.api.services.experiments import schema_for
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
            approvals = [r for r in list_reports(key) if r.get("proposal_id") == proposal["id"]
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
