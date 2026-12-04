"""Strict structured selection of one preauthorized scientific tool."""
from dataclasses import dataclass
import json

@dataclass(frozen=True,slots=True)
class Selection:
    tool: str
    rationale: str

def parse_selection(text,allowed):
    if not isinstance(text,str) or len(text.encode("utf-8"))>8192:
        raise ValueError("Invalid tool proposal size")
    def unique(pairs):
        out={}
        for k,v in pairs:
            if k in out:
                raise ValueError("Duplicate proposal field")
            out[k]=v
        return out
    obj=json.loads(text,object_pairs_hook=unique)
    if not isinstance(obj,dict) or set(obj)!={"tool","rationale"}:
        raise ValueError("Expected tool and rationale only")
    if not isinstance(obj["tool"],str) or obj["tool"] not in {*allowed,"stop"}:
        raise ValueError("Tool is not authorized")
    if not isinstance(obj["rationale"],str) or not obj["rationale"].strip() or len(obj["rationale"])>1000:
        raise ValueError("Invalid rationale")
    return Selection(obj["tool"],obj["rationale"])
