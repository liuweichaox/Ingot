"""Portable integrity-checked immutable JSON knowledge snapshots."""
import json
from pathlib import Path
from ingot_core.artifacts import canonical_json,digest
from . import Source,Evidence,Claim,Review,Snapshot

def unique(pairs):
    obj={}
    for k,v in pairs:
        if k in obj:
            raise ValueError("Duplicate JSON key")
        obj[k]=v
    return obj

def load_json(path):
    raw=Path(path).read_bytes()
    if len(raw)>10_000_000:
        raise ValueError("Knowledge file exceeds 10 MB")
    return json.loads(raw,object_pairs_hook=unique)

def from_body(body):
    if set(body)!={"schema","sources","claims","reviews"} or body["schema"]!="knowledge-snapshot/1":
        raise ValueError("Unsupported knowledge snapshot schema")
    return Snapshot(tuple(Source(**s) for s in body["sources"]),
        tuple(Claim(c["statement"],c["scope"],c["limitations"],
                    tuple(Evidence(**e) for e in c["evidence"]),tuple(c["tags"])) for c in body["claims"]),
        tuple(Review(**r) for r in body["reviews"]))

def read_snapshot(path):
    obj=load_json(path)
    if not isinstance(obj,dict) or set(obj)!={"sha256","body"} or obj["sha256"]!=digest(obj["body"]):
        raise ValueError("Knowledge snapshot integrity mismatch")
    snapshot=from_body(obj["body"])
    if snapshot.id!=obj["sha256"]:
        raise ValueError("Noncanonical knowledge snapshot")
    return snapshot

def write_snapshot(path,snapshot):
    payload=canonical_json({"sha256":snapshot.id,"body":snapshot.body()})
    with Path(path).open("xb") as f:
        f.write(payload+b"\n")
