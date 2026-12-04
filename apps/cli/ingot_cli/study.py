"""Compose all eight subsystems into a bounded, checkpointed association study.

Offline replay only: the proposal is frozen before any empirical evidence is evaluated.
"""
import argparse
import csv
import json
import platform
import sqlite3
from pathlib import Path
from hashlib import sha256
import numpy as np
from ingot_core.artifacts import Capability,envelope,digest
from ingot_core.registry import Registry
from ingot_runtime.execution import Runner,Plan,Task
from ingot_data.table import read_schema,load_table
from ingot_knowledge.storage import read_snapshot
from ingot_knowledge import retrieve
from ingot_intelligence import Session,ReplayModel
from ingot_scientist.planning import authorize
from ingot_scientist.policy import decide
from ingot_compute.inference import CAPABILITY as DISCOVERY,estimate
from ingot_discovery.hypotheses import Hypothesis,assess_interval,combine
from ingot_scientist.discovery import discover

KNOWLEDGE=Capability("ingot.knowledge.retrieve","1","knowledge-query/1","knowledge-matches/1",("Local review attestations only",))
PLANNING=Capability("ingot.intelligence.proposal","1","research-question/1","proposal/1",("Proposal not evidence",))
EVALUATION=Capability("ingot.scientist.evaluate_study","1","approved-scope/1","study-evidence/1",("One frozen family; no repeated holdout selection",))
DECISION=Capability("ingot.scientist.decision","1","study-evidence/1","study-decision/1",("No automatic physical experiment",))

def main(argv):
    p=argparse.ArgumentParser(prog="ingot study")
    for key in ("explore","validate","schema","knowledge","replay","checkpoint","output"):
        p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--question",required=True)
    p.add_argument("--threshold",type=float,required=True)
    p.add_argument("--feature",action="append",required=True)
    p.add_argument("--max-attempts",type=int,default=5)
    p.add_argument("--approve-association-study",action="store_true",
                   help="Preauthorize only the specified nonphysical local association study")
    args=p.parse_args(argv)
    runner=None
    try:
        if not args.approve_association_study:
            raise ValueError("Explicit association-study approval required")
        if not 0<args.threshold<1 or not args.question.strip() or len(args.question)>2000:
            raise ValueError("Invalid research question or threshold")
        paths=[args.explore,args.validate,args.schema,args.knowledge,args.replay,args.checkpoint,args.output]
        if len({x.resolve() for x in paths})!=len(paths) or args.output.exists():
            raise ValueError("Distinct paths and new output required")
        schema=read_schema(args.schema)
        allowed=tuple(args.feature)
        if len(allowed)!=len(set(allowed)) or not set(allowed)<={v.name for v in schema.variables if v.role=="feature"}:
            raise ValueError("Invalid approved feature scope")
        if args.replay.stat().st_size>16384:
            raise ValueError("Replay proposal too large")
        raw=args.replay.read_bytes()
        snapshot=read_snapshot(args.knowledge)
        a,b=load_table(args.explore,schema),load_table(args.validate,schema)
        if a.ref==b.ref or set(a.ids)&set(b.ids):
            raise ValueError("Exploration and validation observations overlap")
        env={"python":platform.python_version(),"numpy":np.__version__,"platform":platform.platform()}
        inputs={"question":args.question,"features":allowed,"threshold":args.threshold,
                "knowledge_snapshot":snapshot.id,"exploration":a.snapshot_id,"validation":b.snapshot_id,
                "replay_sha256":sha256(raw).hexdigest(),"environment":env,"approved_local_association":True}
        def knowledge_handler(i,d):
            return envelope(KNOWLEDGE,{"snapshot":snapshot.id},{"query":i["question"]},retrieve(snapshot,i["question"]),env)
        def plan_handler(i,d):
            proposal=Session(ReplayModel(raw.decode("utf-8"))).propose(i["question"],i["features"])
            approved=authorize(proposal["proposal"],i["features"],i["threshold"])
            return envelope(PLANNING,{"knowledge":d["knowledge"]["sha256"]}, {},
                {"reasoning":proposal,"plan":approved["plan"],"knowledge_used_by_model":False},env)
        def evaluate_handler(i,d):
            plan=d["plan"]["body"]["result"]["plan"]
            # The model may stop, but cannot shrink the prespecified multiplicity family.
            if plan["action"]=="stop":
                result={"status":"model_requested_stop","evidence":None}
            else:
                result={"status":"evaluated","evidence":discover(a,b,i["features"],i["threshold"],
                    Hypothesis,estimate,assess_interval,combine,DISCOVERY)}
            return envelope(EVALUATION,{"plan":d["plan"]["sha256"]},{},result,env)
        def decision_handler(i,d):
            outcome=d["evaluate"]["body"]["result"]
            if outcome["status"]=="model_requested_stop":
                result={"status":"stopped_by_proposal","stop":True,"causal_claim":False,
                        "experiment_authorized":False,"reason":"No empirical test executed"}
            else:
                result=decide(outcome["evidence"],i["features"])
            return envelope(DECISION,{"evaluation":d["evaluate"]["sha256"]},{},result,env)
        registry=Registry()
        for cap,handler in ((KNOWLEDGE,knowledge_handler),(PLANNING,plan_handler),(EVALUATION,evaluate_handler),(DECISION,decision_handler)):
            registry.register(cap,handler)
        registry.seal()
        def task(name,cap,deps=()):
            return Task(name,cap.identifier,cap.version,cap.input_schema,cap.output_schema,deps)
        plan=Plan((task("knowledge",KNOWLEDGE),task("plan",PLANNING,("knowledge",)),
                   task("evaluate",EVALUATION,("plan",)),task("decision",DECISION,("evaluate",))),args.max_attempts)
        runner=Runner(args.checkpoint,registry)
        result=runner.run(plan,inputs)
        with args.output.open("x",encoding="utf-8") as f:
            json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False)
        return 0 if result["status"]=="completed" else 2
    except (ValueError,OSError,csv.Error,ArithmeticError,sqlite3.Error,KeyError,TypeError) as e:
        p.exit(2,f"ingot study: {type(e).__name__}; study failed\n")
    finally:
        if runner:
            runner.close()
