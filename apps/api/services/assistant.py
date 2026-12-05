"""Explicit opt-in model requests with bounded, reviewed research context."""
import os
from pydantic import BaseModel, Field
from ingot_intelligence import Session
from ingot_intelligence.http_model import ChatModel
from ingot_scientist.planning import authorize
from ingot_core.artifacts import canonical_json

class Suggestion(BaseModel):
    dataset_id: str
    question: str = Field(min_length=1,max_length=2000)
    threshold: float = Field(gt=0,lt=1,default=0.3)
    include_knowledge: bool = False
    consent: bool = False

def settings():
    return {"configured": all(os.environ.get(k) for k in ("INGOT_MODEL_ENDPOINT","INGOT_MODEL_NAME","INGOT_MODEL_API_KEY")),
            "model":os.environ.get("INGOT_MODEL_NAME",""),"scope":"local-single-user",
            "max_output_tokens":512,"automatic_execution":False}

def model():
    return ChatModel(os.environ["INGOT_MODEL_ENDPOINT"],os.environ["INGOT_MODEL_NAME"],os.environ["INGOT_MODEL_API_KEY"])

def suggest(request,dataset,snapshot):
    from ingot_knowledge import retrieve
    features=tuple(v["name"] for v in dataset["variables"] if v["role"]=="feature")
    context={"source_kind":dataset["source_kind"],"variables":dataset["variables"],"row_count":dataset["row_count"]}
    if request.include_knowledge:
        hits=retrieve(snapshot,request.question,5)
        context["knowledge_snapshot_id"]=snapshot.id
        context["knowledge"]=[]
        for hit in hits["matches"]:
            context["knowledge"].append(hit)
            if len(canonical_json(context))>15000:
                context["knowledge"].pop()
                break
    result=Session(model(),max_calls=1,max_output_tokens=512).propose(request.question,features,context)
    return {**result,"authorization":authorize(result["proposal"],features,request.threshold),
            "context":context,"question":request.question,"dataset_id":dataset["id"]}
