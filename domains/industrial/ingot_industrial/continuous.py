"""Append reviewed industrial feedback without contaminating historical holdouts."""
from dataclasses import asdict, dataclass, replace
import math
from pathlib import Path
from typing import overload

from ingot_core import DatasetRef
from ingot_core.artifacts import digest
from ingot_data.table import Schema

from .dataset import Experiment, IndustrialDataset
from .evidence import store
from .environment import fingerprint
from .experiment import collect, compare, propose
from .protocol import ResearchProtocol
from .multivariate_protocol import MultivariateProtocol
from .multivariate_screening import MultivariateScreening
from . import multivariate_experiment
from .splitting import BatchSplit, validate_split
from .sources import reconstruct
from .workflow import ScreeningReport


@dataclass(frozen=True, slots=True)
class RoundRecord:
    proposal: str
    feedback: str
    batch_id: str
    sample_id: str
    status: str
    cost: float
    absolute_error: float | None


@dataclass(frozen=True, slots=True)
class ResearchState:
    dataset: IndustrialDataset
    split: BatchSplit
    budget: float
    max_rounds: int
    source_kind: str
    rounds: tuple[RoundRecord, ...] = ()
    spent: float = 0.0
    status: str = "ready"
    retired_holdouts: tuple[BatchSplit, ...] = ()
    protocol_sha256: str | None = None

    @property
    def sha256(self) -> str:
        return digest(asdict(self))


def start(dataset: IndustrialDataset, split: BatchSplit, budget: float,
          max_rounds: int, source_kind: str) -> ResearchState:
    validate_split(dataset, split)
    if not math.isfinite(budget) or budget <= 0 or type(max_rounds) is not int or not 1 <= max_rounds <= 100:
        raise ValueError("Invalid campaign limits")
    if source_kind not in ("synthetic", "measured_attestation"):
        raise ValueError("Explicit source kind required")
    return ResearchState(dataset, split, budget, max_rounds, source_kind)



def freeze_protocol(state: ResearchState, protocol: ResearchProtocol | MultivariateProtocol) -> ResearchState:
    """Bind settings once, before screening through the frozen API."""
    if state.status != "ready" or state.rounds or state.protocol_sha256 is not None:
        raise ValueError("Protocol can only be frozen once at campaign start")
    return replace(state, protocol_sha256=protocol.sha256)


@overload
def screen_frozen(state: ResearchState, protocol: ResearchProtocol) -> ScreeningReport: ...


@overload
def screen_frozen(state: ResearchState, protocol: MultivariateProtocol) -> MultivariateScreening: ...


def screen_frozen(state: ResearchState, protocol: ResearchProtocol | MultivariateProtocol) -> ScreeningReport | MultivariateScreening:
    if state.status != "ready" or state.protocol_sha256 != protocol.sha256:
        raise ValueError("Frozen protocol mismatch or state not ready")
    return protocol.evaluate(state.dataset, state.split)


def incorporate(
    state: ResearchState, report: ScreeningReport | MultivariateScreening, schema: Schema, index: int,
    protocol: str, approval: dict, measurements: list, reviewer: str, source: str,
    batch_id: str, sample_id: str, *, evidence_root: Path | None = None,
) -> ResearchState:
    """Rebuild proposal and feedback; append completed runs to training only.

    Historical holdout is preserved but repeated inspection makes it unsuitable
    as fresh independent confirmation. A new holdout is required before another round.
    """
    if state.status != "ready":
        raise ValueError("Research state not ready")
    if not report.validation or any(v.split != state.split for v in report.validation):
        raise ValueError("Screening split mismatch")
    multi = isinstance(report, MultivariateScreening)
    declared = (MultivariateProtocol(report.constraints, report.targets, report.axes, schema.digest, protocol)
                if isinstance(report, MultivariateScreening) else
                ResearchProtocol(report.constraints, report.targets, report.axis, schema.digest, protocol))
    if multi and state.protocol_sha256 is None:
        raise ValueError("Multivariate protocol must be frozen")
    if state.protocol_sha256 is not None and declared.sha256 != state.protocol_sha256:
        raise ValueError("Frozen protocol mismatch")
    expected = declared.evaluate(state.dataset, state.split)
    if expected.sha256 != report.sha256:
        raise ValueError("Screening report does not reproduce from current dataset")
    if set(state.dataset.columns) != {v.name for v in schema.variables}:
        raise ValueError("Measurement schema does not cover dataset")
    for row in state.dataset.records:
        for variable in schema.variables:
            value = row.values[state.dataset.columns.index(variable.name)]
            if ((variable.minimum is not None and value < variable.minimum)
                    or (variable.maximum is not None and value > variable.maximum)):
                raise ValueError("Historical measurement violates schema")
    if not batch_id.strip() or not sample_id.strip() or batch_id != batch_id.strip() or sample_id != sample_id.strip():
        raise ValueError("Fresh batch and sample identifiers required")
    if any(r.batch_id == batch_id or r.sample_id == sample_id for r in state.dataset.records) or any(
        r.batch_id == batch_id or r.sample_id == sample_id for r in state.rounds
    ):
        raise ValueError("Batch or sample already used")
    proposal = (multivariate_experiment.propose(state.dataset, report, schema, index, protocol)
                if isinstance(report, MultivariateScreening) else propose(report, schema, index, protocol))
    if any(r.proposal == proposal["sha256"] for r in state.rounds):
        raise ValueError("Proposal already recorded")
    if proposal["body"]["result"]["selected"]["cost"] > state.budget - state.spent:
        raise ValueError("Estimated cost exceeds remaining campaign budget")
    collector = multivariate_experiment.collect if multi else collect
    comparator = multivariate_experiment.compare if multi else compare
    feedback = collector(proposal, approval, measurements, schema, reviewer, source, state.source_kind)
    comparison = comparator(proposal, feedback)
    result = feedback["body"]["result"]
    record = result["records"][0]
    spent = math.fsum((state.spent, result["actual_cost"]))
    if not math.isfinite(spent):
        raise ValueError("Nonfinite cumulative spend")
    entry = RoundRecord(proposal["sha256"], feedback["sha256"], batch_id, sample_id,
                        record["status"], result["actual_cost"], comparison["absolute_error"])
    dataset, split = state.dataset, state.split
    if record["status"] == "completed":
        values = {**record["point"], proposal["body"]["result"]["response"]: record["response"]}
        if set(values) != set(dataset.columns):
            raise ValueError("Feedback must cover all measurement columns")
        observation = Experiment(record["observation_id"], batch_id, sample_id,
                                 tuple(values[c] for c in dataset.columns))
        ref = DatasetRef(digest({"parent": asdict(dataset.ref), "feedback": feedback["sha256"],
                                 "observation": asdict(observation)}), "industrial-append/1")
        dataset = IndustrialDataset(ref, dataset.columns, (*dataset.records, observation))
        split = BatchSplit(ref, (*split.train_ids, observation.experiment_id), split.test_ids, split.seed)
        validate_split(dataset, split)
    rounds = (*state.rounds, entry)
    status = ("budget_overrun" if spent > state.budget or result["budget_exceeded"] else
              "measurement_failed" if record["status"] == "failed" else
              "round_limit" if len(rounds) >= state.max_rounds else
              "budget_exhausted" if spent >= state.budget else "requires_fresh_holdout")
    updated = ResearchState(dataset, split, state.budget, state.max_rounds, state.source_kind,
                            rounds, spent, status, state.retired_holdouts, state.protocol_sha256)
    if evidence_root is not None:
        for artifact in (proposal, approval, feedback):
            store(evidence_root, artifact["body"])
        store(evidence_root, asdict(report))
        store(evidence_root, asdict(state))
        store(evidence_root, asdict(updated))
        if state.protocol_sha256 is not None:
            store(evidence_root, asdict(declared))
        store(evidence_root, {
            "schema": "industrial-round-evidence/1",
            "environment": store(evidence_root, fingerprint()),
            "before": state.sha256, "after": updated.sha256,
            "proposal": proposal["sha256"], "review": approval["sha256"],
            "feedback": feedback["sha256"], "screening": report.sha256,
            "measurement_schema": store(evidence_root, asdict(schema)),
            "measurements": store(evidence_root, {"records": measurements}),
            "candidate_index": index, "procedure": protocol,
            "reviewer": reviewer, "source": source,
            "batch_id": batch_id, "sample_id": sample_id,
            "protocol": state.protocol_sha256,
        })
    return updated


def renew_holdout(state: ResearchState, fresh: IndustrialDataset, source_kind: str, *,
                  evidence_root: Path | None = None, source_manifest: str | None = None) -> ResearchState:
    """Enroll a new holdout; retire the old one into historical training.

    Freshness and source kind are caller attestations, not proof of independence.
    """
    if source_manifest is not None:
        if evidence_root is None or reconstruct(evidence_root, source_manifest) != fresh:
            raise ValueError("Renewal raw source mismatch")
    if state.status != "requires_fresh_holdout":
        raise ValueError("State does not permit holdout renewal")
    if source_kind != state.source_kind or fresh.columns != state.dataset.columns:
        raise ValueError("Source kind or measurement columns mismatch")
    if fresh.ref == state.dataset.ref:
        raise ValueError("Dataset reference already used")
    for field in ("experiment_id", "batch_id", "sample_id"):
        existing = {getattr(r, field) for r in state.dataset.records}
        if field != "experiment_id":
            existing.update(getattr(r, field) for r in state.rounds)
        if existing.intersection(getattr(r, field) for r in fresh.records):
            raise ValueError(f"Holdout identity overlap: {field}")
    for batch in {r.batch_id for r in fresh.records}:
        if len({r.sample_id for r in fresh.records if r.batch_id == batch}) < 2:
            raise ValueError("Each fresh batch needs at least two samples")
    ref = DatasetRef(digest({
        "parent": asdict(state.dataset.ref), "holdout": asdict(fresh.ref),
        "records": [asdict(r) for r in fresh.records],
    }), "industrial-renew/1")
    dataset = IndustrialDataset(ref, fresh.columns, (*state.dataset.records, *fresh.records))
    split = BatchSplit(ref, tuple(r.experiment_id for r in state.dataset.records),
                       tuple(r.experiment_id for r in fresh.records), state.split.seed)
    validate_split(dataset, split)
    updated = replace(state, dataset=dataset, split=split, status="ready",
                      retired_holdouts=(*state.retired_holdouts, state.split))
    if evidence_root is not None:
        store(evidence_root, {
            "schema": "industrial-renewal-evidence/1",
            **({"source_manifest": source_manifest} if source_manifest is not None else {}),
            "before": store(evidence_root, asdict(state)),
            "after": store(evidence_root, asdict(updated)),
            "fresh": store(evidence_root, asdict(fresh)),
            "source_kind": source_kind,
        })
    return updated
