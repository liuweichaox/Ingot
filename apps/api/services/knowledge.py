"""Project-scoped immutable knowledge snapshots."""
import json
from typing import Literal
from pydantic import BaseModel, Field
from ingot_knowledge import Source, Evidence, Claim, Review, Snapshot, retrieve
from ingot_knowledge.storage import from_body

class Entry(BaseModel):
    title: str
    locator: str
    version: str
    kind: Literal["literature","dataset","computation","protocol","synthetic"]
    statement: str
    scope: str
    limitations: str
    location: str
    relation: Literal["supports","contradicts","context"]
    note: str
    tags: list[str] = Field(default_factory=list, max_length=30)
    expected: str

class ReviewEntry(BaseModel):
    claim_id: str
    reviewer: str
    decision: Literal["accepted","rejected","withdrawn"]
    rationale: str
    expected: str

class Search(BaseModel):
    query: str = Field(min_length=1,max_length=2000)

def _legacy_schema(db):
    columns = {column[1] for column in db.execute("PRAGMA table_info(knowledge_snapshots)")}
    return "sha" not in columns and {"version", "sha256", "created_at"} <= columns


def current(db,key):
    db.execute("CREATE TABLE IF NOT EXISTS knowledge_snapshots (project_id TEXT NOT NULL REFERENCES projects(id), sha TEXT NOT NULL, body TEXT NOT NULL, PRIMARY KEY(project_id,sha))")
    query = (
        "SELECT sha256,body FROM knowledge_snapshots WHERE project_id=? ORDER BY version DESC LIMIT 1"
        if _legacy_schema(db)
        else "SELECT sha,body FROM knowledge_snapshots WHERE project_id=? ORDER BY rowid DESC LIMIT 1"
    )
    row = db.execute(query, (key,)).fetchone()
    if row is None:
        return Snapshot((),())
    snapshot=from_body(json.loads(row[1]))
    if snapshot.id!=row[0]:
        raise ValueError("Knowledge snapshot integrity mismatch")
    return snapshot

def view(snapshot):
    return {"snapshot_id":snapshot.id,"sources":[{"id":s.id,**body} for s,body in zip(snapshot.sources,snapshot.body()["sources"])],
            "claims":[{"id":c.id,"status":snapshot.status(c.id),**body} for c,body in zip(snapshot.claims,snapshot.body()["claims"])],
            "reviews":snapshot.body()["reviews"]}

def change(store,key,request):
    with store.connection() as db:
        db.execute("BEGIN IMMEDIATE")
        old=current(db,key)
        if old.id!=request.expected:
            raise RuntimeError("Knowledge snapshot changed; refresh before editing")
        if isinstance(request,Entry):
            source=Source(request.title,request.locator,request.version,request.kind)
            claim=Claim(request.statement,request.scope,request.limitations,
                        (Evidence(source.id,request.location,request.relation,request.note),),tuple(request.tags))
            sources=old.sources if source in old.sources else (*old.sources,source)
            new=Snapshot(sources,(*old.claims,claim),old.reviews)
        else:
            new=old.append_review(Review(request.claim_id,request.reviewer,request.decision,request.rationale))
        body = json.dumps(new.body(), ensure_ascii=False)
        if _legacy_schema(db):
            db.execute(
                """INSERT INTO knowledge_snapshots (project_id, version, sha256, body, created_at)
                   SELECT ?, COALESCE(MAX(version), 0) + 1, ?, ?, CURRENT_TIMESTAMP
                   FROM knowledge_snapshots WHERE project_id = ?""",
                (key, new.id, body, key),
            )
        else:
            db.execute(
                "INSERT INTO knowledge_snapshots (project_id, sha, body) VALUES (?, ?, ?)",
                (key, new.id, body),
            )
        return view(new)
