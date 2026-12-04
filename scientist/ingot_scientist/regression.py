"""Frozen training/validation workflow with explicit provenance."""
from dataclasses import asdict
import platform
from ingot_core.artifacts import envelope

def regression_report(training,validation,feature,fit,evaluate,capability):
    if training.schema.digest!=validation.schema.digest:
        raise ValueError("Schema mismatch")
    if training.ref==validation.ref or set(training.ids)&set(validation.ids):
        raise ValueError("Training and validation observations overlap")
    variables=training.schema.variables
    names=[v.name for v in variables]
    if feature not in names or variables[names.index(feature)].role!="feature":
        raise ValueError("Select a schema feature")
    xi=names.index(feature)
    yi=next(i for i,v in enumerate(variables) if v.role=="response")
    def complete(table):
        return tuple((row[xi],row[yi]) for row in table.rows if row[xi] is not None and row[yi] is not None)
    train,test=complete(training),complete(validation)
    model=fit(train)
    metrics=evaluate(model,test)
    return envelope(capability,
        {"training":{"snapshot":training.snapshot_id,"raw_sha256":training.ref.sha256,"excluded":len(training.rows)-len(train)},
         "validation":{"snapshot":validation.snapshot_id,"raw_sha256":validation.ref.sha256,"excluded":len(validation.rows)-len(test)},
         "schema_sha256":training.schema.digest},
        {"feature":feature,"response":names[yi]},
        {"model":asdict(model),"training_metrics":evaluate(model,train),"validation_metrics":metrics,
         "beats_constant_baseline":metrics["rmse"]<metrics["training_mean_baseline_rmse"],
         "limitations":["Predictive baseline only; no causal claim or calibrated prediction interval",
                        "Disjoint IDs do not prove statistical independence",
                        "Complete-case selection may bias performance",
                        "Do not tune on the validation data; use a fresh holdout after changes"]},
        {"python":platform.python_version(),"implementation":platform.python_implementation(),"platform":platform.system()})
