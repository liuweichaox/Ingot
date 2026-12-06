import pytest
from apps.api.repositories.storage import Store
from apps.api import state as api_main
from fastapi.testclient import TestClient
from apps.api.main import app

@pytest.mark.parametrize("legacy_schema", [False, True])
def test_project_knowledge(legacy_schema):
    if legacy_schema:
        with api_main.store.connection() as db:
            db.execute(
                """CREATE TABLE knowledge_snapshots (
                    project_id TEXT NOT NULL REFERENCES projects(id),
                    version INTEGER NOT NULL,
                    sha256 TEXT NOT NULL,
                    body TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY(project_id, version)
                )"""
            )
    client=TestClient(app)
    key=client.post("/api/projects",json={"title":"Knowledge","question":"Temperature"}).json()["id"]
    base=f"/api/projects/{key}/knowledge"
    initial=client.get(base).json()
    entry={"expected":initial["snapshot_id"],"title":"Fixture","locator":"fixture:1","version":"1","kind":"synthetic",
           "statement":"Temperature association","scope":"Synthetic model","limitations":"Not real evidence",
           "location":"rows 1–4","relation":"supports","note":"Example","tags":["temperature"]}
    added=client.post(base+"/claims",json=entry)
    assert added.status_code==200,added.text
    snapshot=added.json()
    assert client.post(base+"/claims",json=entry).status_code==409
    assert client.post(base+"/search",json={"query":"temperature"}).json()["matches"]==[]
    review={"expected":snapshot["snapshot_id"],"claim_id":snapshot["claims"][0]["id"],"reviewer":"local","decision":"accepted","rationale":"Scope reviewed"}
    accepted=client.post(base+"/reviews",json=review)
    assert accepted.status_code==200,accepted.text
    hit=client.post(base+"/search",json={"query":"temperature"}).json()["matches"][0]
    assert hit["synthetic_only"] and not hit["external_verification"]
    review.update(expected=accepted.json()["snapshot_id"],decision="withdrawn")
    assert client.post(base+"/reviews",json=review).status_code==200
    assert client.post(base+"/search",json={"query":"temperature"}).json()["matches"]==[]
