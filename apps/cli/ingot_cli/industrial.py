"""Local industrial research CLI; no physical execution."""
import argparse
import csv
from dataclasses import asdict
from pathlib import Path

from ingot_core.artifacts import canonical_json
from ingot_data.table import read_schema
from ingot_industrial import campaign
from ingot_industrial.atomic import publish
from ingot_industrial.constraints import ConstraintSet, LinearLimit, Parameter
from ingot_industrial.continuous import freeze_protocol, incorporate, renew_holdout, screen_frozen, start
from ingot_industrial.dataset import load_csv
from ingot_industrial.evidence import store, verify_round
from ingot_industrial.experiment import propose, review
from ingot_industrial.persistence import load, save
from ingot_industrial import multivariate_experiment
from ingot_industrial.multivariate_protocol import MultivariateProtocol
from ingot_industrial.multivariate_screening import MultivariateScreening
from ingot_industrial.protocol import ResearchProtocol
from ingot_industrial.replay import discover_history, replay_history, replay_round
from ingot_industrial.splitting import split_batches
from ingot_industrial.sources import archive_csv, reconstruct
from ingot_industrial.workflow import Target, screen

from .feedback import read


def _report(state, spec, schema=None, procedure=None, *, freeze=False):
    if state.status != "ready":
        raise ValueError("Research state not ready")
    constraints = ConstraintSet(
        tuple(Parameter(**p) for p in spec["parameters"]),
        spec["budget"] if freeze or state.protocol_sha256 else min(spec["budget"], state.budget - state.spent),
        tuple(LinearLimit(r["name"], tuple(r["coefficients"]), r["upper"])
              for r in spec.get("limits", [])),
        spec.get("fixed_cost", 0.0),
    )
    targets = tuple(Target(**t) for t in spec["targets"])
    if "axes" in spec:
        if "axis" in spec or schema is None or procedure is None:
            raise ValueError("Multivariate screening requires axes, schema and protocol")
        protocol = MultivariateProtocol(constraints, targets, tuple(tuple(a) for a in spec["axes"]),
                                        schema.digest, procedure)
        return protocol if freeze else screen_frozen(state, protocol)
    axis = tuple(spec["axis"])
    if freeze or state.protocol_sha256:
        if schema is None or procedure is None:
            raise ValueError("Frozen screening requires schema and protocol")
        protocol = ResearchProtocol(constraints, targets, axis, schema.digest, procedure)
        if freeze:
            return protocol
        return screen_frozen(state, protocol)
    return screen(state.dataset, state.split, constraints, targets, axis)


def _write(path, value):
    publish(path, canonical_json(value) + b"\n")


def main(argv, *, prog="ingot industrial", actions=None):
    parser = argparse.ArgumentParser(prog=prog)
    sub = parser.add_subparsers(dest="action", required=True)

    def command(name, paths):
        p = sub.add_parser(name)
        for key in paths:
            p.add_argument("--" + key, type=Path, required=True)
        return p

    p = command("init", ("input", "output"))
    p.add_argument("--evidence-dir", type=Path)
    p.add_argument("--column", action="append", required=True)
    p.add_argument("--budget", type=float, required=True)
    p.add_argument("--max-rounds", type=int, required=True)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--test-fraction", type=float, default=0.25)
    p.add_argument("--source-kind", choices=("synthetic", "measured_attestation"), required=True)
    p = command("freeze", ("state", "spec", "schema", "output"))
    p.add_argument("--evidence-dir", type=Path)
    p.add_argument("--protocol", required=True)
    p = command("screen", ("state", "spec", "output"))
    p.add_argument("--schema", type=Path)
    p.add_argument("--protocol")
    for name, paths in (
        ("propose", ("state", "spec", "schema", "output")),
        ("feedback", ("state", "spec", "schema", "approval", "measurements", "output")),
    ):
        p = command(name, paths)
        p.add_argument("--index", type=int, required=True)
        p.add_argument("--protocol", required=True)
        if name == "feedback":
            p.add_argument("--evidence-dir", type=Path)
            for key in ("reviewer", "source", "batch-id", "sample-id"):
                p.add_argument("--" + key, required=True)
    p = command("review", ("proposal", "output"))
    p.add_argument("--reviewer", required=True)
    p.add_argument("--decision", choices=("accepted_for_manual_reviewed_work", "rejected"), required=True)
    p.add_argument("--rationale", required=True)
    p = command("renew", ("state", "input", "output"))
    p.add_argument("--evidence-dir", type=Path)
    p.add_argument("--source-kind", choices=("synthetic", "measured_attestation"), required=True)
    command("status", ("state",))
    p = command("verify", ("evidence-dir",))
    p.add_argument("--manifest", required=True)
    p = command("replay", ("evidence-dir",))
    p.add_argument("--manifest", required=True)
    p = command("replay-history", ("evidence-dir", "state"))
    p.add_argument("--manifest", action="append")
    p.add_argument("--initial-source")
    p.add_argument("--require-sources", action="store_true")
    command("campaign-init", ("campaign-dir", "state"))
    command("campaign-head", ("campaign-dir", "output"))
    p = command("campaign-commit", ("campaign-dir",))
    p.add_argument("--expected", required=True)
    p.add_argument("--manifest", required=True)
    p = command("verify-source", ("evidence-dir",))
    p.add_argument("--manifest", required=True)
    if actions is not None:
        # Restrict the public command group without changing existing handlers.
        for name in tuple(sub.choices):
            if name not in actions:
                del sub.choices[name]
    args = parser.parse_args(argv)
    try:
        if args.action == "verify-source":
            dataset = reconstruct(args.evidence_dir, args.manifest)
            print(canonical_json({"dataset": asdict(dataset.ref), "rows": len(dataset.records),
                                  "columns": dataset.columns, "source_verified": True}).decode())
        elif args.action == "campaign-init":
            campaign.initialize(args.campaign_dir, load(args.state))
        elif args.action == "campaign-head":
            save(campaign.head(args.campaign_dir), args.output)
        elif args.action == "campaign-commit":
            updated = campaign.commit(args.campaign_dir, args.expected, args.manifest)
            print(canonical_json({"sha256": updated.sha256, "status": updated.status}).decode())
        elif args.action == "init":
            if args.evidence_dir is not None:
                dataset, manifest = archive_csv(args.evidence_dir, args.input, tuple(args.column))
                print(canonical_json({"source_manifest": manifest}).decode())
            else:
                dataset = load_csv(args.input, tuple(args.column))
            state = start(dataset, split_batches(dataset, test_fraction=args.test_fraction,
                          seed=args.seed), args.budget, args.max_rounds, args.source_kind)
            save(state, args.output)
        elif args.action == "replay-history":
            final = load(args.state)
            manifests = tuple(args.manifest) if args.manifest else discover_history(args.evidence_dir, final)
            print(canonical_json({**replay_history(args.evidence_dir, manifests, final,
                                                    initial_source=args.initial_source,
                                                    require_sources=args.require_sources),
                                  "manifests": manifests}).decode())
        elif args.action == "replay":
            print(canonical_json(replay_round(args.evidence_dir, args.manifest)).decode())
        elif args.action == "verify":
            print(canonical_json(verify_round(args.evidence_dir, args.manifest)).decode())
        elif args.action == "review":
            proposal = read(args.proposal)
            reviewer = (multivariate_experiment.review if
                        proposal["body"]["capability"]["identifier"] == multivariate_experiment.CAPABILITY.identifier
                        else review)
            _write(args.output, reviewer(proposal, args.reviewer, args.decision, args.rationale))
        else:
            state = load(args.state)
            if args.action == "status":
                print(canonical_json({"status": state.status, "sha256": state.sha256,
                      "spent": state.spent, "remaining_budget": max(0, state.budget-state.spent),
                      "rounds": len(state.rounds), "protocol_sha256": state.protocol_sha256, "dataset": asdict(state.dataset.ref)}).decode())
            elif args.action == "freeze":
                protocol = _report(state, read(args.spec), read_schema(args.schema),
                                   args.protocol, freeze=True)
                frozen = freeze_protocol(state, protocol)
                if args.evidence_dir is not None:
                    store(args.evidence_dir, asdict(protocol))
                    store(args.evidence_dir, asdict(frozen))
                save(frozen, args.output)
            elif args.action == "renew":
                manifest = None
                if args.evidence_dir is not None:
                    fresh, manifest = archive_csv(args.evidence_dir, args.input, state.dataset.columns)
                    print(canonical_json({"source_manifest": manifest}).decode())
                else:
                    fresh = load_csv(args.input, state.dataset.columns)
                save(renew_holdout(state, fresh, args.source_kind, evidence_root=args.evidence_dir, source_manifest=manifest), args.output)
            else:
                schema = read_schema(args.schema) if args.schema else None
                report = _report(state, read(args.spec), schema, args.protocol)
                if args.action == "screen":
                    _write(args.output, {"sha256": report.sha256, "body": asdict(report)})
                elif args.action == "propose":
                    proposal = (multivariate_experiment.propose(state.dataset, report, read_schema(args.schema),
                                                               args.index, args.protocol)
                                if isinstance(report, MultivariateScreening) else
                                propose(report, read_schema(args.schema), args.index, args.protocol))
                    if proposal["body"]["result"]["selected"]["cost"] > state.budget - state.spent:
                        raise ValueError("Candidate exceeds remaining campaign budget")
                    _write(args.output, proposal)
                else:
                    updated = incorporate(state, report, read_schema(args.schema), args.index,
                        args.protocol, read(args.approval), read(args.measurements), args.reviewer,
                        args.source, args.batch_id, args.sample_id, evidence_root=args.evidence_dir)
                    save(updated, args.output)
        return 0
    except (ValueError, OSError, KeyError, TypeError, AttributeError, ArithmeticError, csv.Error) as exc:
        parser.exit(2, f"{prog}: {type(exc).__name__}; operation failed\n")
