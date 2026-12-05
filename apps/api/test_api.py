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


@pytest.fixture(autouse=True)
def isolated_store(tmp_path, monkeypatch):
    monkeypatch.setattr(api_main, "store", Store(tmp_path / "research.sqlite3"))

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


def test_research_task_checkpoints():
    client = TestClient(app)
    key = client.post("/api/projects", json={"title":"Task","question":"Association"}).json()["id"]
    base = f"/api/projects/{key}"
    def dataset(prefix):
        return client.post(base+"/datasets", json={"name":prefix,"csv_text":"id,x,y\n"+"".join(f"{prefix}{i},{i},{2*i}\n" for i in range(1,9)),
            "observation_id":"id","source_kind":"synthetic","variables":[{"name":"x","unit":"1"},{"name":"y","unit":"1","role":"response"}]}).json()["id"]
    payload = {"training_id":dataset("a"),"validation_id":dataset("b"),"features":["x"]}
    first = client.post(base+"/research-tasks", json=payload)
    assert first.status_code == 200, first.text
    assert first.json()["status"] == "completed", first.text
    decision=first.json()["results"]["decision"]["body"]["result"]
    assert decision["stop"] and not decision["causal_claim"] and not decision["experiment_authorized"]
    assert decision["evidence_sha256"]==first.json()["results"]["discovery"]["body"]["result"]["sha256"]
    assert client.post(base+"/research-tasks", json=payload).json() == first.json()
    tasks = client.get(base+"/research-tasks").json()
    assert len(tasks) == 1 and len(tasks[0]["attempts"]) == 4
    other = client.post("/api/projects", json={"title":"Other","question":"Isolation"}).json()["id"]
    assert client.get(f"/api/projects/{other}/research-tasks").json() == []


def test_project_knowledge():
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


def test_assistant_consent_and_scope(monkeypatch):
    from apps.api.services import assistant
    from ingot_intelligence import ReplayModel
    monkeypatch.setenv("INGOT_MODEL_ENDPOINT","https://example.invalid/v1/chat/completions")
    monkeypatch.setenv("INGOT_MODEL_NAME","fixture")
    monkeypatch.setenv("INGOT_MODEL_API_KEY","secret-fixture")
    monkeypatch.setattr(assistant,"model",lambda:ReplayModel('{"action":"discover","features":["x"],"rationale":"Test association"}'))
    client=TestClient(app)
    key=client.post("/api/projects",json={"title":"AI","question":"Association"}).json()["id"]
    base=f"/api/projects/{key}"
    dataset=client.post(base+"/datasets",json={"name":"Fixture","csv_text":"id,x,y\na,1,2\nb,2,4\n",
        "observation_id":"id","source_kind":"synthetic","variables":[{"name":"x","unit":"1"},{"name":"y","unit":"1","role":"response"}]}).json()
    assert "secret-fixture" not in client.get("/api/settings").text
    payload={"dataset_id":dataset["id"],"question":"Association"}
    assert client.post(base+"/assistant/suggest",json=payload).status_code==422
    payload["consent"]=True
    result=client.post(base+"/assistant/suggest",json=payload)
    assert result.status_code==200,result.text
    assert not result.json()["scientific_evidence"]
    assert not result.json()["report"]["authorization"]["execution_authorized"]
    monkeypatch.setattr(assistant,"model",lambda:ReplayModel('{"action":"discover","features":["y"],"rationale":"Invalid"}'))
    assert client.post(base+"/assistant/suggest",json=payload).status_code==502


def test_approved_assistant_execution(monkeypatch):
    from apps.api.services import assistant
    from ingot_intelligence import ReplayModel
    monkeypatch.setenv("INGOT_MODEL_ENDPOINT","https://example.invalid/v1/chat/completions")
    monkeypatch.setenv("INGOT_MODEL_NAME","fixture")
    monkeypatch.setenv("INGOT_MODEL_API_KEY","fixture")
    monkeypatch.setattr(assistant,"model",lambda:ReplayModel('{"action":"discover","features":["x"],"rationale":"Test"}'))
    client=TestClient(app)
    key=client.post("/api/projects",json={"title":"AI workflow","question":"Association"}).json()["id"]
    base=f"/api/projects/{key}"
    def dataset(prefix):
        return client.post(base+"/datasets",json={"name":prefix,"csv_text":"id,x,y\n"+"".join(f"{prefix}{i},{i},{2*i}\n" for i in range(1,9)),
            "observation_id":"id","source_kind":"synthetic","variables":[{"name":"x","unit":"1"},{"name":"y","unit":"1","role":"response"}]}).json()["id"]
    train,validation=dataset("a"),dataset("b")
    suggestion=client.post(base+"/assistant/suggest",json={"dataset_id":train,"question":"Association","consent":True}).json()
    url=base+"/assistant/"+suggestion["id"]
    assert client.post(url+"/execute").status_code==409
    review={"reviewer":"local","rationale":"Review scope","decision":"accepted","validation_id":validation}
    assert client.post(url+"/review",json=review).status_code==200
    assert client.post(url+"/review",json=review).status_code==409
    execution=client.post(url+"/execute")
    assert execution.status_code==202,execution.text
    jobs=client.get(base+"/research-jobs").json()
    assert jobs[0]["id"]==execution.json()["job_id"]
    assert jobs[0]["state"]=="completed",jobs
    record_id=jobs[0]["result"]["execution_record_id"]
    assert client.post(url+"/execute").status_code==202
    assert client.get(base+"/research-jobs").json()[0]["result"]["execution_record_id"]==record_id


def test_durable_queue(tmp_path):
    from apps.api.repositories.jobs import enqueue,list_jobs,cancel,work_one
    from apps.api.repositories.storage import Store
    queue=Store(tmp_path/"queue.sqlite3")
    queue.create({"id":"a"})
    queue.create({"id":"b"})
    first=enqueue(queue,"a",{"x":1})
    assert enqueue(queue,"a",{"x":1})==first
    second=enqueue(queue,"a",{"x":2})
    assert not cancel(queue,"b",second)
    assert cancel(queue,"a",second)
    assert work_one(queue,lambda key,inputs:{"status":"completed","value":inputs["x"]})
    assert not work_one(queue,lambda key,inputs:None)
    records=list_jobs(Store(queue.path),"a")
    assert [r["state"] for r in records]==["cancelled","completed"]
    assert records[1]["result"]["value"]==1
    assert list_jobs(queue,"b")==[]


def test_abandoned_queue_claim(tmp_path):
    from apps.api.repositories.jobs import enqueue,list_jobs,interrupt,work_one
    from apps.api.repositories.storage import Store
    queue=Store(tmp_path/"recovery.sqlite3")
    queue.create({"id":"a"})
    queue.create({"id":"b"})
    first=enqueue(queue,"a",{"x":1})
    second=enqueue(queue,"b",{"x":2})
    with queue.connection() as db:
        db.execute("UPDATE research_jobs SET state='running' WHERE id=?",(first,))
    assert not work_one(queue,lambda key,inputs:{"status":"completed"})
    assert not interrupt(queue,"b",first)
    assert interrupt(queue,"a",first)
    assert not interrupt(queue,"a",first)
    assert work_one(queue,lambda key,inputs:{"status":"completed"})
    assert list_jobs(queue,"a")[0]["state"]=="interrupted"
    assert list_jobs(queue,"b")[0]["id"]==second
    assert list_jobs(queue,"b")[0]["state"]=="completed"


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
