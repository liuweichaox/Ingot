"""Generate information-ranked experiment proposals; never execute experiments."""
import argparse
import csv
import json
from pathlib import Path
import numpy as np
from ingot_data.table import read_schema,load_table
from ingot_compute.active import select,CAPABILITY
from ingot_scientist.active import propose

def main(argv):
    p=argparse.ArgumentParser(prog="ingot active")
    for name in ("input","schema","spec","output"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args(argv)
    try:
        if len({v.resolve() for v in (a.input,a.schema,a.spec,a.output)})!=4 or a.output.exists():
            raise ValueError("Distinct input paths and new output required")
        spec=json.loads(a.spec.read_text(encoding="utf-8"))
        report=propose(load_table(a.input,read_schema(a.schema)),spec,select,CAPABILITY,{"numpy":np.__version__})
        with a.output.open("x",encoding="utf-8") as f:
            json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)
        return 0 if report["body"]["result"]["status"]=="requires_review" else 2
    except (ValueError,OSError,KeyError,TypeError,ArithmeticError,csv.Error,np.linalg.LinAlgError) as e:
        p.exit(2,f"ingot active: {type(e).__name__}; selection failed\n")
