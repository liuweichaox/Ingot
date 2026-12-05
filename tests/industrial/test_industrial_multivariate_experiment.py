from dataclasses import replace
from itertools import product

import pytest

from ingot_core.artifacts import verify
from ingot_data.table import Schema, Variable
from ingot_industrial import BatchSplit, load_csv
from ingot_industrial.constraints import ConstraintSet, Parameter
from ingot_industrial.multivariate_experiment import collect, compare, propose, review
from ingot_industrial.multivariate_screening import screen_multivariate
from ingot_industrial.workflow import Target


def test_reviewed_multivariate_run(tmp_path, monkeypatch):
    path = tmp_path / "data.csv"
    rows = ["experiment_id,batch_id,sample_id,x,z,y"]
    for batch, points in (("a", tuple(product((0, 1), repeat=2))),
                          ("b", ((0, 0), (1, 1)))):
        for i, (x, z) in enumerate(points):
            rows.append(f"{batch}{i},{batch},{batch}s{i},{x},{z},{2*x+3*z}")
    path.write_text("\n".join(rows), encoding="utf-8")
    data = load_csv(path, ("x", "z", "y"))
    split = BatchSplit(data.ref, tuple(f"a{i}" for i in range(4)), ("b0", "b1"), 0)
    constraints = ConstraintSet((Parameter("x", "1", 0, 1, 0, 1),
                                 Parameter("z", "1", 0, 1, 0, 1)), 2)
    report = screen_multivariate(data, split, constraints, (Target("y", "maximize", 1.),),
                                 ((0., 1.), (0., 1.)))
    schema = Schema("id", (Variable("x", "1"), Variable("z", "1"),
                           Variable("y", "1", "response")))
    index = next(i for i, c in enumerate(report.front) if c.point == (1., 1.))
    with pytest.raises(ValueError, match="recomputation"):
        propose(data, replace(report, evaluated=999), schema, index, "synthetic protocol")
    proposal = propose(data, report, schema, index, "synthetic protocol")
    assert verify(proposal)
    assert proposal["body"]["result"]["execution_authorized"] is False
    measurement = {"run_id": "run-0001", "point": {"x": 1., "z": 1.},
                   "status": "completed", "response": 4., "actual_cost": 2., "note": "synthetic"}
    rejected = review(proposal, "reviewer", "rejected", "test")
    with pytest.raises(ValueError):
        collect(proposal, rejected, [measurement], schema, "reviewer", "fixture", "synthetic")
    approval = review(proposal, "reviewer", "accepted_for_manual_reviewed_work", "test")
    with pytest.raises(ValueError):
        collect(proposal, approval, [{**measurement, "point": {"x": 1., "z": 0.}}],
                schema, "reviewer", "fixture", "synthetic")
    feedback = collect(proposal, approval, [measurement], schema, "reviewer", "fixture", "synthetic")
    result = compare(proposal, feedback)
    assert result["absolute_error"] == pytest.approx(1.)
    assert result["externally_verified"] is False
    failed = collect(proposal, approval, [{**measurement, "status": "failed", "response": None}],
                     schema, "reviewer", "fixture", "synthetic")
    assert compare(proposal, failed)["absolute_error"] is None

    from ingot_industrial.continuous import freeze_protocol, incorporate, renew_holdout, screen_frozen, start
    from ingot_industrial.multivariate_protocol import MultivariateProtocol
    from ingot_industrial.persistence import load, save

    protocol = MultivariateProtocol(constraints, report.targets, report.axes, schema.digest,
                                    "synthetic protocol")
    state = freeze_protocol(start(data, split, 10., 2, "synthetic"), protocol)
    assert screen_frozen(state, protocol).sha256 == report.sha256
    root = tmp_path / "evidence"
    from ingot_industrial.sources import archive_csv
    _, initial_source = archive_csv(root, path, data.columns)
    updated = incorporate(state, report, schema, index, protocol.procedure, approval,
                          [measurement], "reviewer", "fixture", "c", "cs0", evidence_root=root)
    assert updated.status == "requires_fresh_holdout"
    assert updated.spent == 2.
    assert updated.split.test_ids == split.test_ids
    assert len(updated.split.train_ids) == 5
    checkpoint = tmp_path / "checkpoint.json"
    save(updated, checkpoint)
    assert load(checkpoint) == updated
    path.write_text("experiment_id,batch_id,sample_id,x,z,y\nd0,d,ds0,0,0,0\nd1,d,ds1,1,1,5", encoding="utf-8")
    fresh, fresh_source = archive_csv(root, path, data.columns)
    renewed = renew_holdout(updated, fresh, "synthetic", evidence_root=root, source_manifest=fresh_source)
    assert renewed.status == "ready"
    assert renewed.protocol_sha256 == protocol.sha256
    assert renewed.split.test_ids == ("d0", "d1")

    from ingot_industrial.replay import discover_history, replay_history, replay_round
    second = screen_frozen(renewed, protocol)
    assert not second.blockers
    idx = next(i for i, c in enumerate(second.front) if c.point == (1., 1.))
    proposal2 = propose(renewed.dataset, second, schema, idx, protocol.procedure)
    approval2 = review(proposal2, "reviewer", "accepted_for_manual_reviewed_work", "test")
    final = incorporate(renewed, second, schema, idx, protocol.procedure, approval2,
                        [measurement], "reviewer", "fixture", "e", "es0", evidence_root=root)
    assert final.status == "round_limit"
    assert final.spent == 4
    assert len(final.retired_holdouts) == 1
    assert final.source_kind == "synthetic"
    history = discover_history(root, final)
    assert len(history) == 3
    assert replay_round(root, history[0])["environment_matched"]
    with monkeypatch.context() as patch:
        patch.setenv("OMP_NUM_THREADS", "999999")
        with pytest.raises(ValueError, match="Numerical environment mismatch"):
            replay_round(root, history[0])
    assert replay_history(root, history, final)["rounds"] == 2
    assert replay_history(root, history, final, initial_source=initial_source,
                          require_sources=True)["all_csv_sources_verified"]
    with pytest.raises(ValueError, match="Initial raw source"):
        replay_history(root, history, final, require_sources=True)
    with pytest.raises(ValueError, match="Initial raw source mismatch"):
        replay_history(root, history, final, initial_source=fresh_source)
    raw_path = root / "sources" / (fresh.ref.sha256 + ".csv")
    raw = raw_path.read_bytes()
    raw_path.write_bytes(raw + b"\\n")
    with pytest.raises(ValueError, match="Raw source integrity"):
        replay_history(root, history, final)
    raw_path.write_bytes(raw)
    with pytest.raises(ValueError):
        replay_history(root, history[1:], final)
    from concurrent.futures import ThreadPoolExecutor
    from shutil import copytree
    from ingot_industrial.campaign import initialize, commit, head

    journal = tmp_path / "journal"
    initialize(journal, state)
    copytree(root, journal / "evidence", dirs_exist_ok=True)
    assert head(journal) == state

    def attempt(_):
        try:
            return commit(journal, state.sha256, history[0])
        except (ValueError, FileExistsError):
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(attempt, range(2)))
    assert results.count(updated) == 1
    assert results.count(None) == 1
    assert head(journal) == updated
    with pytest.raises(ValueError, match="Stale"):
        commit(journal, state.sha256, history[0])
    assert commit(journal, updated.sha256, history[1]) == renewed
    assert commit(journal, renewed.sha256, history[2]) == final
    assert head(journal) == final

    evidence = root / (final.rounds[-1].feedback + ".json")
    evidence.write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError):
        replay_round(root, history[-1])
