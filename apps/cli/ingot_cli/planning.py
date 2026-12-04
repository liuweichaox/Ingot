"""Explicitly opt-in model planning; no automatic execution or raw data disclosure."""
import argparse
import json
import os
from pathlib import Path
from urllib.error import URLError
from ingot_data.table import read_schema
from ingot_intelligence import Session,ReplayModel
from ingot_intelligence.http_model import ChatModel
from ingot_scientist.planning import authorize

def main(argv):
    p=argparse.ArgumentParser(prog="ingot plan")
    p.add_argument("--schema",type=Path,required=True)
    p.add_argument("--question",required=True)
    p.add_argument("--threshold",type=float,required=True)
    p.add_argument("--output",type=Path,required=True)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--replay",type=Path)
    mode.add_argument("--endpoint")
    p.add_argument("--model")
    p.add_argument("--allow-external",action="store_true")
    a=p.parse_args(argv)
    try:
        if a.output.exists():
            raise ValueError("Output already exists")
        if not 0<a.threshold<1:
            raise ValueError("Invalid effect threshold")
        schema=read_schema(a.schema)
        features=tuple(v.name for v in schema.variables if v.role=="feature")
        if a.replay:
            if a.replay.stat().st_size>16384:
                raise ValueError("Replay too large")
            model=ReplayModel(a.replay.read_text(encoding="utf-8"))
        else:
            if not a.allow_external or not a.model:
                raise ValueError("External request requires explicit --allow-external and --model")
            model=ChatModel(a.endpoint,a.model,os.environ.get("INGOT_MODEL_API_KEY",""))
        result=Session(model).propose(a.question,features)
        report={"schema":"research-plan/1","schema_sha256":schema.digest,"question":a.question,
                "reasoning":result,**authorize(result["proposal"],features,a.threshold)}
        with a.output.open("x",encoding="utf-8") as f:
            json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)
    except (ValueError,OSError,URLError,KeyError,TypeError,IndexError) as e:
        # Avoid leaking remote response bodies or credentials.
        p.exit(2,f"ingot plan: {type(e).__name__}; planning failed\n")
    return 0
