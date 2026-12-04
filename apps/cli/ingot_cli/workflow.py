"""Compose trusted research capabilities with a bounded local runner."""
import argparse
import json
import csv
from pathlib import Path
import platform
import numpy as np
from ingot_core.artifacts import Capability,envelope,digest
from ingot_core.registry import Registry
from ingot_runtime.execution import Runner,Plan,Task
from ingot_data.table import read_schema,load_table
from ingot_compute.profile import summarize,associations
from ingot_scientist.profile import profile_table
from ingot_compute.inference import CAPABILITY as DISCOVERY,estimate
from ingot_discovery.hypotheses import Hypothesis,assess_interval,combine
from ingot_scientist.discovery import discover

PROFILE=Capability("ingot.compute.profile","1.0.0","table-snapshot/1","profile/1",("Descriptive exploration only",))

def main(argv):
    parser=argparse.ArgumentParser(prog="ingot run")
    for key in ("explore","validate","schema","checkpoint","output"):
        parser.add_argument("--"+key,type=Path,required=True)
    parser.add_argument("--feature",action="append",required=True)
    parser.add_argument("--threshold",type=float,required=True)
    parser.add_argument("--max-attempts",type=int,default=3)
    args=parser.parse_args(argv)
    runner=None
    try:
        paths=[args.explore,args.validate,args.schema,args.checkpoint,args.output]
        if len({p.resolve() for p in paths})!=len(paths):
            raise ValueError("Input, checkpoint and output paths must differ")
        if args.output.exists():
            raise ValueError("Output already exists")
        schema=read_schema(args.schema)
        a,b=load_table(args.explore,schema),load_table(args.validate,schema)
        if a.ref==b.ref or set(a.ids)&set(b.ids):
            raise ValueError("Exploration and validation observations overlap")
        env={"python":platform.python_version(),"numpy":np.__version__,"platform":platform.platform()}
        registry=Registry()
        def profile_handler(inputs,deps):
            return envelope(PROFILE,{"snapshot":a.snapshot_id},{},profile_table(a,summarize,associations),env)
        def discover_handler(inputs,deps):
            return discover(a,b,inputs["features"],inputs["threshold"],Hypothesis,estimate,assess_interval,combine,DISCOVERY)
        registry.register(PROFILE,profile_handler)
        registry.register(DISCOVERY,discover_handler)
        registry.seal()
        plan=Plan((Task("profile",PROFILE.identifier,PROFILE.version,PROFILE.input_schema,PROFILE.output_schema),
                   Task("discover",DISCOVERY.identifier,DISCOVERY.version,DISCOVERY.input_schema,DISCOVERY.output_schema,("profile",))),args.max_attempts)
        inputs={"explore":a.snapshot_id,"validate":b.snapshot_id,"features":args.feature,"threshold":args.threshold,"environment":env}
        runner=Runner(args.checkpoint,registry)
        result=runner.run(plan,inputs)
        with args.output.open("x",encoding="utf-8") as f:
            json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False)
        return 0 if result["status"]=="completed" else 2
    except (ValueError,OSError,csv.Error,ArithmeticError) as e:
        parser.exit(2,f"ingot run: {e}\n")
    finally:
        if runner:
            runner.close()
