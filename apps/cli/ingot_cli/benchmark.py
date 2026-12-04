"""Public synthetic scientific benchmark, not a real-world or LLM evaluation."""
import argparse
from pathlib import Path
import json
import platform
import numpy as np
from ingot_core.artifacts import Capability,envelope,digest
from ingot_compute.inference import estimate as correlation
from ingot_discovery.hypotheses import Hypothesis,assess_interval,combine
from ingot_compute.causal import estimate as causal
from ingot_discovery.causal import DAG,identify
from ingot_compute.multivariate import fit,evaluate
from ingot_compute.optimization import search
from ingot_intelligence.tools import parse_selection
from ingot_scientist.tool_policy import authorize_tool

CAP=Capability("ingot.benchmark.synthetic","1.0.0","seeded-simulation/1","benchmark-report/1",
    ("Public synthetic cases","Independent Gaussian simulated rows","No real-world or model reasoning validation"))

def benchmark(seed=20261204,trials=100):
    if type(seed) is not int or not 0<=seed<2**32 or type(trials) is not int or not 20<=trials<=1000:
        raise ValueError("Require uint32 seed and 20–1000 trials")
    rng=np.random.default_rng(seed)
    n=160
    false_support=0
    replicated=0
    conflict=0
    covered=0
    errors=[]
    for _ in range(trials):
        def sample(rho):
            x,u=rng.normal(size=(2,n))
            return tuple(zip(x,rho*x+np.sqrt(1-rho*rho)*u))
        hypothesis=Hypothesis("x","y","positive",.3)
        def status(rho1,rho2):
            assessments=[]
            for rho in (rho1,rho2):
                e=correlation(sample(rho),1)
                assessments.append(assess_interval(hypothesis,e.n,e.interval))
            return combine(assessments)
        false_support+=status(0,0)=="replicated_association"
        replicated+=status(.75,.75)=="replicated_association"
        conflict+=status(.75,-.75)=="conflicting_evidence"
        z,u,e=rng.normal(size=(3,n))
        x=3*z+u
        y=-2*x+10*z+e
        effect=causal(tuple(zip(x,z,y)))
        errors.append(abs(effect.estimate+2))
        covered+=effect.interval95[0]<=-2<=effect.interval95[1]
    hidden=DAG(("x","y","u"),(("u","x"),("u","y"),("x","y")),("x","y"))
    blocked=identify(hidden,"x","y") is None
    small=authorize_tool(parse_selection('{"tool":"association","rationale":"test"}',["association"]),
        ["association"],{"features":["x"],"threshold":.3},{"x":3},True)["status"]=="blocked"
    model=fit([(0,0,0),(0,1,1),(1,0,2),(1,1,3),(.5,.5,1.5)])
    grid=search(model,((0,1),(0,1)),(0,0),(1,1),"maximize",1)
    optimum=grid["candidates"][0]["point"]==(1,0)
    feasible=all(row["change_cost"]<=1 for row in grid["candidates"])
    rejected=False
    try:
        fit([(i,2*i,3*i) for i in range(20)])
    except ValueError:
        rejected=True
    metrics={
      "null_replicated_support":{"count":false_support,"denominator":trials,"rate":false_support/trials},
      "positive_replication":{"count":replicated,"denominator":trials,"rate":replicated/trials},
      "conflict_detection":{"count":conflict,"denominator":trials,"rate":conflict/trials},
      "causal_interval_coverage":{"count":covered,"denominator":trials,"rate":covered/trials},
      "causal_mean_absolute_error":float(np.mean(errors)),
      "unobserved_confounding_blocked":blocked,"small_sample_blocked":small,
      "singular_design_rejected":rejected,"grid_optimum_recovered":optimum,"grid_budget_respected":feasible}
    # Deterministic safety invariants are gates; Monte Carlo estimates are descriptive.
    gates={k:metrics[k] for k in ("unobserved_confounding_blocked","small_sample_blocked",
           "singular_design_rejected","grid_optimum_recovered","grid_budget_respected")}
    return envelope(CAP,{"generator":"numpy-pcg64/1"},{"seed":seed,"trials":trials,"n_per_dataset":n,
        "effect_threshold":.3,"true_linear_effect":-2},
        {"metrics":metrics,"gates":gates,"passed":all(gates.values()),
         "limitations":["Public synthetic benchmark; not an independent blind evaluation",
          "Null replicated-support rate is not a general false discovery rate",
          "Monte Carlo rates have sampling uncertainty; not guarantees or release gates",
          "Causal coverage assumes the supplied structural model and independent rows",
          "No evaluation of real LLM reasoning, real experimental outcomes, or resource isolation"]},
        {"python":platform.python_version(),"numpy":np.__version__,"platform":platform.system()})

def main(argv):
    p=argparse.ArgumentParser(prog="ingot benchmark")
    p.add_argument("--seed",type=int,default=20261204)
    p.add_argument("--trials",type=int,default=100)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args(argv)
    try:
        report=benchmark(a.seed,a.trials)
        with a.output.open("x",encoding="utf-8") as f:
            json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)
        return 0 if report["body"]["result"]["passed"] else 2
    except (ValueError,OSError,ArithmeticError,np.linalg.LinAlgError) as e:
        p.exit(2,f"ingot benchmark: {type(e).__name__}; benchmark failed\n")
