"""Two-stage model planning with exploratory context and frozen holdout scope."""
import argparse
import csv
import json
import os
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
from ingot_intelligence.http_model import ChatModel
from ingot_scientist.context import build_context,freeze_plan
from ingot_scientist.policy import decide
from ingot_compute import pearson
from ingot_compute.inference import CAPABILITY as DISCOVERY,estimate
from ingot_discovery.hypotheses import Hypothesis,assess_interval,combine
from ingot_scientist.discovery import discover

K=Capability("ingot.knowledge.retrieve","1","knowledge-query/1","knowledge-matches/1",("Local review only",))
E=Capability("ingot.scientist.exploration_context","1","table/1","exploration-summary/1",("Not confirmatory evidence",))
P=Capability("ingot.intelligence.contextual_proposal","1","context/1","proposal/1",("Not scientific evidence",))
F=Capability("ingot.scientist.freeze_plan","1","proposal/1","frozen-family/1",("Fixed researcher scope",))
V=Capability("ingot.scientist.confirmation","1","frozen-family/1","confirmation/1",("Holdout not model context",))
D=Capability("ingot.scientist.decision","1","confirmation/1","decision/1",("Review required",))

def main(argv):
    p=argparse.ArgumentParser(prog="ingot adaptive")
    for key in ("explore","validate","schema","knowledge","checkpoint","output"):
        p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--question",required=True)
    p.add_argument("--feature",action="append",required=True)
    p.add_argument("--threshold",type=float,required=True)
    p.add_argument("--approve-association-study",action="store_true")
    p.add_argument("--max-attempts",type=int,default=7)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--replay",type=Path)
    mode.add_argument("--endpoint")
    p.add_argument("--model")
    p.add_argument("--allow-external-context",action="store_true",
                   help="Allow sending question, variable names, reviewed claim excerpts and aggregate exploration statistics")
    args=p.parse_args(argv)
    runner=None
    try:
        if not args.approve_association_study or not 0<args.threshold<1:
            raise ValueError("Approval and valid threshold required")
        if not args.question.strip() or len(args.question)>2000:
            raise ValueError("Invalid question")
        paths=[args.explore,args.validate,args.schema,args.knowledge,args.checkpoint,args.output]
        if args.replay:
            paths.append(args.replay)
        if len({x.resolve() for x in paths})!=len(paths) or args.output.exists():
            raise ValueError("Distinct paths and new output required")
        schema=read_schema(args.schema)
        allowed=tuple(args.feature)
        if len(allowed)>100 or len(set(allowed))!=len(allowed) or not set(allowed)<={v.name for v in schema.variables if v.role=="feature"}:
            raise ValueError("Invalid research scope")
        a=load_table(args.explore,schema)
        snapshot=read_snapshot(args.knowledge)
        # Fingerprint the holdout for run identity without parsing or exposing it to the model.
        holdout_hash=sha256(args.validate.read_bytes()).hexdigest()
        if args.replay:
            raw=args.replay.read_bytes()
            if len(raw)>32768:
                raise ValueError("Replay exceeds size limit")
            replies=json.loads(raw)
            if not isinstance(replies,list) or len(replies)!=2:
                raise ValueError("Replay requires two proposal objects")
            models=[ReplayModel(json.dumps(x,ensure_ascii=False)) for x in replies]
            model_identity={"replay_sha256":sha256(raw).hexdigest()}
        else:
            if not args.allow_external_context or not args.model:
                raise ValueError("External context disclosure requires explicit opt-in and model name")
            models=[ChatModel(args.endpoint,args.model,os.environ.get("INGOT_MODEL_API_KEY","")) for _ in range(2)]
            model_identity={"endpoint":args.endpoint,"model":args.model}
        env={"python":platform.python_version(),"numpy":np.__version__,"platform":platform.platform()}
        inputs={"question":args.question,"features":allowed,"threshold":args.threshold,"exploration":a.snapshot_id,
                "holdout_sha256":holdout_hash,"knowledge":snapshot.id,"model":model_identity,"environment":env}
        def knowledge(i,d):
            return envelope(K,{"snapshot":snapshot.id},{"query":i["question"]},retrieve(snapshot,i["question"]),env)
        def explore(i,d):
            names=[v.name for v in schema.variables]
            y=next(j for j,v in enumerate(schema.variables) if v.role=="response")
            stats={}
            for name in allowed:
                x=names.index(name)
                pairs=tuple((row[x],row[y]) for row in a.rows if row[x] is not None and row[y] is not None)
                e=pearson(pairs)
                stats[name]={"n":e.n,"r":e.r,"excluded":len(a.rows)-len(pairs)}
            return envelope(E,{"snapshot":a.snapshot_id},{},{"features":stats,"confirmatory":False},env)
        def propose(i,d):
            # First proposal receives knowledge only through a context with no empirical statistics.
            empty=envelope(E,{"snapshot":a.snapshot_id},{},{"features":{f:None for f in allowed},"confirmatory":False},env)
            ctx=build_context(d["knowledge"],empty,allowed)
            result=Session(models[0]).propose(i["question"],allowed,context=ctx["context"])
            return envelope(P,{"knowledge":d["knowledge"]["sha256"]},{},{"reasoning":result,"context_sha256":ctx["context_sha256"]},env)
        def revise(i,d):
            previous=d["proposal"]["body"]["result"]["reasoning"]["proposal"]
            if previous["action"]=="stop":
                result=freeze_plan(previous,allowed,i["threshold"])
                result["reasoning"]=None
                result["context_sha256"]=None
            else:
                ctx=build_context(d["knowledge"],d["explore"],allowed,previous)
                reasoning=Session(models[1]).propose(i["question"],allowed,context=ctx["context"])
                result=freeze_plan(reasoning["proposal"],allowed,i["threshold"])
                result.update(reasoning=reasoning,context_sha256=ctx["context_sha256"])
            return envelope(F,{"proposal":d["proposal"]["sha256"],"exploration":d["explore"]["sha256"]},{},result,env)
        def confirm(i,d):
            frozen=d["freeze"]["body"]["result"]
            plan=frozen["plan"]
            if frozen["plan_sha256"]!=digest(plan):
                raise ValueError("Frozen plan mismatch")
            if plan["action"]=="stop":
                result={"status":"stopped","evidence":None}
            else:
                b=load_table(args.validate,schema)
                if b.ref.sha256!=holdout_hash:
                    raise ValueError("Holdout changed after fingerprinting")
                result={"status":"evaluated","evidence":discover(a,b,plan["confirmatory_features"],plan["threshold"],
                        Hypothesis,estimate,assess_interval,combine,DISCOVERY)}
            return envelope(V,{"frozen_plan":d["freeze"]["sha256"]},{},result,env)
        def decision(i,d):
            value=d["confirm"]["body"]["result"]
            result=decide(value["evidence"],allowed) if value["status"]=="evaluated" else {
                "status":"stopped_by_proposal","stop":True,"experiment_authorized":False,"causal_claim":False}
            return envelope(D,{"confirmation":d["confirm"]["sha256"]},{},result,env)
        registry=Registry()
        steps=[("knowledge",K,knowledge,()),("proposal",P,propose,("knowledge",)),
               ("explore",E,explore,("proposal",)),("freeze",F,revise,("knowledge","proposal","explore")),
               ("confirm",V,confirm,("freeze",)),("decision",D,decision,("confirm",))]
        for _,cap,handler,_ in steps:
            registry.register(cap,handler)
        registry.seal()
        plan=Plan(tuple(Task(name,cap.identifier,cap.version,cap.input_schema,cap.output_schema,deps)
                        for name,cap,_,deps in steps),args.max_attempts)
        runner=Runner(args.checkpoint,registry)
        result=runner.run(plan,inputs)
        with args.output.open("x",encoding="utf-8") as f:
            json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False)
        return 0 if result["status"]=="completed" else 2
    except (ValueError,OSError,csv.Error,ArithmeticError,sqlite3.Error,KeyError,TypeError) as e:
        p.exit(2,f"ingot adaptive: {type(e).__name__}; study failed\n")
    finally:
        if runner:
            runner.close()
