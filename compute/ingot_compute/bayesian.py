"""Fixed-hyperparameter Gaussian process and cost-aware single-step acquisition."""
import math
import numpy as np
from ingot_core.artifacts import Capability
from .multivariate import arrays

CAPABILITY=Capability("ingot.compute.gaussian_process_acquisition","1.0.0",
    "finite-gp-candidates/1","bayesian-proposal/1",
    ("RBF covariance and Gaussian independent observation noise",
     "Fixed researcher-specified standardized hyperparameters",
     "Latent predictive uncertainty is conditional on the model"))

def recommend(rows,candidates,costs,budget,direction,acquisition,length_scale,noise,beta,xi):
    x,y=arrays(rows)
    if not 5<=len(x)<=500 or not 1<=x.shape[1]<=8:
        raise ValueError("GP supports 5–500 observations and 1–8 factors")
    p=np.asarray(candidates,dtype=float)
    if p.ndim!=2 or p.shape[1]!=x.shape[1] or not 1<=len(p)<=10000 or not np.isfinite(p).all():
        raise ValueError("Invalid candidate matrix")
    if len({tuple(v) for v in p})!=len(p):
        raise ValueError("Duplicate candidate")
    if np.any(p<x.min(axis=0)) or np.any(p>x.max(axis=0)):
        raise ValueError("Candidate outside observed marginal range")
    if len(costs)!=len(p) or any(type(v) not in (float,int) or not math.isfinite(v) or v<=0 for v in costs):
        raise ValueError("Positive finite costs required")
    if direction not in ("maximize","minimize") or acquisition not in ("ei","ucb"):
        raise ValueError("Invalid direction or acquisition")
    if any(type(v) not in (int,float) or not math.isfinite(v) for v in (budget,length_scale,noise,beta,xi)):
        raise ValueError("Invalid numeric parameter")
    if budget<0 or not .05<=length_scale<=10 or not 1e-4<=noise<=2 or not 0<=beta<=20 or not 0<=xi<=2:
        raise ValueError("Parameter outside supported bounds")
    center=x.mean(axis=0)
    scale=x.std(axis=0)
    ymean=float(y.mean())
    yscale=float(y.std())
    if np.any(scale<=0) or yscale<=0 or not np.isfinite(scale).all() or not math.isfinite(yscale):
        raise ValueError("Constant or invalid training variable")
    x=(x-center)/scale
    z=(p-center)/scale
    sign=1 if direction=="maximize" else -1
    target=sign*(y-ymean)/yscale
    def kernel(a,b):
        d=np.sum((a[:,None,:]-b[None,:,:])**2,axis=2)
        return np.exp(-.5*d/(length_scale**2))
    k=kernel(x,x)+(noise**2+1e-10)*np.eye(len(x))
    l=np.linalg.cholesky(k)
    alpha=np.linalg.solve(l.T,np.linalg.solve(l,target))
    # Posterior mean at observed sites is a noise-aware incumbent.
    incumbent=float(np.max(kernel(x,x)@alpha))
    eligible=[i for i,c in enumerate(costs) if c<=budget]
    result={"status":"no_affordable_candidate","selected":None,"candidate_count":len(p),
            "affordable_count":len(eligible),"incumbent":ymean+sign*incumbent*yscale,
            "training_count":len(x),"response_scale":yscale}
    ranked=[]
    for start in range(0,len(eligible),256):
        ids=eligible[start:start+256]
        cross=kernel(x,z[ids])
        mu=cross.T@alpha
        v=np.linalg.solve(l,cross)
        variance=1-np.sum(v*v,axis=0)
        if np.any(variance< -1e-7):
            raise ValueError("Invalid posterior covariance")
        sd=np.sqrt(np.maximum(variance,0))
        if not np.isfinite(mu).all() or not np.isfinite(sd).all():
            raise ValueError("Invalid posterior")
        for j,i in enumerate(ids):
            delta=float(mu[j]-incumbent-xi)
            s=float(sd[j])
            if acquisition=="ei":
                if s<1e-12:
                    utility=max(delta,0.)
                else:
                    t=delta/s
                    utility=max(0.,delta*.5*math.erfc(-t/math.sqrt(2))+s*math.exp(-.5*t*t)/math.sqrt(2*math.pi))
                utility*=yscale
            else:
                # Nonnegative improvement over incumbent, not raw UCB/cost.
                utility=max(0.,float(mu[j]+beta*s-incumbent))*yscale
            score=utility/costs[i]
            if not math.isfinite(score):
                raise ValueError("Invalid acquisition score")
            ranked.append({"candidate_index":i,"point":tuple(map(float,p[i])),
                "predicted_mean":ymean+sign*float(mu[j])*yscale,
                "latent_sd":s*yscale,"acquisition_value":utility,"score_per_cost":score,"cost":costs[i]})
    ranked.sort(key=lambda v:(-v["score_per_cost"],v["cost"],v["candidate_index"]))
    if ranked:
        result["status"]="no_positive_acquisition"
        if ranked[0]["acquisition_value"]>0:
            result.update(status="selected",selected=ranked[0])
    result["ranking"]=ranked[:10]
    return result
