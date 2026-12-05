"""Durable local queue. Only queued work is automatically claimed."""
import json
from datetime import datetime, timezone
from uuid import uuid4

def now():
    return datetime.now(timezone.utc).isoformat()

def setup(db):
    db.execute("""CREATE TABLE IF NOT EXISTS research_jobs (
        id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id),
        state TEXT NOT NULL, inputs TEXT NOT NULL, created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL, result TEXT, error TEXT)""")

def enqueue(store,key,inputs):
    with store.connection() as db:
        setup(db)
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT 1 FROM deleted_projects WHERE id=?", (key,)).fetchone():
            raise ValueError("项目已删除")
        encoded=json.dumps(inputs,sort_keys=True)
        existing=db.execute("SELECT id FROM research_jobs WHERE project_id=? AND inputs=? AND state IN ('queued','running')",(key,encoded)).fetchone()
        if existing:
            return existing[0]
        if db.execute("SELECT COUNT(*) FROM research_jobs WHERE state IN ('queued','running')").fetchone()[0]>=100:
            raise ValueError("Research queue is full")
        identity=uuid4().hex
        stamp=now()
        db.execute("INSERT INTO research_jobs VALUES (?,?,?,?,?,?,NULL,NULL)",(identity,key,"queued",encoded,stamp,stamp))
        return identity

def list_jobs(store,key):
    with store.connection() as db:
        setup(db)
        db.row_factory=__import__("sqlite3").Row
        rows=db.execute("SELECT * FROM research_jobs WHERE project_id=? ORDER BY rowid DESC LIMIT 100",(key,))
        return [{**dict(r),"inputs":json.loads(r["inputs"]),"result":json.loads(r["result"]) if r["result"] else None} for r in rows]

def cancel(store,key,identity):
    with store.connection() as db:
        setup(db)
        return db.execute("UPDATE research_jobs SET state='cancelled',updated_at=? WHERE project_id=? AND id=? AND state='queued'",(now(),key,identity)).rowcount==1

def work_one(store,execute):
    with store.connection() as db:
        setup(db)
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT 1 FROM research_jobs WHERE state='running'").fetchone():
            return False
        row=db.execute("SELECT id,project_id,inputs FROM research_jobs WHERE state='queued' ORDER BY rowid LIMIT 1").fetchone()
        if row is None:
            return False
        identity,key,inputs=row
        db.execute("UPDATE research_jobs SET state='running',updated_at=? WHERE id=?",(now(),identity))
    try:
        result=execute(key,json.loads(inputs))
        encoded=json.dumps(result,allow_nan=False)
        state="completed" if result.get("status")=="completed" else "failed"
        error=None if state=="completed" else "Workflow did not complete; inspect checkpoints"
    except Exception:
        state,encoded,error="failed",None,"Research execution failed; inspect inputs and checkpoints"
    with store.connection() as db:
        db.execute("UPDATE research_jobs SET state=?,result=?,error=?,updated_at=? WHERE id=? AND state='running'",(state,encoded,error,now(),identity))
    return True


def interrupt(store,key,identity):
    """Release an abandoned queue claim; never modify scientific checkpoints."""
    with store.connection() as db:
        setup(db)
        return db.execute("UPDATE research_jobs SET state='interrupted',error=?,updated_at=? WHERE project_id=? AND id=? AND state='running'",
                          ("Abandoned queue claim released; runtime checkpoints retained",now(),key,identity)).rowcount==1
