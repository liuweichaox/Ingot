import pytest
from apps.api.repositories.storage import Store
import apps.api.routers.workbench as api_main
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
