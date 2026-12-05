import pytest
from apps.api.repositories.storage import Store
from apps.api import state as api_main
from fastapi.testclient import TestClient
from apps.api.main import app


def test_delete_and_restore_project_evidence():
    client = TestClient(app)
    project = client.post("/api/projects", json={"title": "Reversible", "question": "Keep evidence"}).json()
    other = client.post("/api/projects", json={"title": "Other", "question": "Stay visible"}).json()
    base = f"/api/projects/{project['id']}"
    report = client.post(base + "/profile", json={
        "csv_text": "id,x,y\na,1,2\nb,2,4\n",
        "observation_id": "id",
        "source_kind": "synthetic",
        "variables": [{"name": "x", "unit": "1"}, {"name": "y", "unit": "1", "role": "response"}],
    })
    assert report.status_code == 200, report.text
    report_id = report.json()["id"]
    assert client.delete(base).status_code == 200
    assert client.delete(base).status_code == 200
    assert [item["id"] for item in client.get("/api/projects").json()] == [other["id"]]
    assert [item["id"] for item in client.get("/api/projects/deleted").json()] == [project["id"]]
    assert client.get(base).status_code == 404
    assert client.get(base + "/datasets").status_code == 404
    assert client.get(f"{base}/reports/{report_id}/verify").status_code == 404
    assert client.post(base + "/restore").status_code == 200
    assert client.get("/api/projects/deleted").json() == []
    assert client.get(base).json()["status"] == "profiled"
    assert client.get(f"{base}/reports/{report_id}/verify").json()["replay_verified"] is True


def test_delete_project_with_active_job_is_rejected():
    from apps.api.repositories import jobs

    client = TestClient(app)
    key = client.post("/api/projects", json={"title": "Queued", "question": "Wait for completion"}).json()["id"]
    job = jobs.enqueue(api_main.store, key, {})
    base = f"/api/projects/{key}"
    blocked = client.delete(base)
    assert blocked.status_code == 409
    assert blocked.json()["code"] == "project_has_active_jobs"
    assert client.get(base).status_code == 200
    assert jobs.cancel(api_main.store, key, job)
    assert client.delete(base).status_code == 200
    with pytest.raises(ValueError, match="项目已删除"):
        jobs.enqueue(api_main.store, key, {})

def test_project_profile():
    client = TestClient(app)
    p = client.post("/api/projects", json={"title":"Synthetic test","question":"Explore response"})
    assert p.status_code == 201
    key = p.json()["id"]
    request = {"csv_text":"id,x,y\na,1,2\nb,2,4\nc,3,6\nd,4,8\n","observation_id":"id","source_kind":"synthetic","variables":[{"name":"x","unit":"1"},{"name":"y","unit":"1","role":"response"}]}
    response = client.post(f"/api/projects/{key}/profile", json=request)
    assert response.status_code == 200, response.text
    report = response.json()["report"]
    assert report["row_count"] == 4
    assert report["quality"]["x"]["usable"] == 4
    assert response.json()["source_kind"] == "synthetic"
    assert client.post("/api/projects/missing/profile",json=request).status_code == 404
    request["csv_text"] = "id,x,y\na,1,2\na,2,4\n"
    assert client.post(f"/api/projects/{key}/profile",json=request).status_code == 422


@pytest.mark.parametrize("sign", [1, -1])
def test_profile_replays_with_large_finite_readings(sign):
    client = TestClient(app)
    project = client.post("/api/projects", json={"title": "Finite readings", "question": "Profile sensor data"})
    base = f"/api/projects/{project.json()['id']}"
    payload = {
        "csv_text": f"id,x,y\na,1,{sign * 1.5e308}\nb,2,{sign * 1.7e308}\n",
        "observation_id": "id",
        "source_kind": "synthetic",
        "variables": [{"name": "x", "unit": "1"}, {"name": "y", "unit": "Pa", "role": "response"}],
    }

    response = client.post(base + "/profile", json=payload)
    assert response.status_code == 200, response.text
    record = response.json()
    assert record["report"]["summaries"]["y"]["median"] == sign * 1.6e308
    verification = client.get(f"{base}/reports/{record['id']}/verify")
    assert verification.status_code == 200, verification.text
    assert verification.json()["replay_verified"] is True


def test_persistent_project(tmp_path, monkeypatch):
    client = TestClient(app)
    key = client.post("/api/projects", json={"title":"Persistent","question":"Test"}).json()["id"]
    monkeypatch.setattr(api_main, "store", Store(tmp_path / "research.sqlite3"))
    assert client.get(f"/api/projects/{key}").json()["title"] == "Persistent"
    assert client.get(f"/api/projects/{key}/reports").json() == []
    assert client.get(f"/api/projects/{key}/reports/missing").status_code == 404


def test_dataset_storage():
    client = TestClient(app)
    key = client.post("/api/projects", json={"title":"Dataset","question":"Quality"}).json()["id"]
    other = client.post("/api/projects", json={"title":"Other","question":"Isolation"}).json()["id"]
    payload = {"name":"Fixture","csv_text":"id,x,y\na,1,2\nb,2,4\nc,3,6\nd,4,8\n",
               "observation_id":"id","source_kind":"synthetic",
               "variables":[{"name":"x","unit":"1"},{"name":"y","unit":"1","role":"response"}]}
    url = f"/api/projects/{key}/datasets"
    response = client.post(url, json=payload)
    assert response.status_code == 201, response.text
    dataset = response.json()
    assert dataset["row_count"] == 4 and "csv_text" not in dataset
    assert client.post(url, json=payload).json()["id"] == dataset["id"]
    assert len(client.get(url).json()) == 1
    detail = url + "/" + dataset["id"]
    assert client.get(detail).json()["csv_text"] == payload["csv_text"]
    assert client.get(f"/api/projects/{other}/datasets/{dataset['id']}").status_code == 404
    assert client.post(detail + "/profile").status_code == 200


@pytest.mark.parametrize("field,value", [
    ("row_count", 99), ("row_count", True), ("row_count", None),
    ("id", "wrong"), ("raw_sha256", "wrong"), ("snapshot_id", "wrong"),
    ("schema_sha256", "wrong"), ("source_kind", "unknown"),
    ("source_kind", "user_supplied"), ("csv_text", "id,x,y\\na,1,9\\n"),
    ("csv_text", None), ("variables", []),
])
def test_corrupt_dataset_rejected(field, value):
    import json
    client = TestClient(app)
    key = client.post("/api/projects", json={"title":"Integrity","question":"Test"}).json()["id"]
    base = f"/api/projects/{key}"
    response = client.post(base+"/datasets", json={
        "name":"Fixture", "csv_text":"id,x,y\na,1,2\nb,2,4\nc,3,6\n",
        "observation_id":"id", "source_kind":"synthetic",
        "variables":[{"name":"x","unit":"1"},{"name":"y","unit":"1","role":"response"}]})
    assert response.status_code == 201, response.text
    dataset_id = response.json()["id"]
    url = base+"/datasets/"+dataset_id
    assert client.get(url).status_code == 200
    report = client.post(url+"/profile")
    assert report.status_code == 200, report.text
    verify_url = base+"/reports/"+report.json()["id"]+"/verify"
    assert client.get(verify_url).json()["dataset_integrity"]
    with api_main.store.connection() as db:
        body = api_main.store.dataset(key, dataset_id)
        body[field] = value
        db.execute("UPDATE datasets SET body=? WHERE project_id=? AND id=?",
                   (json.dumps(body), key, dataset_id))
    assert client.get(url).status_code == 409
    assert client.get(base+"/datasets").status_code == 409
    assert client.post(base+"/datasets", json={
        "name":"Fixture", "csv_text":"id,x,y\na,1,2\nb,2,4\nc,3,6\n",
        "observation_id":"id", "source_kind":"synthetic",
        "variables":[{"name":"x","unit":"1"},{"name":"y","unit":"1","role":"response"}]}).status_code == 409
    assert client.post(url+"/profile").status_code == 409
    assert client.get(verify_url).status_code == 409
    assert len(client.get(base+"/reports").json()) == 1



def test_project_contract_is_independent_of_requested_language():
    client = TestClient(app)
    created = client.post("/api/projects", json={"title": "材料疲劳", "question": "Original question"})
    path = f"/api/projects/{created.json()['id']}"
    english = {"Accept-Language": "en"}
    chinese = {"Accept-Language": "zh-CN"}

    assert client.get(path, headers=english).json() == client.get(path, headers=chinese).json() == created.json()
    missing = client.get("/api/projects/missing", headers=english)
    assert missing.status_code == 404
    assert missing.json() == client.get("/api/projects/missing", headers=chinese).json()
    assert missing.json() == {"code": "project_not_found", "detail": "Project not found"}

    invalid = client.post("/api/projects", json={}, headers=chinese)
    assert invalid.status_code == 422
    assert invalid.json()["code"] == "invalid_request"
    assert {issue["loc"][-1] for issue in invalid.json()["detail"]} == {"title", "question"}
