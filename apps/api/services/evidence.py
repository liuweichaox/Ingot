"""Replay stored scientific evidence using explicit report access callbacks."""
from apps.api.services.tables import check_partitions, read_table, schema_for
from apps.api.services.experiments import (DesignRequest, ActiveRequest, BayesianRequest,
    design_artifact, active_artifact, bayesian_artifact)
from apps.api.services.training import augmented_csv

def replay_baseline(record, datasets):
    from apps.api.services import computation as services
    from ingot_core.artifacts import canonical_json
    method = record["method"]
    if method not in ("profile", "regression", "multivariate", "hypotheses"):
        return None
    tables = [read_table(dataset) for dataset in datasets]
    if method != "profile":
        # Legacy reports lack column metadata. Still enforce isolation during replay.
        columns = check_partitions(*tables)
        if record.get("partition_columns_checked", columns) != columns:
            raise ValueError("Partition evidence mismatch")
        if (record.get("independence_verified", False) is not False
                or record.get("observation_overlap_checked", True) is not True):
            raise ValueError("Invalid partition claims")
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
    from ingot_scientist.feedback import review, collect
    method = record["method"]
    if method not in ("experiment_design", "experiment_review", "experiment_feedback"):
        return None
    if len(datasets) != 1:
        raise ValueError("Experiment requires one dataset")
    dataset = datasets[0]
    artifact = record["report"]
    body = artifact["body"]
    upstream_replayed = True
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
        upstream_replayed = verify_report(key, proposal["id"])["replay_verified"] is True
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
            approval_replayed = verify_report(key, approval["id"])["replay_verified"] is True
            upstream_replayed = upstream_replayed and approval_replayed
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
    return True if upstream_replayed else None


def replay_training_update(key, record, datasets, *, verify_report, list_reports):
    if len(datasets) != 2:
        raise ValueError("Training update requires parent and derived datasets")
    parent, derived = datasets
    update = record["report"]
    if (record["source_kind"] != parent["source_kind"]
            or derived["source_kind"] != parent["source_kind"]
            or derived["schema_sha256"] != parent["schema_sha256"]
            or update["parent_dataset_id"] != parent["id"]
            or update["training_dataset_id"] != derived["id"]):
        raise ValueError("Training dataset lineage mismatch")

    feedback_records = [
        report for report in list_reports(key)
        if report["method"] == "experiment_feedback" and report.get("proposal_id") == record["proposal_id"]
    ]
    if len(feedback_records) != 1:
        raise ValueError("Unique experiment feedback required")
    feedback = feedback_records[0]
    if feedback["id"] != update["feedback_id"] or feedback["dataset_ids"] != [parent["id"]]:
        raise ValueError("Training feedback lineage mismatch")
    verification = verify_report(key, feedback["id"])
    result = feedback["report"]["body"]["result"]
    if (result["budget_exceeded"]
            or (result["source_kind"] == "synthetic") != (parent["source_kind"] == "synthetic")):
        raise ValueError("Feedback is ineligible for training")
    csv_text, added = augmented_csv(parent, result["records"])
    if (csv_text != derived["csv_text"]
            or type(update["added_observations"]) is not int
            or update["added_observations"] != added):
        raise ValueError("Training snapshot does not reproduce")
    return verification["replay_verified"]
