"""Transactional local campaign state and append-only event history."""
import json
import sqlite3
from ingot_core.artifacts import canonical_json,digest

class Store:
    def __init__(self,path):
        self.db=sqlite3.connect(path,isolation_level=None,timeout=10)
        self.db.execute("CREATE TABLE IF NOT EXISTS campaign_events (seq INTEGER PRIMARY KEY, parent TEXT, sha TEXT UNIQUE NOT NULL, state TEXT NOT NULL, dataset BLOB NOT NULL)")
    def close(self):
        self.db.close()
    def current(self):
        rows=self.db.execute("SELECT seq,parent,sha,state,dataset FROM campaign_events ORDER BY seq").fetchall()
        if not rows:
            return None
        parent=None
        from hashlib import sha256
        for expected,(seq,prev,sha,raw,data) in enumerate(rows,1):
            state=json.loads(raw)
            if seq!=expected or prev!=parent or sha!=digest({"parent":parent,"state":state,"dataset_sha256":sha256(data).hexdigest()}):
                raise ValueError("Campaign history integrity mismatch")
            parent=sha
        return sha,state,data
    def append(self,expected,state,data):
        from hashlib import sha256
        self.db.execute("BEGIN IMMEDIATE")
        try:
            current=self.current()
            parent=current[0] if current else None
            if parent!=expected:
                raise ValueError("Concurrent campaign modification")
            sha=digest({"parent":parent,"state":state,"dataset_sha256":sha256(data).hexdigest()})
            self.db.execute("INSERT INTO campaign_events(parent,sha,state,dataset) VALUES(?,?,?,?)",
                            (parent,sha,canonical_json(state).decode(),data))
            self.db.execute("COMMIT")
            return sha
        except BaseException:
            self.db.execute("ROLLBACK")
            raise
