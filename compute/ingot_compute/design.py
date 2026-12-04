"""Bounded exact two-level full-factorial design with randomized run order."""
from itertools import product
import math
import random
from ingot_core.artifacts import Capability

CAPABILITY=Capability("ingot.compute.factorial_design","1.0.0","two-level-design/1","randomized-design/1",
    ("Researcher-provided feasible factor combinations","Independent experimental units",
     "No physical execution or safety certification"))

def design(levels,replicates,seed,cost_per_run,budget):
    levels=tuple(tuple(pair) for pair in levels)
    if not 1<=len(levels)<=8:
        raise ValueError("Require 1–8 factors")
    for pair in levels:
        if len(pair)!=2 or any(type(v) not in (int,float) or not math.isfinite(v) for v in pair) or pair[0]>=pair[1]:
            raise ValueError("Each factor requires two ordered finite levels")
    if type(replicates) is not int or not 2<=replicates<=20:
        raise ValueError("Require 2–20 independent replicates per combination")
    if type(seed) is not int or not 0<=seed<2**32:
        raise ValueError("Invalid randomization seed")
    if any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in (cost_per_run,budget)):
        raise ValueError("Invalid costs")
    combinations=tuple(product(*levels))
    n=len(combinations)*replicates
    cost=n*cost_per_run
    if not math.isfinite(cost) or cost>budget:
        return {"status":"budget_insufficient","required_runs":n,"estimated_cost":cost if math.isfinite(cost) else None,"runs":[]}
    rows=[{"levels":point,"replicate":i+1} for point in combinations for i in range(replicates)]
    random.Random(seed).shuffle(rows)
    runs=[{"run_id":f"run-{i+1:04d}","order":i+1,**row} for i,row in enumerate(rows)]
    return {"status":"designed","required_runs":n,"estimated_cost":cost,"runs":runs,
            "factorial_combinations":len(combinations),"pure_error_df":n-len(combinations)}
