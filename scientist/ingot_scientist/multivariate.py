"""Frozen complete-case regression comparison and conditional diagnostics."""
from dataclasses import asdict
import platform
from ingot_core.artifacts import envelope

def analyze(train,test,features,fit,evaluate,diagnostics,capability,environment):
    features=tuple(features)
    if not features or len(set(features))!=len(features):
        raise ValueError("Choose unique features")
    if train.schema.digest!=test.schema.digest:
        raise ValueError("Schema mismatch")
    if train.ref==test.ref or set(train.ids)&set(test.ids):
        raise ValueError("Training and validation observations overlap")
    names=[v.name for v in train.schema.variables]
    allowed={v.name for v in train.schema.variables if v.role=="feature"}
    if not set(features)<=allowed:
        raise ValueError("Unknown feature")
    response=next(v.name for v in train.schema.variables if v.role=="response")
    indices=[names.index(v) for v in (*features,response)]
    def complete(table):
        return tuple(tuple(row[i] for i in indices) for row in table.rows if all(row[i] is not None for i in indices))
    a,b=complete(train),complete(test)
    model=fit(a)
    full=evaluate(model,b)
    comparisons=[]
    for i,feature in enumerate(features):
        aa=tuple((row[i],row[-1]) for row in a)
        bb=tuple((row[i],row[-1]) for row in b)
        comparisons.append({"feature":feature,"validation":evaluate(fit(aa),bb)})
    diag=[{"feature":name,**value} for name,value in zip(features,diagnostics(a))]
    return envelope(capability,
        {"train_snapshot":train.snapshot_id,"validation_snapshot":test.snapshot_id,
         "train_raw_sha256":train.ref.sha256,"validation_raw_sha256":test.ref.sha256,"schema_sha256":train.schema.digest,
         "train_excluded":len(train.rows)-len(a),"validation_excluded":len(test.rows)-len(b)},
        {"features":features,"response":response},
        {"model":asdict(model),"training":evaluate(model,a),"validation":full,"single_feature_comparisons":comparisons,
         "training_diagnostics":diag,"limitations":["Conditional association does not identify causation or prove confounding",
         "Controls are user selected; mediators and colliders may introduce bias",
         "All comparisons use the same complete cases; do not select a final model on this holdout",
         "No coefficient inference or prediction intervals; disjoint IDs do not establish independence"]},
        {"python":platform.python_version(),**environment})
