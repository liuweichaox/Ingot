from dataclasses import replace
import pytest
from ingot_core.artifacts import canonical_json

from ingot_data.table import Schema, Variable
from ingot_industrial import BatchSplit, load_csv
from ingot_industrial.constraints import ConstraintSet, Parameter
from ingot_industrial.continuous import freeze_protocol, incorporate, renew_holdout, screen_frozen, start
from ingot_industrial.evidence import load as load_evidence, verify_round
from ingot_industrial.experiment import propose
from ingot_industrial.persistence import load, save
from ingot_industrial.protocol import ResearchProtocol
from ingot_industrial.replay import discover_history, replay_history, replay_round
from ingot_industrial.workflow import Target, screen
from ingot_industrial.experiment import review


def test_append_preserves_holdout(tmp_path):
    path = tmp_path / "data.csv"
    rows = ["experiment_id,batch_id,sample_id,x,y"]
    for batch in ("a", "b"):
        for i in range(4):
            rows.append(f"{batch}{i},{batch},{batch}s{i},{i},{2*i}")
    path.write_text("\n".join(rows), encoding="utf-8")
    data = load_csv(path, ("x", "y"))
    split = BatchSplit(data.ref, tuple(f"a{i}" for i in range(4)),
                       tuple(f"b{i}" for i in range(4)), 0)
    constraints = ConstraintSet((Parameter("x", "1", 0, 3, 0, 1),), 3)
    report = screen(data, split, constraints, (Target("y", "maximize", 1),), (0., 3.))
    schema = Schema("id", (Variable("x", "1"), Variable("y", "1", "response")))
    proposal = propose(report, schema, 1, "protocol")
    approval = review(proposal, "r", "accepted_for_manual_reviewed_work", "test")
    state = start(data, split, 10, 2, "synthetic")
    measurement = {"run_id": "run-0001", "point": {"x": 3.}, "status": "completed",
                   "response": 5., "actual_cost": 3., "note": "synthetic"}
    def update(s, m, batch="c"):
        return incorporate(s, report, schema, 1, "protocol", approval,
                           [m], "r", "test", batch, "new-sample", evidence_root=tmp_path / "evidence")
    forged = replace(report, blockers=("fabricated",))
    with pytest.raises(ValueError, match="does not reproduce"):
        incorporate(state, forged, schema, 1, "protocol", approval,
                    [measurement], "r", "test", "c", "new-sample")
    bounded = Schema("id", (Variable("x", "1", maximum=2),
                           Variable("y", "1", "response")))
    with pytest.raises(ValueError, match="Historical measurement"):
        incorporate(state, report, bounded, 1, "protocol", approval,
                    [measurement], "r", "test", "c", "new-sample")
    frozen = ResearchProtocol(constraints, report.targets, report.axis, schema.digest, "protocol")
    state = freeze_protocol(state, frozen)
    assert screen_frozen(state, frozen) == report
    changed = replace(frozen, targets=(Target("y", "maximize", 2),))
    with pytest.raises(ValueError, match="Frozen protocol mismatch"):
        screen_frozen(state, changed)
    with pytest.raises(ValueError, match="Frozen protocol mismatch"):
        incorporate(state, changed.evaluate(data, split), schema, 1, "protocol", approval,
                    [measurement], "r", "test", "c", "new-sample")
    with pytest.raises(ValueError):
        freeze_protocol(state, changed)
    updated = update(state, measurement)
    assert updated.status == "requires_fresh_holdout"
    assert updated.dataset.ref != data.ref
    assert updated.split.test_ids == split.test_ids
    assert len(updated.split.train_ids) == 5
    assert updated.spent == 3
    assert updated.rounds[0].absolute_error == 1
    archive = tmp_path / "evidence"
    assert load_evidence(archive, proposal["sha256"])["result"]["selected"]["point"] == [3.0]
    assert canonical_json(load_evidence(archive, approval["sha256"])) == canonical_json(approval["body"])
    feedback_hash = updated.rounds[0].feedback
    assert load_evidence(archive, feedback_hash)["result"]["records"][0]["response"] == 5
    assert load_evidence(archive, frozen.sha256)["procedure"] == "protocol"
    assert load_evidence(archive, updated.sha256)["spent"] == 3
    manifests = [p.stem for p in archive.glob("*.json")
                 if load_evidence(archive, p.stem).get("schema") == "industrial-round-evidence/1"]
    assert len(manifests) == 1
    verified = verify_round(archive, manifests[0])
    assert verified["after"] == updated.sha256
    assert verified["integrity_verified"] and not verified["replayed"]
    replayed = replay_round(archive, manifests[0])
    assert replayed["replayed"] and replayed["after"] == updated.sha256
    assert not replayed["externally_verified"]
    evidence_path = archive / (feedback_hash + ".json")
    original = evidence_path.read_bytes()
    evidence_path.write_bytes(b"{}")
    with pytest.raises(ValueError):
        load_evidence(archive, feedback_hash)
    with pytest.raises(ValueError):
        verify_round(archive, manifests[0])
    with pytest.raises(ValueError):
        replay_round(archive, manifests[0])
    evidence_path.write_bytes(original)
    with pytest.raises(ValueError):
        update(updated, measurement)
    with pytest.raises(ValueError):
        update(state, measurement, "b")
    failed = update(state, {**measurement, "status": "failed", "response": None})
    assert failed.dataset == data
    assert failed.status == "measurement_failed"
    assert failed.spent == 3

    fresh_path = tmp_path / "fresh.csv"
    fresh_path.write_text(
        "experiment_id,batch_id,sample_id,x,y\nd1,d,ds1,0,0\nd2,d,ds2,2,4\n",
        encoding="utf-8",
    )
    fresh = load_csv(fresh_path, ("x", "y"))
    with pytest.raises(ValueError):
        renew_holdout(updated, data, "synthetic")
    with pytest.raises(ValueError):
        renew_holdout(updated, fresh, "measured_attestation")
    resumed = renew_holdout(updated, fresh, "synthetic", evidence_root=archive)
    assert resumed.status == "ready"
    assert resumed.split.test_ids == ("d1", "d2")
    assert set(split.test_ids) <= set(resumed.split.train_ids)
    assert resumed.retired_holdouts == (updated.split,)
    assert resumed.spent == 3
    assert resumed.protocol_sha256 == frozen.sha256
    second = screen(resumed.dataset, resumed.split, constraints,
                    (Target("y", "maximize", 1),), (0., 3.))
    assert not second.blockers
    second_proposal = propose(second, schema, 1, "protocol")
    second_approval = review(second_proposal, "r", "accepted_for_manual_reviewed_work", "test")
    final = incorporate(resumed, second, schema, 1, "protocol", second_approval,
                        [measurement], "r", "test", "e", "es1", evidence_root=archive)
    by_after = {}
    for path in archive.glob("*.json"):
        body = load_evidence(archive, path.stem)
        if body.get("schema") in ("industrial-round-evidence/1", "industrial-renewal-evidence/1"):
            by_after[body["after"]] = path.stem
    history = tuple(by_after[s.sha256] for s in (updated, resumed, final))
    assert discover_history(archive, final) == history
    result = replay_history(archive, history, final)
    from ingot_industrial.evidence import store
    duplicate = {**load_evidence(archive, history[-1]), "extra": "ambiguous"}
    duplicate_hash = store(archive, duplicate)
    with pytest.raises(ValueError, match="ambiguous"):
        discover_history(archive, final)
    (archive / (duplicate_hash + ".json")).unlink()
    missing = archive / (history[1] + ".json")
    saved = missing.read_bytes()
    missing.unlink()
    with pytest.raises(ValueError, match="Missing"):
        discover_history(archive, final)
    missing.write_bytes(saved)
    assert result["replayed"] and result["rounds"] == 2 and result["renewals"] == 1
    with pytest.raises(ValueError):
        replay_history(archive, (history[0], history[2]), final)
    with pytest.raises(ValueError):
        replay_history(archive, history[:-1], final)
    assert final.spent == 6
    assert len(final.rounds) == 2
    assert final.retired_holdouts == resumed.retired_holdouts
    assert final.status == "round_limit"

    for status in ("ready", "requires_fresh_holdout", "budget_exhausted", "measurement_failed"):
        with pytest.raises(ValueError):
            save(replace(final, status=status), tmp_path / f"{status}.json")
    checkpoint = tmp_path / "checkpoint.json"
    save(final, checkpoint)
    restored = load(checkpoint)
    assert restored == final
    assert restored.protocol_sha256 == frozen.sha256
    assert restored.sha256 == final.sha256
    with pytest.raises(FileExistsError):
        save(final, checkpoint)
    checkpoint.write_bytes(checkpoint.read_bytes().replace(b'"spent":6.0', b'"spent":0.0'))
    with pytest.raises(ValueError):
        load(checkpoint)


def test_legacy_checkpoint(tmp_path):
    from dataclasses import asdict
    from ingot_core.artifacts import canonical_json, digest

    path = tmp_path / "legacy.csv"
    path.write_text("experiment_id,batch_id,sample_id,x,y\na,a,sa,0,0\nb,b,sb,1,2\n",
                    encoding="utf-8")
    data = load_csv(path, ("x", "y"))
    state = start(data, BatchSplit(data.ref, ("a",), ("b",), 0), 10, 2, "synthetic")
    raw = asdict(state)
    del raw["protocol_sha256"]
    body = {"schema": "industrial-checkpoint/1", "state": raw}
    legacy = tmp_path / "legacy.json"
    legacy.write_bytes(canonical_json({"body": body, "sha256": digest(body)}))
    assert load(legacy) == state
    migrated = tmp_path / "migrated.json"
    save(load(legacy), migrated)
    assert load(migrated) == state
