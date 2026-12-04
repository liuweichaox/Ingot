"""Greedy cost-aware D-optimal augmentation for a fixed linear model."""
import math
import numpy as np
from ingot_core.artifacts import Capability

CAPABILITY=Capability("ingot.compute.active_design","1.0.0","linear-design-candidates/1","information-ranked-batch/1",
    ("Fixed additive linear model with intercept","Independent equal-variance measurements",
     "Explicit candidate list is not certified physically safe"))

def select(rows,candidates,costs,budget,max_runs):
    x=np.asarray(rows,dtype=float)
    points=np.asarray(candidates,dtype=float)
    if x.ndim!=2 or not 1<=x.shape[1]<=8 or len(x)<=x.shape[1]+1 or not np.isfinite(x).all():
        raise ValueError("Invalid or insufficient training design")
    if points.ndim!=2 or points.shape[1]!=x.shape[1] or not 1<=len(points)<=10000 or not np.isfinite(points).all():
        raise ValueError("Invalid candidate matrix")
    if len({tuple(p) for p in points})!=len(points):
        raise ValueError("Duplicate candidate")
    if len(costs)!=len(points) or any(type(v) not in (int,float) or not math.isfinite(v) or v<=0 for v in costs):
        raise ValueError("Costs must be positive finite values")
    if type(budget) not in (int,float) or not math.isfinite(budget) or budget<0 or type(max_runs) is not int or not 1<=max_runs<=100:
        raise ValueError("Invalid budget or batch limit")
    if np.any(points<x.min(axis=0)) or np.any(points>x.max(axis=0)):
        raise ValueError("Candidate outside marginal observed range")
    center=x.mean(axis=0)
    scale=x.std(axis=0)
    if np.any(scale<=0) or not np.isfinite(scale).all():
        raise ValueError("Constant or invalid factor")
    a=np.column_stack((np.ones(len(x)),(x-center)/scale))
    b=np.column_stack((np.ones(len(points)),(points-center)/scale))
    _,s,vt=np.linalg.svd(a,full_matrices=False)
    if s[-1]<=0 or s[0]/s[-1]>1e6:
        raise ValueError("Rank deficient or ill-conditioned training design")
    information=a.T@a
    initial_logdet=float(np.linalg.slogdet(information)[1])
    remaining=set(range(len(points)))
    selected=[]
    spent=0.
    for _ in range(max_runs):
        eligible=sorted(i for i in remaining if math.fsum((spent,costs[i]))<=budget)
        if not eligible:
            break
        vectors=b[eligible]
        leverage=np.einsum("ij,ji->i",vectors,np.linalg.solve(information,vectors.T))
        if not np.isfinite(leverage).all() or np.any(leverage<0):
            raise ValueError("Invalid information gain")
        gains=np.log1p(leverage)
        scores=gains/np.asarray([costs[i] for i in eligible])
        if not np.isfinite(scores).all():
            raise ValueError("Nonfinite acquisition score")
        j=int(np.argmax(scores))
        i=eligible[j]
        gain=float(gains[j])
        spent=math.fsum((spent,costs[i]))
        selected.append({"candidate_index":i,"point":tuple(map(float,points[i])),
                         "cost":costs[i],"logdet_gain":gain,"gain_per_cost":float(scores[j])})
        information+=np.outer(b[i],b[i])
        remaining.remove(i)
    final_logdet=float(np.linalg.slogdet(information)[1])
    return {"selected":selected,"spent":spent,"budget":budget,"candidate_count":len(points),
            "initial_logdet":initial_logdet,"final_logdet":final_logdet,
            "logdet_gain":final_logdet-initial_logdet,
            "status":"selected" if selected else "no_affordable_candidate"}
