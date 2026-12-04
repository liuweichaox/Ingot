"""Local knowledge import, review and query commands."""
import argparse
import json
from pathlib import Path
from ingot_knowledge import Source,Evidence,Claim,Review,Snapshot,retrieve
from ingot_knowledge.storage import load_json,read_snapshot,write_snapshot

def main(argv):
    p=argparse.ArgumentParser(prog="ingot knowledge")
    sub=p.add_subparsers(dest="action",required=True)
    imp=sub.add_parser("import")
    imp.add_argument("--input",type=Path,required=True)
    imp.add_argument("--output",type=Path,required=True)
    rev=sub.add_parser("review")
    for key in ("input","output"):
        rev.add_argument("--"+key,type=Path,required=True)
    rev.add_argument("--claim",required=True)
    rev.add_argument("--reviewer",required=True)
    rev.add_argument("--decision",choices=("accepted","rejected","withdrawn"),required=True)
    rev.add_argument("--rationale",required=True)
    q=sub.add_parser("query")
    q.add_argument("--input",type=Path,required=True)
    q.add_argument("--query",required=True)
    q.add_argument("--output",type=Path,required=True)
    q.add_argument("--limit",type=int,default=10)
    a=p.parse_args(argv)
    try:
        if a.action=="import":
            obj=load_json(a.input)
            if set(obj)!={"sources","claims"}:
                raise ValueError("Import accepts only sources and pending claims")
            sources={key:Source(**value) for key,value in obj["sources"].items()}
            claims=[]
            for c in obj["claims"]:
                evidence=tuple(Evidence(sources[e["source"]].id,e["location"],e["relation"],e["note"]) for e in c["evidence"])
                claims.append(Claim(c["statement"],c["scope"],c["limitations"],evidence,tuple(c.get("tags",[]))))
            snapshot=Snapshot(tuple(sources.values()),tuple(claims))
            write_snapshot(a.output,snapshot)
            print(json.dumps({"snapshot_id":snapshot.id,"claims":[{"id":c.id,"status":"pending"} for c in snapshot.claims]}))
        elif a.action=="review":
            snapshot=read_snapshot(a.input).append_review(Review(a.claim,a.reviewer,a.decision,a.rationale))
            write_snapshot(a.output,snapshot)
            print(snapshot.id)
        else:
            report=retrieve(read_snapshot(a.input),a.query,a.limit)
            with a.output.open("x",encoding="utf-8") as f:
                json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)
    except (ValueError,OSError,KeyError,TypeError,AttributeError) as e:
        p.exit(2,f"ingot knowledge: {type(e).__name__}; operation failed\n")
    return 0
