import pytest
from apps.api.repositories.storage import Store
from apps.api import state as api_main
from fastapi.testclient import TestClient
from apps.api.main import app

def test_experiment_workflow():
    client = TestClient(app)
    key = client.post("/api/projects", json={"title":"Experiment","question":"Response"}).json()["id"]
    base = f"/api/projects/{key}"
    dataset = client.post(base+"/datasets", json={"name":"Fixture","csv_text":"id,x,y\\na,0,0\\nb,1,2\\n".replace("\\n","\n"),
        "observation_id":"id","source_kind":"synthetic","variables":[{"name":"x","unit":"1","minimum":0,"maximum":1},{"name":"y","unit":"1","role":"response"}]}).json()
    spec = {"dataset_id":dataset["id"],"question":"Response","protocol":"fixture/1","levels":{"x":[0,1]},
            "replicates":2,"seed":42,"cost_per_run":1,"budget":4}
    response = client.post(base+"/experiments", json=spec)
    assert response.status_code == 201, response.text
    proposal = response.json()
    result = proposal["report"]["body"]["result"]
    assert result["required_runs"] == 4 and not result["execution_authorized"]
    url = base+"/experiments/"+proposal["id"]
    review = {"reviewer":"fixture","decision":"accepted_for_manual_reviewed_work","rationale":"Synthetic test"}
    approval = client.post(url+"/review", json=review)
    assert approval.status_code == 200, approval.text
    assert client.post(url+"/review", json=review).status_code == 409
    measurements = [{"run_id":r["run_id"],"point":{"x":r["levels"][0]},"status":"completed",
                     "response":2*r["levels"][0],"actual_cost":1,"note":"fixture"} for r in result["runs"]]
    payload = {"review_id":approval.json()["id"],"reviewer":"fixture","source":"fixture",
               "source_kind":"synthetic","measurements":measurements}
    feedback = client.post(url+"/feedback", json=payload)
    assert feedback.status_code == 200, feedback.text
    assert feedback.json()["report"]["body"]["result"]["actual_cost"] == 4
    for evidence in (proposal, approval.json(), feedback.json()):
        checked = client.get(base+"/reports/"+evidence["id"]+"/verify")
        assert checked.status_code == 200, checked.text
        assert checked.json()["replay_verified"] is True
    import json
    from ingot_core.artifacts import digest
    damaged = feedback.json()
    damaged["report"]["body"]["result"]["actual_cost"] = 0
    damaged["report"]["sha256"] = digest(damaged["report"]["body"])
    damaged["sha256"] = api_main.store.digest(damaged)
    with api_main.store.connection() as db:
        db.execute("UPDATE reports SET body=? WHERE id=?", (json.dumps(damaged), damaged["id"]))
    assert client.get(base+"/reports/"+damaged["id"]+"/verify").status_code == 409
    assert client.post(url+"/training-snapshot").status_code == 409
    with api_main.store.connection() as db:
        db.execute("UPDATE reports SET body=? WHERE id=?", (json.dumps(feedback.json()), damaged["id"]))

    assert client.post(url+"/feedback", json=payload).status_code == 409
    snapshot = client.post(url+"/training-snapshot")
    assert snapshot.status_code == 200, snapshot.text
    record = snapshot.json()
    assert record["report"]["added_observations"] == 4
    new_id = record["report"]["training_dataset_id"]
    assert client.get(base+"/datasets/"+new_id).json()["row_count"] == 6
    assert client.get(base+"/datasets/"+dataset["id"]).json()["row_count"] == 2
    assert client.post(url+"/training-snapshot").json()["id"] == record["id"]
    verify_url = base + "/reports/" + record["id"] + "/verify"
    verified = client.get(verify_url)
    assert verified.status_code == 200, verified.text
    assert verified.json()["replay_verified"] is True
    for field, value in (
        ("added_observations", 1),
        ("feedback_id", "missing"),
        ("training_dataset_id", dataset["id"]),
    ):
        altered = {**record, "report": {**record["report"], field: value}}
        altered["sha256"] = api_main.store.digest(altered)
        with api_main.store.connection() as db:
            db.execute("UPDATE reports SET body=? WHERE id=?", (json.dumps(altered), record["id"]))
        assert client.get(verify_url).status_code == 409
        assert client.post(url+"/training-snapshot").status_code == 409
    derived = client.get(base+"/datasets/"+new_id).json()
    substitute = client.post(base+"/datasets", json={
        **derived, "csv_text": derived["csv_text"].replace("a,0,0", "a,0,1"),
    })
    assert substitute.status_code == 201, substitute.text
    substitute_id = substitute.json()["id"]
    assert substitute_id != new_id
    altered = {**record, "dataset_ids": [dataset["id"], substitute_id],
               "report": {**record["report"], "training_dataset_id": substitute_id}}
    altered["sha256"] = api_main.store.digest(altered)
    with api_main.store.connection() as db:
        db.execute("UPDATE reports SET body=? WHERE id=?", (json.dumps(altered), record["id"]))
    assert client.get(verify_url).status_code == 409
    with api_main.store.connection() as db:
        db.execute("UPDATE reports SET body=? WHERE id=?", (json.dumps(record), record["id"]))
    with api_main.store.connection() as db:
        db.execute("UPDATE datasets SET body=? WHERE project_id=? AND id=?",
                   ("{", key, new_id))
    assert client.post(url+"/training-snapshot").status_code == 409
    assert client.get(base+"/datasets/"+new_id).status_code == 409
    assert client.get(base+"/datasets").status_code == 409


def test_active_experiment_workflow():
    client = TestClient(app)
    key = client.post("/api/projects", json={"title":"Active","question":"Information"}).json()["id"]
    base = f"/api/projects/{key}"
    dataset = client.post(base+"/datasets", json={"name":"Fixture","csv_text":"id,x,y\na,0,0\nb,1,2\nc,2,4\nd,3,6\n",
        "observation_id":"id","source_kind":"synthetic","variables":[{"name":"x","unit":"1"},{"name":"y","unit":"1","role":"response"}]}).json()
    spec = {"dataset_id":dataset["id"],"question":"Information","protocol":"fixture/1",
            "candidates":[{"point":{"x":0},"cost":1},{"point":{"x":3},"cost":1}],"budget":1,"max_runs":1}
    response = client.post(base+"/experiments/active", json=spec)
    assert response.status_code == 201, response.text
    proposal = response.json()
    result = proposal["report"]["body"]["result"]
    assert len(result["selected"]) == 1 and result["spent"] == 1
    assert not result["execution_authorized"]
    url = base+"/experiments/"+proposal["id"]
    approval = client.post(url+"/review", json={"reviewer":"fixture","decision":"accepted_for_manual_reviewed_work","rationale":"Test"})
    assert approval.status_code == 200, approval.text
    feedback = client.post(url+"/feedback", json={"review_id":approval.json()["id"],"reviewer":"fixture","source":"fixture","source_kind":"synthetic",
        "measurements":[{"run_id":"run-0001","point":{"x":result["selected"][0]["point"][0]},"status":"completed","response":2,"actual_cost":1,"note":"fixture"}]})
    assert feedback.status_code == 200, feedback.text
    assert client.post(url+"/training-snapshot").status_code == 200
    spec["candidates"][0]["point"]["x"] = 99
    assert client.post(base+"/experiments/active", json=spec).status_code == 422


def test_bayesian_experiment_api():
    client=TestClient(app)
    key=client.post("/api/projects",json={"title":"GP","question":"Response target"}).json()["id"]
    base=f"/api/projects/{key}"
    dataset=client.post(base+"/datasets",json={"name":"Synthetic GP","csv_text":"id,x,y\n"+"".join(f"{i},{x},{-(x-.4)**2}\n" for i,x in enumerate((-1.,-.6,-.2,0.,.8,1.))),
        "observation_id":"id","source_kind":"synthetic","variables":[{"name":"x","unit":"1"},{"name":"y","unit":"1","role":"response"}]}).json()
    payload={"dataset_id":dataset["id"],"question":"Response target","protocol":"Manual review",
        "candidates":[{"point":{"x":.4},"cost":1}],"budget":1}
    proposal=client.post(base+"/experiments/bayesian",json=payload)
    assert proposal.status_code==201,proposal.text
    result=proposal.json()["report"]["body"]["result"]
    assert result["status"]=="requires_review" and not result["execution_authorized"]
    assert result["selected"]["cost"]<=1
    payload["budget"]=0
    assert client.post(base+"/experiments/bayesian",json=payload).json()["report"]["body"]["result"]["status"]=="blocked"
    payload["candidates"][0]["point"]["x"]=99
    assert client.post(base+"/experiments/bayesian",json=payload).status_code==422
