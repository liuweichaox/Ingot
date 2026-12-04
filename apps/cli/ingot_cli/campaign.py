"""Persistent sequential Bayesian research campaign, with manual feedback."""
import argparse
import csv
import json
import sqlite3
import tempfile
from pathlib import Path
import numpy as np
from ingot_data.table import read_schema,load_table
from ingot_data.feedback import augmented_csv
from ingot_compute.bayesian import recommend,CAPABILITY
from ingot_scientist.bayesian import propose
from ingot_scientist.feedback import collect
from ingot_scientist.campaign import start,offer,incorporate,remaining
from ingot_runtime.campaign import Store
from .feedback import read

def main(argv):
    p=argparse.ArgumentParser(prog="ingot campaign")
    sub=p.add_subparsers(dest="action",required=True)
    init=sub.add_parser("init")
    for name in ("input","schema","spec"):
        init.add_argument("--"+name,type=Path,required=True)
    init.add_argument("--budget",type=float,required=True)
    init.add_argument("--max-rounds",type=int,required=True)
    init.add_argument("--target",type=float,required=True)
    init.add_argument("--source-kind",choices=["synthetic","measured_attestation"],required=True)
    nxt=sub.add_parser("next")
    nxt.add_argument("--schema",type=Path,required=True)
    nxt.add_argument("--output",type=Path,required=True)
    fb=sub.add_parser("record")
    for name in ("schema","review","measurements"):
        fb.add_argument("--"+name,type=Path,required=True)
    fb.add_argument("--reviewer",required=True)
    fb.add_argument("--source",required=True)
    status=sub.add_parser("status")
    for cmd in (init,nxt,fb,status):
        cmd.add_argument("--db",type=Path,required=True)
    a=p.parse_args(argv)
    store=None
    try:
        paths=[v.resolve() for v in vars(a).values() if isinstance(v,Path)]
        if len(paths)!=len(set(paths)):
            raise ValueError("Distinct paths required")
        if a.action!="init" and not a.db.is_file():
            raise ValueError("Campaign does not exist")
        if a.action=="next" and a.output.exists():
            raise ValueError("Output already exists")
        store=Store(a.db)
        current=store.current()
        if a.action=="init":
            if current:
                raise ValueError("Campaign already exists")
            schema=read_schema(a.schema)
            data=a.input.read_bytes()
            with tempfile.TemporaryDirectory() as folder:
                path=Path(folder)/"dataset.csv"
                path.write_bytes(data)
                table=load_table(path,schema)
            state=start(table.snapshot_id,schema.digest,read(a.spec),a.budget,a.max_rounds,a.source_kind,a.target)
            store.append(None,state,data)
        else:
            if current is None:
                raise ValueError("Empty campaign")
            sha,state,data=current
            if a.action!="status":
                schema=read_schema(a.schema)
                if schema.digest!=state["schema_sha256"]:
                    raise ValueError("Campaign schema mismatch")
                with tempfile.TemporaryDirectory() as folder:
                    path=Path(folder)/"dataset.csv"
                    path.write_bytes(data)
                    table=load_table(path,schema)
                    if table.snapshot_id!=state["snapshot"]:
                        raise ValueError("Campaign snapshot mismatch")
                    if a.action=="next":
                        if state["status"]=="awaiting_feedback":
                            proposal=state["pending"]
                        else:
                            if state["status"]!="ready":
                                raise ValueError("Campaign stopped")
                            proposal=propose(table,{**state["spec"],"budget":remaining(state)},recommend,CAPABILITY,{"numpy":np.__version__})
                            state=offer(state,proposal)
                            store.append(sha,state,data)
                        with a.output.open("x",encoding="utf-8") as f:
                            json.dump(proposal,f,ensure_ascii=False,indent=2,allow_nan=False)
                    else:
                        if state["status"]!="awaiting_feedback":
                            raise ValueError("No pending proposal")
                        feedback=collect(state["pending"],read(a.review),read(a.measurements),schema,a.reviewer,a.source,state["source_kind"])
                        if not feedback["body"]["result"]["budget_exceeded"]:
                            data=augmented_csv(table,feedback,state["source_kind"]=="synthetic").encode("utf-8")
                            path.write_bytes(data)
                            table=load_table(path,schema)
                        state=incorporate(state,feedback,table.snapshot_id)
                        # Preserve complete feedback evidence in the event, including failures.
                        state["rounds"][-1]["feedback_artifact"]=feedback
                        store.append(sha,state,data)
        print(json.dumps({"status":state["status"],"spent":state["spent"],"remaining":remaining(state),
                          "rounds":len(state["rounds"]),"snapshot":state["snapshot"],"execution_authorized":False},ensure_ascii=False))
        return 0
    except (ValueError,OSError,KeyError,TypeError,ArithmeticError,csv.Error,sqlite3.Error,np.linalg.LinAlgError) as e:
        p.exit(2,f"ingot campaign: {type(e).__name__}; operation failed\n")
    finally:
        if store:
            store.close()
