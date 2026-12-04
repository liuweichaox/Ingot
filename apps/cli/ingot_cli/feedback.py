"""Local review, feedback ingestion and versioned training-data export."""
import argparse
import json
import csv
from pathlib import Path
from ingot_core.artifacts import canonical_json
from ingot_data.table import read_schema,load_table
from ingot_data.feedback import augmented_csv
from ingot_scientist.feedback import review,collect

def read(path):
    def unique(pairs):
        result={}
        for k,v in pairs:
            if k in result:
                raise ValueError("Duplicate JSON key")
            result[k]=v
        return result
    with path.open("rb") as f:
        raw=f.read(10_000_001)
    if len(raw)>10_000_000:
        raise ValueError("Input exceeds 10 MB")
    return json.loads(raw,object_pairs_hook=unique)

def main(argv):
    p=argparse.ArgumentParser(prog="ingot feedback")
    sub=p.add_subparsers(dest="action",required=True)
    a=sub.add_parser("review")
    a.add_argument("--proposal",type=Path,required=True)
    a.add_argument("--reviewer",required=True)
    a.add_argument("--decision",choices=["accepted_for_manual_reviewed_work","rejected"],required=True)
    a.add_argument("--rationale",required=True)
    b=sub.add_parser("collect")
    for name in ("proposal","review","measurements","schema"):
        b.add_argument("--"+name,type=Path,required=True)
    b.add_argument("--reviewer",required=True)
    b.add_argument("--source",required=True)
    b.add_argument("--source-kind",choices=["synthetic","measured_attestation"],required=True)
    c=sub.add_parser("augment")
    for name in ("input","schema","feedback"):
        c.add_argument("--"+name,type=Path,required=True)
    c.add_argument("--allow-synthetic",action="store_true")
    for s in (a,b,c):
        s.add_argument("--output",type=Path,required=True)
    args=p.parse_args(argv)
    try:
        paths=[v.resolve() for v in vars(args).values() if isinstance(v,Path)]
        if len(set(paths))!=len(paths) or args.output.exists():
            raise ValueError("Distinct paths and new output required")
        if args.action=="review":
            output=canonical_json(review(read(args.proposal),args.reviewer,args.decision,args.rationale))+b"\n"
        elif args.action=="collect":
            output=canonical_json(collect(read(args.proposal),read(args.review),read(args.measurements),
                read_schema(args.schema),args.reviewer,args.source,args.source_kind))+b"\n"
        else:
            output=augmented_csv(load_table(args.input,read_schema(args.schema)),read(args.feedback),args.allow_synthetic).encode("utf-8")
        with args.output.open("xb") as f:
            f.write(output)
        return 0
    except (ValueError,OSError,KeyError,TypeError,ArithmeticError,csv.Error) as e:
        p.exit(2,f"ingot feedback: {type(e).__name__}; operation failed\n")
