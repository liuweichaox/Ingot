"""Execute a single model-proposed scientific tool through a sealed runtime.

Offline proposals only. No model-controlled arguments, paths, or repeated holdout selection.
"""
import argparse
import csv
import json
import platform
import sqlite3
from pathlib import Path
from hashlib import sha256
from dataclasses import asdict
import numpy as np
from ingot_core.artifacts import Capability,envelope,digest,verify
from ingot_core.registry import Registry
from ingot_core.tools import Tool,catalog
from ingot_runtime.execution import Runner,Plan,Task
from ingot_data.table import read_schema,load_table
from ingot_intelligence.tools import parse_selection
from ingot_scientist.tool_policy import authorize_tool
from ingot_scientist.profile import profile_table
from ingot_compute.profile import summarize,associations
from ingot_compute.inference import CAPABILITY as ASSOC,estimate
from ingot_discovery.hypotheses import Hypothesis,assess_interval,combine
from ingot_scientist.discovery import discover
from ingot_compute.multivariate import CAPABILITY as OLS,fit,evaluate,diagnostics
from ingot_scientist.multivariate import analyze

PROFILE=Capability("ingot.compute.profile","1.0.0","table-snapshot/1","profile/1",("Descriptive only",))
SELECT=Capability("ingot.intelligence.tool_selection","1","tool-catalog/1","selection/1",("Not evidence",))
GATE=Capability("ingot.scientist.tool_gate","1","selection/1","authorized-tool/1",("Researcher-owned scope",))
EXECUTE=Capability("ingot.scientist.tool_execution","1","authorized-tool/1","tool-result/1",("Single selected tool",))
TOOLS={
    "profile":Tool("profile",PROFILE,"Describe data quality and distributions",(),"descriptive"),
    "association":Tool("association",ASSOC,"Test a fixed family of competing association hypotheses",("holdout","effect_threshold"),"association"),
    "regression":Tool("regression",OLS,"Evaluate a prespecified linear predictive model",("holdout","full_rank_design"),"prediction"),
}

def main(argv):
    p=argparse.ArgumentParser(prog="ingot tools")
    p.add_argument("--list",action="store_true")
    for key in ("explore","validate","schema","replay","checkpoint","output"):
        p.add_argument("--"+key,type=Path)
    p.add_argument("--feature",action="append")
    p.add_argument("--allow-tool",action="append",choices=tuple(TOOLS))
    p.add_argument("--threshold",type=float,default=.3)
    p.add_argument("--max-attempts",type=int,default=4)
    p.add_argument("--approve-local-analysis",action="store_true")
    args=p.parse_args(argv)
    if args.list:
        print(json.dumps(catalog(TOOLS.values()),ensure_ascii=False,indent=2))
        return 0
    runner=None
    try:
        if not args.approve_local_analysis or not all((args.explore,args.schema,args.replay,args.checkpoint,args.output,args.feature,args.allow_tool)):
            raise ValueError("Explicit approval, paths, features and allowed tools required")
        paths=[args.explore,args.schema,args.replay,args.checkpoint,args.output]
        if args.validate:
            paths.append(args.validate)
        if len({x.resolve() for x in paths})!=len(paths) or args.output.exists():
            raise ValueError("Distinct paths and new output required")
        schema=read_schema(args.schema)
        features=tuple(args.feature)
        if len(features)>100 or len(set(features))!=len(features) or not set(features)<={v.name for v in schema.variables if v.role=="feature"}:
            raise ValueError("Invalid researcher feature scope")
        allowed=tuple(sorted(set(args.allow_tool)))
        if not 0<args.threshold<1:
            raise ValueError("Invalid threshold")
        a=load_table(args.explore,schema)
        holdout_hash=sha256(args.validate.read_bytes()).hexdigest() if args.validate else None
        raw=args.replay.read_bytes()
        if len(raw)>8192:
            raise ValueError("Proposal too large")
        selection=parse_selection(raw.decode("utf-8"),allowed)
        env={"python":platform.python_version(),"numpy":np.__version__,"platform":platform.platform()}
        scope={"features":features,"threshold":args.threshold}
        inputs={"exploration":a.snapshot_id,"holdout_sha256":holdout_hash,"scope":scope,
                "allowed_tools":allowed,"proposal_sha256":sha256(raw).hexdigest(),"environment":env}
        registry=Registry()
        def select(i,d):
            return envelope(SELECT,{"proposal_sha256":i["proposal_sha256"]},{},
                {"selection":asdict(selection),"catalog":catalog(TOOLS[n] for n in allowed),"scientific_evidence":False},env)
        def gate(i,d):
            from ingot_intelligence.tools import Selection
            sel=Selection(**d["select"]["body"]["result"]["selection"])
            names=[v.name for v in schema.variables]
            y=next(j for j,v in enumerate(schema.variables) if v.role=="response")
            indices=[names.index(f) for f in features]
            counts={f:sum(row[j] is not None and row[y] is not None for row in a.rows) for f,j in zip(features,indices)}
            counts["joint"]=sum(all(row[j] is not None for j in (*indices,y)) for row in a.rows)
            result=authorize_tool(sel,allowed,scope,counts,holdout_hash is not None)
            return envelope(GATE,{"selection":d["select"]["sha256"]},{},result,env)
        def execute(i,d):
            g=d["gate"]["body"]["result"]
            result={"status":g["status"],"tool":g["tool"],"evidence":None,"physical_execution_authorized":False}
            if g["status"]!="authorized_local_analysis":
                result["reason"]=g.get("reason")
            else:
                plan=g["plan"]
                if digest(plan)!=g["plan_sha256"]:
                    raise ValueError("Plan integrity mismatch")
                name=plan["tool"]
                if name=="profile":
                    artifact=envelope(PROFILE,{"snapshot":a.snapshot_id},{},profile_table(a,summarize,associations),env)
                else:
                    b=load_table(args.validate,schema)
                    if b.ref.sha256!=holdout_hash or a.ref==b.ref or set(a.ids)&set(b.ids):
                        raise ValueError("Holdout changed or overlaps exploration")
                    if name=="association":
                        artifact=discover(a,b,plan["features"],plan["threshold"],Hypothesis,estimate,assess_interval,combine,ASSOC)
                    elif name=="regression":
                        artifact=analyze(a,b,plan["features"],fit,evaluate,diagnostics,OLS,env)
                    else:
                        raise ValueError("Unknown tool")
                if not verify(artifact):
                    raise ValueError("Invalid tool artifact")
                result.update(status="completed",evidence=artifact,evidence_kind=TOOLS[name].evidence_kind)
            return envelope(EXECUTE,{"gate":d["gate"]["sha256"]},{},result,env)
        steps=[("select",SELECT,select,()),("gate",GATE,gate,("select",)),("execute",EXECUTE,execute,("gate",))]
        for _,cap,handler,_ in steps:
            registry.register(cap,handler)
        registry.seal()
        plan=Plan(tuple(Task(n,c.identifier,c.version,c.input_schema,c.output_schema,d) for n,c,_,d in steps),args.max_attempts)
        runner=Runner(args.checkpoint,registry)
        report=runner.run(plan,inputs)
        with args.output.open("x",encoding="utf-8") as f:
            json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)
        return 0 if report["status"]=="completed" else 2
    except (ValueError,OSError,csv.Error,sqlite3.Error,ArithmeticError,KeyError,TypeError,np.linalg.LinAlgError) as e:
        p.exit(2,f"ingot tools: {type(e).__name__}; execution failed\n")
    finally:
        if runner:
            runner.close()
