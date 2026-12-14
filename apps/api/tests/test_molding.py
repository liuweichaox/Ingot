from fastapi.testclient import TestClient
from apps.api.main import app

client = TestClient(app)
cycle = dict(cycle="C1", product="Lens", revision="A", thickness_mm=3.5, tolerance_mm=.01,
             s1_limit_um=.5, s2_limit_um=.3, glass="G", lot="B", mold="M", machine="E",
             recipe="R1", parameters={"T": "100 degC"}, status="completed",
             trace="time_s,T1\n0,25\n1,26")
sample = dict(cycle="C1", cavity="1", sample="S1")


def save(data):
    return client.post("/api/molding", json=data).status_code


def test_molding():
    assert save(cycle) == 201
    assert save(cycle) == 409
    assert save(sample) == 201
    assert save(dict(sample, sample="S2")) == 409
    assert save(dict(sample, sample="S2", cavity="2")) == 201

    def result():
        return client.get("/api/molding").json()[0]["samples"][0]["screening"]

    def measure(metric, value, device):
        assert save(dict(sample="S1", metric=metric, device=device, method="ref", value=value)) == 201

    measure("thickness_mm", 3.51, "A")
    measure("s1_pv_um", .5, "B")
    assert result() == "pending"
    measure("s2_pv_um", .3, "B")
    assert result() == "within"
    measure("s1_pv_um", .6, "C")
    assert result() == "review"
    row = client.get("/api/molding?include_trace=true").json()[0]
    assert row["trace"] == cycle["trace"]
    assert len(row["samples"][0]["readings"]) == 4
    assert row["samples"][1]["screening"] == "pending"


def test_invalid_and_interrupted():
    for raw in ["time_s,T\n0,nan", "time_s,T\n1,1\n0,2", "time_s,T,T\n1,2,3"]:
        assert save(dict(cycle, trace=raw)) == 422
    assert save(dict(cycle, status="interrupted")) == 201
    assert save(sample) == 409
    assert save(dict(cycle, cycle="C2", thickness_mm=4)) == 409
    assert save(dict(cycle, cycle="C2", parameters={"T": "x"})) == 409


def test_signal_selection():
    assert save(cycle) == 201
    assert client.get("/api/molding/trace?cycle=C1&channel=T1").json() == [[0, 25], [1, 26]]
    assert client.get("/api/molding/trace?cycle=C1&channel=T2").status_code == 404
