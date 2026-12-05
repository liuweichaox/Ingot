import pytest
from apps.api.repositories.storage import Store
import apps.api.routers.workbench as api_main
from fastapi.testclient import TestClient
from apps.api.main import app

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
