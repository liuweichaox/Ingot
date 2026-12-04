"""Orchestrate a frozen, prespecified competing-hypothesis study via ports."""
from dataclasses import asdict
import platform
from ingot_core.artifacts import envelope

def discover(exploration,validation,features,threshold,hypothesis_factory,estimate,assess,combine,capability):
    features=tuple(features)
    if not features or len(set(features))!=len(features) or len(features)>1000:
        raise ValueError("Choose 1–1000 unique features")
    if exploration.schema.digest!=validation.schema.digest:
        raise ValueError("Schema mismatch")
    if exploration.ref==validation.ref or set(exploration.ids)&set(validation.ids):
        raise ValueError("Exploration and validation observations overlap")
    names=[v.name for v in exploration.schema.variables]
    response=next(v.name for v in exploration.schema.variables if v.role=="response")
    permitted={v.name for v in exploration.schema.variables if v.role=="feature"}
    if not set(features)<=permitted:
        raise ValueError("Every selected variable must be a schema feature")
    family_size=len(features)
    hypotheses=[]
    for feature in features:
        xi,yi=names.index(feature),names.index(response)
        stages=[]
        for label,table in (("exploration",exploration),("validation",validation)):
            pairs=tuple((row[xi],row[yi]) for row in table.rows if row[xi] is not None and row[yi] is not None)
            e=estimate(pairs,family_size)
            stages.append({"stage":label,"snapshot":table.snapshot_id,"excluded":len(table.rows)-len(pairs),"estimate":asdict(e)})
        for kind in ("positive","negative","negligible"):
            hypothesis=hypothesis_factory(feature,response,kind,threshold)
            assessments=[assess(hypothesis,s["estimate"]["n"],s["estimate"]["interval"]) for s in stages]
            hypotheses.append({"id":hypothesis.identifier,"hypothesis":asdict(hypothesis),
                "region":hypothesis.region,"evidence":[{**stage,"assessment":asdict(a)} for stage,a in zip(stages,assessments)],
                "outcome":combine(assessments)})
    return envelope(capability,
        {"exploration":{"snapshot":exploration.snapshot_id,"raw_sha256":exploration.ref.sha256},
         "validation":{"snapshot":validation.snapshot_id,"raw_sha256":validation.ref.sha256},
         "schema_sha256":exploration.schema.digest},
        {"features":features,"threshold":threshold,"alpha_per_dataset":0.05,"family_size":family_size,"minimum_n":8},
        {"hypotheses":hypotheses,
         "limitations":["Association regions are not causal or mechanistic claims",
                        "Bonferroni covers the prespecified feature family within each dataset; no joint two-dataset coverage claim",
                        "Disjoint observation IDs cannot establish independence",
                        "Threshold and feature choices must be fixed before examining the holdout",
                        "Complete-case selection, confounding and nonnormal sampling may affect results",
                        "No discovery guarantee; independent scientific review remains necessary"]},
        {"python":platform.python_version(),"implementation":platform.python_implementation(),"platform":platform.system()})
