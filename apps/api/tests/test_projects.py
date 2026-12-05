import pytest
from apps.api.repositories.storage import Store
import apps.api.routers.workbench as api_main
from fastapi.testclient import TestClient
from apps.api.main import app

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
