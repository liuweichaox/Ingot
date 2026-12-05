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
