"""Provider-neutral, bounded research proposal interface. Proposals are not evidence."""
from dataclasses import dataclass,asdict
from typing import Protocol
import json
import math
from ingot_core.artifacts import canonical_json

@dataclass(frozen=True,slots=True)
class ModelRequest:
    question: str
    features: tuple[str,...]
    maximum_output_tokens: int
    context: dict | None = None

@dataclass(frozen=True,slots=True)
class ModelResponse:
    text: str
    model: str
    output_tokens: int | None = None

class Model(Protocol):
    def propose(self,request: ModelRequest) -> ModelResponse: ...

@dataclass(frozen=True,slots=True)
class Proposal:
    action: str
    features: tuple[str,...]
    rationale: str

def parse_proposal(text,allowed_features):
    if not isinstance(text,str) or len(text.encode("utf-8"))>16384:
        raise ValueError("Model response exceeds size limit")
    def unique(pairs):
        obj={}
        for k,v in pairs:
            if k in obj:
                raise ValueError("Duplicate JSON key")
            obj[k]=v
        return obj
    value=json.loads(text,object_pairs_hook=unique)
    if not isinstance(value,dict) or set(value)!={"action","features","rationale"}:
        raise ValueError("Invalid proposal fields")
    action,features,rationale=value["action"],value["features"],value["rationale"]
    if action not in ("discover","stop"):
        raise ValueError("Action is not allowlisted")
    if not isinstance(features,list) or any(not isinstance(f,str) for f in features):
        raise ValueError("Features must be strings")
    if len(features)>100 or len(set(features))!=len(features) or not set(features)<=set(allowed_features):
        raise ValueError("Unauthorized or duplicate features")
    if (action=="discover" and not features) or (action=="stop" and features):
        raise ValueError("Action/feature mismatch")
    if not isinstance(rationale,str) or not rationale.strip() or len(rationale)>2000:
        raise ValueError("Invalid rationale")
    return Proposal(action,tuple(features),rationale)

class Session:
    """In-memory call accounting; count attempts before invocation, including failures."""
    def __init__(self,model,max_calls=1,max_output_tokens=512):
        if type(max_calls) is not int or not 1<=max_calls<=10 or type(max_output_tokens) is not int or not 1<=max_output_tokens<=2048:
            raise ValueError("Invalid reasoning budget")
        self.model=model
        self.max_calls=max_calls
        self.max_output_tokens=max_output_tokens
        self.calls=0

    def propose(self,question,features,context=None):
        if self.calls>=self.max_calls:
            raise ValueError("Reasoning call budget exhausted")
        if not isinstance(question,str) or not question.strip() or len(question)>2000:
            raise ValueError("Invalid research question")
        features=tuple(features)
        if not features or len(features)>100 or any(not isinstance(f,str) or not f.strip() or len(f)>128 for f in features) or len(set(features))!=len(features):
            raise ValueError("Invalid feature scope")
        if context is not None and (not isinstance(context,dict) or len(canonical_json(context))>16384):
            raise ValueError("Invalid or oversized model context")
        self.calls+=1
        response=self.model.propose(ModelRequest(question,features,self.max_output_tokens,context))
        if response.output_tokens is not None and (type(response.output_tokens) is not int or not 0<=response.output_tokens<=self.max_output_tokens):
            raise ValueError("Reported output token budget exceeded")
        if not isinstance(response.model,str) or not response.model.strip() or len(response.model)>256:
            raise ValueError("Invalid model identity")
        proposal=parse_proposal(response.text,features)
        return {"proposal":asdict(proposal),"model":response.model,"reported_output_tokens":response.output_tokens,
                "calls":self.calls,"scientific_evidence":False}

class ReplayModel:
    """Deterministic offline adapter for tests and explicitly supplied model proposals."""
    def __init__(self,text):
        self.text=text

    def propose(self,request):
        return ModelResponse(self.text,"offline-replay/1")
