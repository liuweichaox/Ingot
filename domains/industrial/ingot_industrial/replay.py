"""Recompute archived rounds without writing evidence or executing experiments."""
from pathlib import Path

from ingot_core import DatasetRef
from ingot_data.table import Schema, Variable

from .constraints import ConstraintSet, LinearLimit, Parameter
from .continuous import incorporate, renew_holdout, ResearchState
from .dataset import Experiment, IndustrialDataset
from .evidence import load, verify_round
from .environment import fingerprint
from ingot_core.artifacts import digest
from .experiment import propose
from . import multivariate_experiment
from .multivariate_screening import screen_multivariate
from .persistence import restore_state
from .workflow import Target, screen
from .sources import reconstruct


def replay_round(root: Path, checksum: str) -> dict:
    verified = verify_round(root, checksum)
    m = load(root, checksum)
    if "environment" in m and digest(fingerprint()) != m["environment"]:
        raise ValueError("Numerical environment mismatch")
    state = restore_state(load(root, m["before"]))
    archived = load(root, m["screening"])
    c = archived["constraints"]
    constraints = ConstraintSet(
        tuple(Parameter(**p) for p in c["parameters"]), c["budget"],
        tuple(LinearLimit(r["name"], tuple(r["coefficients"]), r["upper"])
              for r in c["limits"]), c["fixed_cost"],
    )
    schema_raw = load(root, m["measurement_schema"])
    schema = Schema(schema_raw["observation_id"],
                    tuple(Variable(**v) for v in schema_raw["variables"]),
                    schema_raw["version"])
    targets = tuple(Target(**t) for t in archived["targets"])
    if archived.get("schema") == "industrial-multivariate-screening/1":
        report = screen_multivariate(state.dataset, state.split, constraints, targets,
                                     tuple(tuple(a) for a in archived["axes"]))
        proposal = multivariate_experiment.propose(state.dataset, report, schema,
                                                   m["candidate_index"], m["procedure"])
    else:
        report = screen(state.dataset, state.split, constraints, targets, tuple(archived["axis"]))
        proposal = propose(report, schema, m["candidate_index"], m["procedure"])
    if report.sha256 != m["screening"]:
        raise ValueError("Screening replay mismatch")
    if proposal["sha256"] != m["proposal"]:
        raise ValueError("Proposal replay mismatch")
    approval = {"sha256": m["review"], "body": load(root, m["review"])}
    updated = incorporate(state, report, schema, m["candidate_index"], m["procedure"],
                          approval, load(root, m["measurements"])["records"],
                          m["reviewer"], m["source"], m["batch_id"], m["sample_id"])
    if updated.sha256 != m["after"] or updated.rounds[-1].feedback != m["feedback"]:
        raise ValueError("State or feedback replay mismatch")
    return {**verified, "replayed": True, "environment_matched": "environment" in m}


def replay_history(root: Path, manifests: tuple[str, ...], final: ResearchState, *, initial_source: str | None = None, require_sources: bool = False) -> dict:
    """Replay an explicitly ordered history from its first archived state."""
    if not manifests or len(manifests) > 200 or len(set(manifests)) != len(manifests):
        raise ValueError("Invalid history length or duplicate manifest")
    if require_sources and initial_source is None:
        raise ValueError("Initial raw source required")
    sources_verified = 0
    previous = None
    rounds = 0
    renewals = 0
    for checksum in manifests:
        m = load(root, checksum)
        before = restore_state(load(root, m["before"]))
        if previous is None:
            if before.rounds or before.retired_holdouts or before.status != "ready":
                raise ValueError("History must begin before the first round")
            if initial_source is not None:
                if reconstruct(root, initial_source) != before.dataset:
                    raise ValueError("Initial raw source mismatch")
                sources_verified += 1
        elif previous != before.sha256:
            raise ValueError("History discontinuity")
        if m["schema"] == "industrial-round-evidence/1":
            replay_round(root, checksum)
            rounds += 1
        elif m["schema"] == "industrial-renewal-evidence/1":
            d = load(root, m["fresh"])
            fresh = IndustrialDataset(
                DatasetRef(**d["ref"]), tuple(d["columns"]),
                tuple(Experiment(r["experiment_id"], r["batch_id"], r["sample_id"],
                                 tuple(r["values"])) for r in d["records"]),
            )
            if "source_manifest" in m:
                if reconstruct(root, m["source_manifest"]) != fresh:
                    raise ValueError("Renewal raw source mismatch")
                sources_verified += 1
            elif require_sources:
                raise ValueError("Renewal raw source required")
            updated = renew_holdout(before, fresh, m["source_kind"])
            if updated.sha256 != m["after"]:
                raise ValueError("Renewal replay mismatch")
            renewals += 1
        else:
            raise ValueError("Unknown history event")
        previous = restore_state(load(root, m["after"])).sha256
    if previous != final.sha256 or rounds != len(final.rounds) or renewals != len(final.retired_holdouts):
        raise ValueError("History does not match final checkpoint")
    return {"after": previous, "rounds": rounds, "renewals": renewals,
            "replayed": True, "externally_verified": False,
            "raw_sources_verified": sources_verified,
            "all_csv_sources_verified": sources_verified == renewals + 1}


def discover_history(root: Path, final: ResearchState) -> tuple[str, ...]:
    """Find a unique predecessor chain; reject ambiguity rather than guess."""
    by_after: dict[str, list[tuple[str, str]]] = {}
    for count, path in enumerate(root.glob("*.json"), 1):
        if count > 10000:
            raise ValueError("Archive scan limit exceeded")
        body = load(root, path.stem)
        if body.get("schema") in ("industrial-round-evidence/1", "industrial-renewal-evidence/1"):
            by_after.setdefault(body["after"], []).append((path.stem, body["before"]))
    cursor = final.sha256
    history: list[str] = []
    seen = set()
    expected = len(final.rounds) + len(final.retired_holdouts)
    if not 1 <= expected <= 200:
        raise ValueError("Invalid history length")
    for _ in range(expected):
        candidates = by_after.get(cursor, [])
        if len(candidates) != 1 or cursor in seen:
            raise ValueError("Missing or ambiguous history predecessor")
        seen.add(cursor)
        checksum, cursor = candidates[0]
        history.append(checksum)
    if by_after.get(cursor):
        raise ValueError("Unexpected earlier history")
    return tuple(reversed(history))
