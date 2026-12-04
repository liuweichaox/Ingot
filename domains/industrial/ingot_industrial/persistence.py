"""Versioned local research checkpoints; hashes detect corruption, not forgery."""
from dataclasses import asdict
import json
import math
from pathlib import Path

from ingot_core import DatasetRef
from ingot_core.artifacts import canonical_json, digest

from .continuous import ResearchState, RoundRecord, start
from .dataset import Experiment, IndustrialDataset
from .splitting import BatchSplit, validate_split

MAX_BYTES = 20_000_000


def _split(raw: dict) -> BatchSplit:
    return BatchSplit(DatasetRef(**raw["ref"]), tuple(raw["train_ids"]),
                      tuple(raw["test_ids"]), raw["seed"])


def _validate(state: ResearchState) -> None:
    start(state.dataset, state.split, state.budget, state.max_rounds, state.source_kind)
    if state.protocol_sha256 is not None:
        DatasetRef(state.protocol_sha256)
    if len(state.rounds) > state.max_rounds or len({r.proposal for r in state.rounds}) != len(state.rounds):
        raise ValueError("Invalid round history")
    if len({r.feedback for r in state.rounds}) != len(state.rounds):
        raise ValueError("Duplicate feedback")
    for r in state.rounds:
        DatasetRef(r.proposal)
        DatasetRef(r.feedback)
        if (not r.batch_id.strip() or not r.sample_id.strip()
                or not math.isfinite(r.cost) or r.cost < 0
                or r.status not in ("completed", "failed")
                or (r.status == "failed") != (r.absolute_error is None)
                or (r.absolute_error is not None and
                    (not math.isfinite(r.absolute_error) or r.absolute_error < 0))):
            raise ValueError("Invalid round record")
    if not math.isfinite(state.spent) or not math.isclose(
        state.spent, math.fsum(r.cost for r in state.rounds), rel_tol=1e-12, abs_tol=0
    ):
        raise ValueError("Invalid cumulative cost")
    if state.status not in ("ready", "requires_fresh_holdout", "budget_overrun",
                            "measurement_failed", "round_limit", "budget_exhausted"):
        raise ValueError("Invalid research status")
    if state.status in ("ready", "requires_fresh_holdout") and (
        state.spent >= state.budget or len(state.rounds) >= state.max_rounds
        or any(r.status == "failed" for r in state.rounds)
    ):
        raise ValueError("Active state violates stop conditions")
    if state.status == "round_limit" and len(state.rounds) != state.max_rounds:
        raise ValueError("Round limit status inconsistent")
    if state.status == "budget_exhausted" and state.spent != state.budget:
        raise ValueError("Budget exhaustion status inconsistent")
    if state.status == "measurement_failed" and (
        not state.rounds or state.rounds[-1].status != "failed"
    ):
        raise ValueError("Failure status inconsistent")
    if state.status == "ready" and len(state.retired_holdouts) != len(state.rounds):
        raise ValueError("Ready state requires fresh holdout")
    if state.status == "requires_fresh_holdout" and (
        len(state.rounds) != len(state.retired_holdouts) + 1
    ):
        raise ValueError("Holdout renewal status inconsistent")
    if len(state.retired_holdouts) > len(state.rounds):
        raise ValueError("Invalid holdout history")
    seen: set[str] = set()
    for split in state.retired_holdouts:
        ids = set(split.test_ids)
        if not ids or ids & seen or not ids <= set(state.split.train_ids):
            raise ValueError("Invalid retired holdout membership")
        seen.update(ids)
    validate_split(state.dataset, state.split)


def save(state: ResearchState, path: Path) -> str:
    """Create a new checkpoint; never overwrite an existing file."""
    _validate(state)
    body = {"schema": "industrial-checkpoint/2", "state": asdict(state)}
    checksum = digest(body)
    raw = canonical_json({"sha256": checksum, "body": body})
    if len(raw) > MAX_BYTES:
        raise ValueError("Checkpoint too large")
    with path.open("xb") as stream:
        stream.write(raw)
    return checksum


def _unique(pairs: list) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def load(path: Path) -> ResearchState:
    """Restore a checkpoint after integrity and structural checks."""
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Checkpoint too large")
    try:
        artifact = json.loads(raw, object_pairs_hook=_unique)
        body = artifact["body"]
        if (set(artifact) != {"body", "sha256"} or digest(body) != artifact["sha256"]
                or body["schema"] not in ("industrial-checkpoint/1", "industrial-checkpoint/2")):
            raise ValueError("Invalid checkpoint integrity or schema")
        s = body["state"]
        if body["schema"] == "industrial-checkpoint/1":
            if "protocol_sha256" in s:
                raise ValueError("Unexpected legacy protocol field")
            s = {**s, "protocol_sha256": None}
        return restore_state(s)
    except (KeyError, TypeError, AttributeError, ArithmeticError) as exc:
        raise ValueError("Malformed checkpoint") from exc


def restore_state(s: dict) -> ResearchState:
    """Restore a state body already retrieved from verified evidence."""
    d = s["dataset"]
    dataset = IndustrialDataset(
        DatasetRef(**d["ref"]), tuple(d["columns"]),
        tuple(Experiment(r["experiment_id"], r["batch_id"], r["sample_id"],
                         tuple(r["values"])) for r in d["records"]),
    )
    state = ResearchState(
        dataset, _split(s["split"]), s["budget"], s["max_rounds"], s["source_kind"],
        tuple(RoundRecord(**r) for r in s["rounds"]), s["spent"], s["status"],
        tuple(_split(r) for r in s["retired_holdouts"]), s["protocol_sha256"],
    )
    if digest(asdict(state)) != digest(s):
        raise ValueError("Unexpected checkpoint fields")
    _validate(state)
    return state
