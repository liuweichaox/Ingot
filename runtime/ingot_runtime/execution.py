"""Bounded task attempts and durable SQLite checkpoints.

Only trusted, explicitly registered local handlers may run. This is not a sandbox.
"""
from dataclasses import dataclass,asdict
import json
import sqlite3
from ingot_core.artifacts import canonical_json,digest,verify

@dataclass(frozen=True,slots=True)
class Task:
    name: str
    capability: str
    version: str
    input_schema: str
    output_schema: str
    dependencies: tuple[str,...]=()

@dataclass(frozen=True,slots=True)
class Plan:
    tasks: tuple[Task,...]
    max_attempts: int

    def __post_init__(self):
        if not self.tasks or type(self.max_attempts) is not int or not 1<=self.max_attempts<=100:
            raise ValueError("Require 1–100 attempts and a nonempty plan")
        seen=set()
        for task in self.tasks:
            if not all((task.name,task.capability,task.version,task.input_schema,task.output_schema)) or task.name in seen:
                raise ValueError("Invalid or duplicate task")
            if len(set(task.dependencies))!=len(task.dependencies) or not set(task.dependencies)<=seen:
                raise ValueError("Dependencies must be unique and precede their task")
            seen.add(task.name)

class Runner:
    def __init__(self,path,registry):
        self.registry=registry
        self.db=sqlite3.connect(path,isolation_level=None,timeout=10)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, manifest TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS attempts(
          run_id TEXT NOT NULL REFERENCES runs(id), task TEXT NOT NULL,
          number INTEGER NOT NULL, state TEXT NOT NULL, artifact TEXT,
          PRIMARY KEY(run_id,number));
        """)

    def close(self):
        self.db.close()

    def run(self,plan,inputs):
        # Freeze a canonical copy; callers cannot mutate the persisted run identity.
        manifest=canonical_json({"plan":asdict(plan),"inputs":inputs}).decode()
        run_id=digest(json.loads(manifest))
        self.db.execute("INSERT OR IGNORE INTO runs VALUES(?,?)",(run_id,manifest))
        stored=self.db.execute("SELECT manifest FROM runs WHERE id=?",(run_id,)).fetchone()
        if stored is None or stored[0]!=manifest:
            raise ValueError("Run manifest integrity mismatch")
        frozen=json.loads(manifest)["inputs"]
        entries={t.name:self.registry.resolve(t.capability,t.version,t.input_schema,t.output_schema) for t in plan.tasks}
        results={}
        for t in plan.tasks:
            self.db.execute("BEGIN IMMEDIATE")
            try:
                saved=self.db.execute("SELECT artifact FROM attempts WHERE run_id=? AND task=? AND state='completed' ORDER BY number DESC LIMIT 1",(run_id,t.name)).fetchone()
                if saved:
                    artifact=json.loads(saved[0])
                    if not verify(artifact) or artifact["body"]["capability"]!=json.loads(canonical_json(asdict(entries[t.name].capability))):
                        raise ValueError("Checkpoint integrity or capability mismatch")
                    results[t.name]=artifact
                    self.db.execute("COMMIT")
                    continue
                # Do not automatically retry a possibly active or interrupted attempt.
                active=self.db.execute("SELECT 1 FROM attempts WHERE run_id=? AND task=? AND state='running'",(run_id,t.name)).fetchone()
                if active:
                    self.db.execute("COMMIT")
                    return {"run_id":run_id,"status":"interrupted_or_active","results":results}
                number=self.db.execute("SELECT COUNT(*) FROM attempts WHERE run_id=?",(run_id,)).fetchone()[0]+1
                if number>plan.max_attempts:
                    self.db.execute("COMMIT")
                    return {"run_id":run_id,"status":"budget_exhausted","results":results}
                self.db.execute("INSERT INTO attempts VALUES(?,?,?,'running',NULL)",(run_id,t.name,number))
                self.db.execute("COMMIT")
            except BaseException:
                if self.db.in_transaction:
                    self.db.execute("ROLLBACK")
                raise
            try:
                artifact=entries[t.name].handler(json.loads(canonical_json(frozen)),
                    json.loads(canonical_json({k:results[k] for k in t.dependencies})))
                if not verify(artifact) or artifact["body"]["capability"]!=json.loads(canonical_json(asdict(entries[t.name].capability))):
                    # Normalize tuples from newly computed artifacts before comparing.
                    artifact=json.loads(canonical_json(artifact))
                    if not verify(artifact) or artifact["body"]["capability"]!=json.loads(canonical_json(asdict(entries[t.name].capability))):
                        raise ValueError("Handler returned incompatible artifact")
                encoded=canonical_json(artifact).decode()
                self.db.execute("UPDATE attempts SET state='completed',artifact=? WHERE run_id=? AND number=? AND state='running'",(encoded,run_id,number))
                results[t.name]=json.loads(encoded)
            except Exception:
                self.db.execute("UPDATE attempts SET state='failed' WHERE run_id=? AND number=? AND state='running'",(run_id,number))
                return {"run_id":run_id,"status":"task_failed","failed_task":t.name,"results":results}
        return {"run_id":run_id,"status":"completed","results":results}
