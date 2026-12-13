import pytest
from apps.api import state as api_main
from fastapi.testclient import TestClient
from apps.api.main import app

def test_analysis_validation():
    client = TestClient(app)
    key = client.post("/api/projects", json={"title":"Model test","question":"Held-out response"}).json()["id"]
    payload = {"csv_text":"id,x,y\na,1,2\nb,2,4\nc,3,6\nd,4,8\n",
               "validation_csv":"id,x,y\ne,5,10\nf,6,12\ng,7,14\nh,8,16\n",
               "observation_id":"id","source_kind":"synthetic",
               "variables":[{"name":"x","unit":"1"},{"name":"y","unit":"1","role":"response"}],
               "method":"regression","features":["x"]}
    response = client.post(f"/api/projects/{key}/analysis", json=payload)
    assert response.status_code == 200, response.text
    assert response.json()["source_kind"] == "synthetic"
    assert response.json()["independence_verified"] is False
    record = response.json()
    assert len(record["dataset_ids"]) == 2
    verified = client.get(f"/api/projects/{key}/reports/{record['id']}/verify").json()
    assert verified["report_integrity"] and verified["dataset_integrity"]
    assert not verified["scientific_validity_verified"]
    # Reports recorded before partition metadata was introduced still replay.
    import json
    del record["partition_columns_checked"]
    record["sha256"] = api_main.store.digest(record)
    with api_main.store.connection() as db:
        db.execute("UPDATE reports SET body=? WHERE id=?", (json.dumps(record), record["id"]))
    legacy = client.get(f"/api/projects/{key}/reports/{record['id']}/verify")
    assert legacy.status_code == 200, legacy.text
    assert legacy.json()["replay_verified"] is True
    original = payload["validation_csv"]
    payload["validation_csv"] = original.replace("e,5,10", "a,5,10")
    assert client.post(f"/api/projects/{key}/analysis", json=payload).status_code == 422
    payload["validation_csv"] = original
    payload["features"] = ["y"]
    assert client.post(f"/api/projects/{key}/analysis", json=payload).status_code == 422


@pytest.mark.parametrize("damage", ["inner_digest", "lineage", "identity", "outer_digest"])
def test_regression_report_integrity(damage):
    import json
    from ingot_core.artifacts import digest
    client = TestClient(app)
    key = client.post("/api/projects", json={"title":"Evidence","question":"Test"}).json()["id"]
    base = f"/api/projects/{key}"
    response = client.post(base+"/analysis", json={
        "csv_text":"id,x,y\na,1,2\nb,2,4\nc,3,6\n",
        "validation_csv":"id,x,y\nd,4,8\ne,5,10\nf,6,12\n",
        "observation_id":"id","source_kind":"synthetic",
        "variables":[{"name":"x","unit":"1"},{"name":"y","unit":"1","role":"response"}],
        "method":"regression","features":["x"]})
    assert response.status_code == 200, response.text
    record = response.json()
    report_id = record["id"]
    url = base+"/reports/"+report_id+"/verify"
    valid = client.get(url)
    assert valid.status_code == 200, valid.text
    assert valid.json()["artifact_integrity"] is True
    assert valid.json()["scientific_validity_verified"] is False
    if damage == "inner_digest":
        record["report"]["sha256"] = "wrong"
    elif damage == "lineage":
        record["report"]["body"]["inputs"]["training"]["snapshot"] = "wrong"
        record["report"]["sha256"] = digest(record["report"]["body"])
    elif damage == "identity":
        record["id"] = "wrong"
    if damage == "outer_digest":
        record["sha256"] = "wrong"
    else:
        record["sha256"] = api_main.store.digest(record)
    with api_main.store.connection() as db:
        db.execute("UPDATE reports SET body=? WHERE id=?", (json.dumps(record), report_id))
    assert client.get(url).status_code == 409


@pytest.mark.parametrize("damage", ["lineage", "method", "version", "contract", "result", "environment"])
@pytest.mark.parametrize("method", ["profile", "multivariate", "hypotheses", "regression"])
def test_baseline_report_lineage(method, damage):
    import json
    from ingot_core.artifacts import digest
    client = TestClient(app)
    key = client.post("/api/projects", json={"title":"Lineage","question":"Test"}).json()["id"]
    base = f"/api/projects/{key}"
    def rows(prefix):
        return "id,x,z,y\n" + "".join(
            f"{prefix}{i},{i},{i%3},{2*i+3*(i%3)}\n" for i in range(1,13))
    payload = {"csv_text":rows("a"), "observation_id":"id", "source_kind":"synthetic",
               "variables":[{"name":"x","unit":"1"},{"name":"z","unit":"1"},
                            {"name":"y","unit":"1","role":"response"}]}
    if method == "profile":
        response = client.post(base+"/profile", json=payload)
    else:
        response = client.post(base+"/analysis", json={**payload,
            "validation_csv":rows("b"), "method":method, "features":["x"] if method == "regression" else ["x","z"]})
    assert response.status_code == 200, response.text
    record = response.json()
    url = base+"/reports/"+record["id"]+"/verify"
    valid = client.get(url)
    assert valid.status_code == 200, valid.text
    assert valid.json()["report_integrity"]
    assert valid.json()["replay_verified"] is True
    if damage in ("result", "environment"):
        body = record["report"] if method == "profile" else record["report"]["body"]
        if damage == "environment":
            body["environment"]["python"] = "different"
        elif method == "profile":
            body["summaries"] = {}
        else:
            body["result"] = {}
        if method != "profile":
            record["report"]["sha256"] = digest(body)
    elif method == "profile":
        field = {"lineage":"snapshot_id", "method":"method",
                 "version":"report_schema", "contract":"schema_sha256"}[damage]
        record["report"][field] = "wrong"
    else:
        artifact = record["report"]
        inputs = artifact["body"]["inputs"]
        if damage == "lineage":
            if method == "multivariate":
                inputs["train_snapshot"] = "wrong"
            else:
                inputs["training" if method == "regression" else "exploration"]["snapshot"] = "wrong"
        else:
            field = {"method":"identifier", "version":"version", "contract":"output_schema"}[damage]
            artifact["body"]["capability"][field] = "wrong"
        artifact["sha256"] = digest(artifact["body"])
    record["sha256"] = api_main.store.digest(record)
    with api_main.store.connection() as db:
        db.execute("UPDATE reports SET body=? WHERE id=?", (json.dumps(record), record["id"]))
    checked = client.get(url)
    if damage == "environment":
        assert checked.status_code == 200, checked.text
        assert checked.json()["replay_verified"] is None
    else:
        assert checked.status_code == 409


def partition_payload(batch="held-out", sample_prefix="validation", include_batch=True):
    def rows(prefix, batch_id, start, sample):
        header = "id,batch_id,sample_id,x,y\n" if batch_id is not None else "id,sample_id,x,y\n"
        return header + "".join(
            f"{prefix}{i}," + (f"{batch_id}," if batch_id is not None else "") + f"{sample}{i-start},{i},{2*i}\n"
            for i in range(start, start + 4)
        )
    return {
        "csv_text": rows("a", "train", 1, "sample"),
        "validation_csv": rows("b", batch if include_batch else None, 5, sample_prefix),
        "observation_id": "id",
        "source_kind": "synthetic",
        "variables": [{"name": "x", "unit": "1"}, {"name": "y", "unit": "1", "role": "response"}],
        "method": "regression",
        "features": ["x"],
    }


@pytest.mark.parametrize(("payload", "error"), [
    (partition_payload(batch="train"), "batch_id"),
    (partition_payload(sample_prefix="sample"), "sample_id"),
    (partition_payload(batch=""), "Missing partition identifiers"),
    (partition_payload(include_batch=False), "same partition identifier columns"),
    (partition_payload(), None),
])
def test_workbench_partition_checks(payload, error):
    client = TestClient(app)
    key = client.post("/api/projects", json={"title": "Partition", "question": "Held-out batches"}).json()["id"]
    base = f"/api/projects/{key}"
    response = client.post(base + "/analysis", json=payload)
    if error:
        assert response.status_code == 422, response.text
        assert error in response.json()["detail"]
        assert client.get(base + "/datasets").json() == []
    else:
        assert response.status_code == 200, response.text
        record = response.json()
        assert record["partition_columns_checked"] == ["batch_id", "sample_id"]
        assert record["independence_verified"] is False
        verified = client.get(f"{base}/reports/{record['id']}/verify")
        assert verified.status_code == 200, verified.text
        assert verified.json()["replay_verified"] is True

    train = client.post(base + "/datasets", json={**payload, "name": "Training"}).json()
    validation = client.post(base + "/datasets", json={
        **payload, "name": "Validation", "csv_text": payload["validation_csv"],
    }).json()
    task = client.post(base + "/research-tasks", json={
        "training_id": train["id"], "validation_id": validation["id"], "features": ["x"],
    })
    assert task.status_code == (422 if error else 200), task.text


def test_analysis_rolls_back_when_second_dataset_is_corrupt():
    client = TestClient(app)
    key = client.post("/api/projects", json={"title": "Atomic input", "question": "Retry"}).json()["id"]
    base = f"/api/projects/{key}"
    payload = partition_payload()
    validation = client.post(base + "/datasets", json={
        **payload, "name": "Validation", "csv_text": payload["validation_csv"],
    }).json()
    with api_main.store.connection() as db:
        db.execute("UPDATE datasets SET body='{}' WHERE id=?", (validation["id"],))

    assert client.post(base + "/analysis", json=payload).status_code == 409
    assert [item[0] for item in api_main.store.dataset_records(key)] == [validation["id"]]
    assert client.get(base + "/reports").json() == []
    assert client.get(base).json()["status"] == "created"


def test_dataset_preflight_rejects_leakage_without_publishing_and_allows_retry():
    client = TestClient(app)
    key = client.post("/api/projects", json={"title": "Preflight", "question": "Compare held-out batches"}).json()["id"]
    base = f"/api/projects/{key}"
    payload = partition_payload(batch="train")

    def save_dataset(name, csv):
        response = client.post(base + "/datasets", json={**payload, "name": name, "csv_text": csv})
        assert response.status_code == 201, response.text
        return response.json()["id"]

    training = save_dataset("Training", payload["csv_text"])
    overlapping = save_dataset("Overlapping", payload["validation_csv"])
    check = base + "/dataset-analysis/check"
    run = base + "/dataset-analysis"
    request = {"training_id": training, "validation_id": overlapping, "method": "regression", "features": ["x"]}

    rejected = client.post(check, json=request)
    assert rejected.status_code == 422
    assert rejected.json() == {"code": "partition_overlap", "detail": "Partition leakage: batch_id",
                               "context": {"column": "batch_id"}}
    assert client.post(run, json=request).json() == rejected.json()
    assert client.get(base + "/reports").json() == []

    request["validation_id"] = save_dataset("Held-out", partition_payload()["validation_csv"])
    passed = client.post(check, json=request)
    assert passed.status_code == 200, passed.text
    assert passed.json()["partition_columns_checked"] == ["batch_id", "sample_id"]
    assert client.get(base + "/reports").json() == []

    result = client.post(run, json=request)
    assert result.status_code == 200, result.text
    report = result.json()
    verification = client.get(f"{base}/reports/{report['id']}/verify")
    assert verification.status_code == 200, verification.text
    assert verification.json()["replay_verified"] is True


def test_dataset_import_inspection_reports_numeric_issues_without_saving():
    client = TestClient(app)
    key = client.post("/api/projects", json={"title": "Inspect", "question": "Check input"}).json()["id"]
    base = f"/api/projects/{key}/datasets"
    payload = {**partition_payload(), "name": "Quality", "csv_text": "id,x,y\na,invalid,10\nb,2,\n"}
    response = client.post(base + "/inspect", json=payload)
    assert response.status_code == 200, response.text
    assert response.json() == {
        "row_count": 2, "issue_count": 2,
        "issues": [
            {"record": 1, "variable": "x", "code": "invalid_numeric"},
            {"record": 2, "variable": "y", "code": "missing"},
        ],
    }
    assert client.get(base).json() == []
    assert client.post(base, json=payload).status_code == 201


def test_legacy_replay_checks_batch_overlap_without_column_metadata():
    from apps.api.services.evidence import replay_baseline
    from apps.api.services.tables import PartitionError

    data = partition_payload(batch="train")
    record = {"method": "regression", "parameters": {"features": ["x"]}}
    with pytest.raises(PartitionError, match="batch_id"):
        replay_baseline(record, [data, {**data, "csv_text": data["validation_csv"]}])
