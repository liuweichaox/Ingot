"""Generate a review-only experiment design."""
import argparse
import json
from pathlib import Path
from ingot_data.table import read_schema
from ingot_compute.design import design,CAPABILITY
from ingot_scientist.experiments import propose_design

def main(argv):
    p=argparse.ArgumentParser(prog="ingot design")
    for name in ("schema","spec","output"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args(argv)
    try:
        spec=json.loads(a.spec.read_text(encoding="utf-8"))
        report=propose_design(read_schema(a.schema),spec,design,CAPABILITY)
        with a.output.open("x",encoding="utf-8") as f:
            json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)
        return 0 if report["body"]["result"]["status"]=="requires_review" else 2
    except (ValueError,OSError,KeyError,TypeError,ArithmeticError) as e:
        p.exit(2,f"ingot design: {type(e).__name__}; design failed\n")
