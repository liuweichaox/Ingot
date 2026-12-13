import json
import sqlite3

import pytest
from fastapi.testclient import TestClient

from apps.api import state
from apps.api.main import app
from apps.api.services import example

client = TestClient(app)


def test_example_runs_real_analysis_and_replays():
    created = client.post("/api/projects/example?locale=zh-CN")
    assert created.status_code == 201, created.text
    project = created.json()
    assert "合成" in project["title"]
    base = "/api/projects/" + project["id"]
    datasets = client.get(base + "/datasets").json()
    assert len(datasets) == 2
    assert all(d["source_kind"] == "synthetic" and d["row_count"] == 24 for d in datasets)
    reports = client.get(base + "/reports").json()
    assert [r["method"] for r in reports] == ["multivariate", "hypotheses", "profile", "profile"]
    for report in reports:
        assert report["source_kind"] == "synthetic"
        checks = client.get(f"{base}/reports/{report['id']}/verify").json()
        assert checks["sha256"] == report["sha256"]
        assert checks["replay_verified"] is True
        assert checks["scientific_validity_verified"] is False
    model = reports[0]
    assert model["partition_columns_checked"] == ["sample_id"]
    assert model["independence_verified"] is False
    validation = model["report"]["body"]["result"]["validation"]
    assert validation["rmse"] < validation["training_mean_baseline_rmse"]
    assert validation["outside_training_range"] == 5
    train, validation = model["dataset_ids"]
    rerun = client.post(base + "/dataset-analysis", json={
        "training_id": train, "validation_id": validation, "method": "multivariate",
        "features": ["temperature_c", "pressure_kpa"],
    })
    assert rerun.json()["report"] == model["report"]
    other = client.post("/api/projects/example").json()
    assert other["id"] != project["id"]
    assert client.get(f"/api/projects/{other['id']}/reports/{model['id']}").status_code == 404
    assert len(client.get(base + "/reports").json()) == 5


def test_example_missing_input_leaves_no_project(tmp_path, monkeypatch):
    monkeypatch.setattr(example, "FIXTURES", tmp_path)
    assert client.post("/api/projects/example").json()["code"] == "example_unavailable"
    assert state.store.list_projects() == []


def test_example_rolls_back_partial_write():
    with state.store.connection() as db:
        db.execute("""CREATE TRIGGER fail_second BEFORE INSERT ON reports
                      WHEN (SELECT count(*) FROM reports) = 1
                      BEGIN SELECT RAISE(ABORT, 'write failure'); END""")
    with pytest.raises(sqlite3.IntegrityError, match="write failure"):
        client.post("/api/projects/example")
    with state.store.connection() as db:
        for table in ("projects", "datasets", "reports"):
            assert db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 0


@pytest.mark.parametrize("claim", ["independence_verified", "observation_overlap_checked"])
def test_replay_rejects_false_partition_claims(claim):
    project = client.post("/api/projects/example").json()
    key = project["id"]
    report = state.store.reports(key)[0]
    report[claim] = not report[claim]
    report["sha256"] = state.store.digest(report)
    with state.store.connection() as db:
        db.execute("UPDATE reports SET body=? WHERE id=?", (json.dumps(report), report["id"]))
    response = client.get(f"/api/projects/{key}/reports/{report['id']}/verify")
    assert response.status_code == 409
