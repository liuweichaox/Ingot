"""Explicit opt-in model requests with bounded, reviewed research context."""
import os
from pydantic import BaseModel, Field
from ingot_intelligence import Session
from ingot_intelligence.http_model import ChatModel
from ingot_scientist.planning import authorize
from ingot_core.artifacts import canonical_json

MODEL_SETTINGS = ("INGOT_MODEL_ENDPOINT", "INGOT_MODEL_NAME", "INGOT_MODEL_API_KEY")
MAX_OUTPUT_TOKENS = 512

class Suggestion(BaseModel):
    dataset_id: str
    question: str = Field(min_length=1,max_length=2000)
    threshold: float = Field(gt=0,lt=1,default=0.3)
    include_knowledge: bool = False
    consent: bool = False

def settings():
    fields = {name: bool(os.environ.get(name, "").strip()) for name in MODEL_SETTINGS}
    status = "missing"
    if all(fields.values()):
        try:
            model()
        except ValueError:
            status = "invalid"
        else:
            status = "configured"
    return {"configured": status == "configured", "status": status, "fields": fields,
            "model": os.environ.get("INGOT_MODEL_NAME", ""), "scope": "local-single-user",
            "max_output_tokens": MAX_OUTPUT_TOKENS, "automatic_execution": False}


def test_connection():
    # Send fixed test text only. This probe exercises the same adapter and
    # response validation as the research assistant.
    Session(model(), max_calls=1, max_output_tokens=MAX_OUTPUT_TOKENS).propose(
        "Connection check using synthetic content. Return a stop proposal with no features.",
        ("test_feature",),
        {},
    )
    return {"status": "reachable"}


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
    result=Session(model(),max_calls=1,max_output_tokens=MAX_OUTPUT_TOKENS).propose(request.question,features,context)
    return {**result,"authorization":authorize(result["proposal"],features,request.threshold),
            "context":context,"question":request.question,"dataset_id":dataset["id"]}
