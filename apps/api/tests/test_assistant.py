from fastapi.testclient import TestClient
from apps.api.main import app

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


def test_model_settings_and_explicit_probe(monkeypatch):
    from apps.api.services import assistant
    from ingot_intelligence import ReplayModel

    client = TestClient(app)
    for name in assistant.MODEL_SETTINGS:
        monkeypatch.delenv(name, raising=False)
    missing = client.get("/api/settings").json()
    assert missing["status"] == "missing" and not any(missing["fields"].values())
    assert client.post("/api/settings/model/test").status_code == 409

    monkeypatch.setenv("INGOT_MODEL_NAME", "fixture")
    monkeypatch.setenv("INGOT_MODEL_API_KEY", "secret-fixture")
    monkeypatch.setenv("INGOT_MODEL_ENDPOINT", "http://example.invalid/private-endpoint")
    invalid = client.get("/api/settings")
    assert invalid.json()["status"] == "invalid"
    assert "secret-fixture" not in invalid.text and "private-endpoint" not in invalid.text
    assert client.post("/api/settings/model/test").status_code == 409

    calls = []
    class ProbeModel(ReplayModel):
        def propose(self, request):
            calls.append(request)
            return super().propose(request)

    monkeypatch.setenv("INGOT_MODEL_ENDPOINT", "https://example.invalid/private-endpoint")
    monkeypatch.setattr(assistant, "model", lambda: ProbeModel(
        '{"action":"stop","features":[],"rationale":"Synthetic test"}'
    ))
    assert client.get("/api/settings").json()["status"] == "configured"
    assert calls == []
    probe = client.post("/api/settings/model/test")
    assert probe.json() == {"status": "reachable"}
    assert len(calls) == 1 and calls[0].context == {}
    assert calls[0].features == ("test_feature",)

    monkeypatch.setattr(assistant, "model", lambda: ReplayModel("malformed response"))
    failure = client.post("/api/settings/model/test")
    assert failure.status_code == 502
    assert "malformed response" not in failure.text
