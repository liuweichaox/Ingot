"""Allowlisted research proposals and strict parsing."""
from dataclasses import dataclass
import json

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
