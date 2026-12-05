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

# Public groups share existing handlers and artifact contracts.
_GROUPS = {
    "research": ("init", "freeze", "renew", "status", "campaign-init", "campaign-head", "campaign-commit"),
    "experiment": ("propose", "review", "feedback"),
    "evidence": ("verify", "replay", "replay-history", "verify-source"),
    "discover": ("screen",),
}

def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in _GROUPS:
        group = argv[0]
        if group != "discover" or len(argv) == 1 or not argv[1].startswith("-") or argv[1] == "--help":
            from .industrial import main as grouped_main
            return grouped_main(argv[1:], prog=f"ingot {group}", actions=_GROUPS[group])
    if argv and argv[0] == "industrial":
        from .industrial import main as industrial_main
        return industrial_main(argv[1:])
    if argv and argv[0] == "campaign":
        from .campaign import main as campaign_main
        return campaign_main(argv[1:])
    if argv and argv[0] == "feedback":
        from .feedback import main as feedback_main
        return feedback_main(argv[1:])
    if argv and argv[0] == "bayes":
        from .bayesian import main as bayesian_main
        return bayesian_main(argv[1:])
    if argv and argv[0] == "active":
        from .active import main as active_main
        return active_main(argv[1:])
    if argv and argv[0] == "design":
        from .experiments import main as experiment_main
        return experiment_main(argv[1:])
    if argv and argv[0] == "benchmark":
        from .benchmark import main as benchmark_main
        return benchmark_main(argv[1:])
    if argv and argv[0] == "tools":
        from .tooling import main as tools_main
        return tools_main(argv[1:])
    if argv and argv[0] == "adaptive":
        from .adaptive import main as adaptive_main
        return adaptive_main(argv[1:])
    if argv and argv[0] == "study":
        from .study import main as study_main
        return study_main(argv[1:])
    if argv and argv[0] == "knowledge":
        from .knowledge import main as knowledge_main
        return knowledge_main(argv[1:])
    if argv and argv[0] == "plan":
        from .planning import main as planning_main
        return planning_main(argv[1:])
    if argv and argv[0] == "run":
        from .workflow import main as workflow_main
        return workflow_main(argv[1:])
    if argv and argv[0] == "solve":
        return solve_main(argv[1:])
    if argv and argv[0] == "causal":
        return causal_main(argv[1:])
    if argv and argv[0] == "adjust":
        return adjust_main(argv[1:])
    if argv and argv[0] == "discover":
        return discover_main(argv[1:])
    if argv and argv[0] == "regress":
        return regress_main(argv[1:])
    if argv and argv[0] == "verify":
        return verify_main(argv[1:])
    if argv and argv[0] == "profile":
        return profile_main(argv[1:])
    parser = argparse.ArgumentParser(prog="ingot", description="Industrial scientific discovery engine",
        epilog="Command groups: research, experiment, evidence, discover. Existing commands remain supported.")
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

def regress_main(argv):
    from ingot_data.table import read_schema,load_table
    from ingot_compute.regression import fit,evaluate,CAPABILITY
    from ingot_scientist.regression import regression_report
    parser=argparse.ArgumentParser(prog="ingot regress")
    for name in ("train","validate","schema","output"):
        parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--feature",required=True)
    args=parser.parse_args(argv)
    try:
        if args.output.resolve() in (args.train.resolve(),args.validate.resolve(),args.schema.resolve()):
            raise ValueError("Output must not overwrite input")
        schema=read_schema(args.schema)
        artifact=regression_report(load_table(args.train,schema),load_table(args.validate,schema),
                                   args.feature,fit,evaluate,CAPABILITY)
        payload=json.dumps(artifact,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
        with args.output.open("x",encoding="utf-8") as f:
            f.write(payload)
    except (ValueError,OSError,csv.Error,ArithmeticError) as e:
        parser.exit(2,f"ingot regress: {e}\n")
    return 0

def verify_main(argv):
    from ingot_core.artifacts import verify
    parser=argparse.ArgumentParser(prog="ingot verify")
    parser.add_argument("artifact",type=Path)
    args=parser.parse_args(argv)
    try:
        if not verify(json.loads(args.artifact.read_text(encoding="utf-8"))):
            raise ValueError("Artifact digest mismatch")
    except (ValueError,OSError,TypeError) as e:
        parser.exit(2,f"ingot verify: {e}\n")
    print("Artifact digest verified (integrity only, not authenticity or scientific validity).")
    return 0

def discover_main(argv):
    from ingot_data.table import read_schema,load_table
    from ingot_compute.inference import estimate,CAPABILITY
    from ingot_discovery.hypotheses import Hypothesis,assess_interval,combine
    from ingot_scientist.discovery import discover
    parser=argparse.ArgumentParser(prog="ingot discover")
    for name in ("explore","validate","schema","output"):
        parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--feature",action="append",required=True)
    parser.add_argument("--threshold",type=float,required=True)
    args=parser.parse_args(argv)
    try:
        schema=read_schema(args.schema)
        report=discover(load_table(args.explore,schema),load_table(args.validate,schema),
                        args.feature,args.threshold,Hypothesis,estimate,assess_interval,combine,CAPABILITY)
        payload=json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
        with args.output.open("x",encoding="utf-8") as f:
            f.write(payload)
    except (ValueError,OSError,csv.Error,ArithmeticError) as e:
        parser.exit(2,f"ingot discover: {e}\n")
    return 0

def adjust_main(argv):
    import numpy as np
    from ingot_data.table import read_schema,load_table
    from ingot_compute.multivariate import fit,evaluate,diagnostics,CAPABILITY
    from ingot_scientist.multivariate import analyze
    parser=argparse.ArgumentParser(prog="ingot adjust")
    for name in ("train","validate","schema","output"):
        parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--feature",action="append",required=True)
    args=parser.parse_args(argv)
    try:
        schema=read_schema(args.schema)
        artifact=analyze(load_table(args.train,schema),load_table(args.validate,schema),args.feature,
                         fit,evaluate,diagnostics,CAPABILITY,{"numpy":np.__version__})
        payload=json.dumps(artifact,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
        with args.output.open("x",encoding="utf-8") as f:
            f.write(payload)
    except (ValueError,OSError,csv.Error,ArithmeticError,np.linalg.LinAlgError) as e:
        parser.exit(2,f"ingot adjust: {e}\n")
    return 0

def causal_main(argv):
    import numpy as np
    from ingot_data.table import read_schema,load_table
    from ingot_discovery.causal import DAG,identify,check_backdoor
    from ingot_compute.causal import estimate,CAPABILITY
    from ingot_scientist.causal import causal_report
    parser=argparse.ArgumentParser(prog="ingot causal")
    for name in ("input","schema","graph","output"):
        parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--treatment",required=True)
    parser.add_argument("--outcome",required=True)
    parser.add_argument("--control",action="append")
    args=parser.parse_args(argv)
    try:
        g=json.loads(args.graph.read_text(encoding="utf-8"))
        graph=DAG(tuple(g["nodes"]),tuple(tuple(e) for e in g["edges"]),tuple(g["observed"]))
        artifact=causal_report(load_table(args.input,read_schema(args.schema)),graph,args.treatment,args.outcome,
                               args.control,identify,check_backdoor,estimate,CAPABILITY,{"numpy":np.__version__})
        payload=json.dumps(artifact,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
        with args.output.open("x",encoding="utf-8") as f:
            f.write(payload)
    except (ValueError,OSError,csv.Error,ArithmeticError,KeyError,TypeError,np.linalg.LinAlgError) as e:
        parser.exit(2,f"ingot causal: {e}\n")
    return 0

def solve_main(argv):
    import numpy as np
    from ingot_data.table import read_schema,load_table
    from ingot_compute.multivariate import fit,evaluate
    from ingot_compute.optimization import search,CAPABILITY
    from ingot_discovery.solutions import SolutionPolicy,gate,assess_candidates
    from ingot_scientist.solutions import solve
    parser=argparse.ArgumentParser(prog="ingot solve")
    for name in ("train","validate","schema","spec","output"):
        parser.add_argument("--"+name,type=Path,required=True)
    args=parser.parse_args(argv)
    try:
        spec=json.loads(args.spec.read_text(encoding="utf-8"))
        policy=SolutionPolicy(spec.pop("maximum_validation_rmse"),spec.pop("minimum_improvement"))
        schema=read_schema(args.schema)
        artifact=solve(load_table(args.train,schema),load_table(args.validate,schema),spec,policy,
                       fit,evaluate,search,gate,assess_candidates,CAPABILITY,{"numpy":np.__version__})
        payload=json.dumps(artifact,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
        with args.output.open("x",encoding="utf-8") as f:
            f.write(payload)
    except (ValueError,OSError,csv.Error,ArithmeticError,KeyError,TypeError,np.linalg.LinAlgError) as e:
        parser.exit(2,f"ingot solve: {e}\n")
    return 0
