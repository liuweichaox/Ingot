"""Composition root for the first local research workflow."""
import argparse
import csv
import json
import sys
from pathlib import Path
from ingot_data import load_csv
from ingot_compute import METHOD, pearson
from ingot_discovery import assess
from ingot_scientist import Question, investigate

def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "profile":
        return profile_main(argv[1:])
    parser = argparse.ArgumentParser(prog="ingot", description="Local evidence-driven research baseline")
    parser.add_argument("--explore", required=True, type=Path)
    parser.add_argument("--validate", required=True, type=Path)
    parser.add_argument("--x", required=True)
    parser.add_argument("--y", required=True)
    parser.add_argument("--question", required=True)
    parser.add_argument("--direction", required=True, choices=("positive", "negative"))
    parser.add_argument("--minimum-effect", required=True, type=float)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        q = Question(args.question, args.direction, args.minimum_effect)
        if args.output.resolve() in (args.explore.resolve(), args.validate.resolve()):
            raise ValueError("Output must not overwrite input data")
        result = investigate(load_csv(args.explore,args.x,args.y),
                             load_csv(args.validate,args.x,args.y), q, pearson, assess, METHOD)
        payload = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        # Exclusive creation prevents accidental loss of an existing evidence report.
        with args.output.open("x", encoding="utf-8") as stream:
            stream.write(payload)
    except (ValueError, OSError, csv.Error) as error:
        parser.exit(2, f"ingot: {error}\n")
    return 0

def profile_main(argv):
    from ingot_data.table import read_schema, load_table
    from ingot_compute.profile import summarize, associations
    from ingot_scientist.profile import profile_table
    parser = argparse.ArgumentParser(prog="ingot profile",description="Schema-bound exploratory data profile")
    parser.add_argument("--input",required=True,type=Path)
    parser.add_argument("--schema",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args(argv)
    try:
        if args.output.resolve() in (args.input.resolve(),args.schema.resolve()):
            raise ValueError("Output must not overwrite input")
        report=profile_table(load_table(args.input,read_schema(args.schema)),summarize,associations)
        payload=json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
        with args.output.open("x",encoding="utf-8") as f:
            f.write(payload)
    except (ValueError,OSError,csv.Error,OverflowError) as e:
        parser.exit(2,f"ingot profile: {e}\n")
    return 0
