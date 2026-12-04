"""Multivariate least squares and conditional association via NumPy SVD."""
from dataclasses import dataclass
import numpy as np
from ingot_core.artifacts import Capability

CAPABILITY=Capability("ingot.compute.multivariate_ols","1.0.0","finite-feature-matrix/1","ols-diagnostics/1",
    ("Prespecified linear model with intercept","Complete cases","No causal interpretation"))

@dataclass(frozen=True,slots=True)
class Model:
    intercept: float
    coefficients: tuple[float,...]
    training_mean: float
    n: int
    condition_number: float
    minimum: tuple[float,...]
    maximum: tuple[float,...]

def arrays(rows):
    a=np.asarray(rows,dtype=float)
    if a.ndim!=2 or a.shape[1]<2 or not np.isfinite(a).all():
        raise ValueError("Expected finite feature matrix and response")
    return a[:,:-1],a[:,-1]

def fit(rows):
    x,y=arrays(rows)
    n,p=x.shape
    if n<=p+1:
        raise ValueError("Insufficient residual degrees of freedom")
    center=x.mean(axis=0)
    scale=x.std(axis=0)
    if np.any(scale==0) or not np.isfinite(scale).all():
        raise ValueError("Constant or numerically invalid predictor")
    design=np.column_stack((np.ones(n),(x-center)/scale))
    beta,_,rank,s=np.linalg.lstsq(design,y,rcond=None)
    condition=float(s[0]/s[-1]) if s[-1]>0 else float("inf")
    if rank!=p+1 or condition>1e8:
        raise ValueError("Rank deficient or severely ill-conditioned design")
    coef=beta[1:]/scale
    intercept=float(beta[0]-center@coef)
    if not np.isfinite(coef).all() or not np.isfinite(intercept):
        raise ValueError("Nonfinite model")
    return Model(intercept,tuple(map(float,coef)),float(y.mean()),n,condition,
                 tuple(map(float,x.min(axis=0))),tuple(map(float,x.max(axis=0))))

def evaluate(model,rows):
    x,y=arrays(rows)
    if x.shape[1]!=len(model.coefficients) or len(y)<2:
        raise ValueError("Invalid evaluation dimensions")
    errors=y-(model.intercept+x@np.asarray(model.coefficients))
    baseline=y-model.training_mean
    out={"n":len(y),"mae":float(np.mean(np.abs(errors))),"rmse":float(np.linalg.norm(errors)/np.sqrt(len(y))),
         "training_mean_baseline_rmse":float(np.linalg.norm(baseline)/np.sqrt(len(y))),
         "outside_training_range":int(np.any((x<model.minimum)|(x>model.maximum),axis=1).sum())}
    if not all(np.isfinite(v) for v in out.values()):
        raise ValueError("Nonfinite evaluation metric")
    return out

def diagnostics(rows):
    x,y=arrays(rows)
    n,p=x.shape
    if n<=p+1:
        raise ValueError("Insufficient observations")
    def corr(a,b):
        if np.std(a)==0 or np.std(b)==0:
            return None
        v=float(np.corrcoef(a,b)[0,1])
        return max(-1.,min(1.,v)) if np.isfinite(v) else None
    results=[]
    for i in range(p):
        controls=np.delete(x,i,axis=1)
        if controls.shape[1]:
            scale=controls.std(axis=0)
            if np.any(scale==0):
                raise ValueError("Constant control")
            design=np.column_stack((np.ones(n),(controls-controls.mean(axis=0))/scale))
        else:
            design=np.ones((n,1))
        def residual(v):
            beta=np.linalg.lstsq(design,v,rcond=None)[0]
            e=v-design@beta
            return None if np.linalg.norm(e)<=1e-12*max(np.linalg.norm(v-v.mean()),1e-300) else e
        rx,ry=residual(x[:,i]),residual(y)
        raw=corr(x[:,i],y)
        partial=corr(rx,ry) if rx is not None and ry is not None else None
        vif=None if rx is None else float(np.sum((x[:,i]-x[:,i].mean())**2)/np.sum(rx**2))
        if vif is not None and not np.isfinite(vif):
            vif=None
        results.append({"marginal_r":raw,"partial_r":partial,"vif":vif,
                        "sign_reversal":raw is not None and partial is not None and raw*partial<0})
    return results
