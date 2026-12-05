"""Local research project and evidence storage."""
import json
from hashlib import sha256
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4

class Store:
    def __init__(self, path):
        self.path = Path(path)

    @contextmanager
    def connection(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.path, timeout=10)
        try:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("CREATE TABLE IF NOT EXISTS projects (id TEXT PRIMARY KEY, body TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS reports (id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id), body TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS datasets (id TEXT NOT NULL, project_id TEXT NOT NULL REFERENCES projects(id), body TEXT NOT NULL, PRIMARY KEY(project_id,id))")
            with db:
                yield db
        finally:
            db.close()

    def list_projects(self):
        with self.connection() as db:
            return [json.loads(row[0]) for row in db.execute("SELECT body FROM projects ORDER BY rowid")]

    def project(self, key):
        with self.connection() as db:
            row = db.execute("SELECT body FROM projects WHERE id=?", (key,)).fetchone()
            return json.loads(row[0]) if row else None

    def create(self, body):
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT COUNT(*) FROM projects").fetchone()[0] >= 100:
                raise ValueError("Local project limit reached")
            db.execute("INSERT INTO projects VALUES (?,?)", (body["id"], json.dumps(body)))

    @staticmethod
    def digest(record):
        body = {k:v for k,v in record.items() if k != "sha256"}
        return sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()).hexdigest()

    def record(self, key, status, result, *, datasets=(), validate_dataset=None):
        record = {**result, "id": uuid4().hex, "project_id": key,
                  "created_at": datetime.now(timezone.utc).isoformat()}
        record["sha256"] = self.digest(record)
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT body FROM projects WHERE id=?", (key,)).fetchone()
            if row is None:
                raise KeyError(key)
            project = json.loads(row[0])
            for dataset in datasets:
                stored = self._save_dataset(db, key, dataset)
                validate_dataset(dataset["id"], stored)
            project["status"] = status
            db.execute("INSERT INTO reports VALUES (?,?,?)", (record["id"], key, json.dumps(record, allow_nan=False)))
            db.execute("UPDATE projects SET body=? WHERE id=?", (json.dumps(project), key))
        return record

    def reports(self, key):
        with self.connection() as db:
            return [json.loads(row[0]) for row in db.execute("SELECT body FROM reports WHERE project_id=? ORDER BY rowid DESC", (key,))]

    def report(self, key, report_id):
        with self.connection() as db:
            row = db.execute("SELECT body FROM reports WHERE project_id=? AND id=?", (key, report_id)).fetchone()
            return json.loads(row[0]) if row else None

    def save_dataset(self, key, body):
        with self.connection() as db:
            return self._save_dataset(db, key, body)

    @staticmethod
    def _save_dataset(db, key, body):
        db.execute("INSERT OR IGNORE INTO datasets VALUES (?,?,?)", (body["id"], key, json.dumps(body, allow_nan=False)))
        row = db.execute("SELECT body FROM datasets WHERE project_id=? AND id=?", (key, body["id"])).fetchone()
        return json.loads(row[0])

    def dataset_records(self, key):
        with self.connection() as db:
            return [(row[0], json.loads(row[1])) for row in db.execute(
                "SELECT id,body FROM datasets WHERE project_id=? ORDER BY rowid DESC", (key,))]

    def datasets(self, key):
        with self.connection() as db:
            return [{k:v for k,v in json.loads(row[0]).items() if k != "csv_text"}
                    for row in db.execute("SELECT body FROM datasets WHERE project_id=? ORDER BY rowid DESC", (key,))]

    def dataset(self, key, dataset_id):
        with self.connection() as db:
            row = db.execute("SELECT body FROM datasets WHERE project_id=? AND id=?", (key, dataset_id)).fetchone()
            return json.loads(row[0]) if row else None

    def experiment_transition(self, key, proposal_id, expected, record):
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            existing = [json.loads(row[0]) for row in db.execute(
                "SELECT body FROM reports WHERE project_id=? ORDER BY rowid", (key,))]
            transitions = [r for r in existing if r.get("proposal_id") == proposal_id]
            if [r["method"] for r in transitions] != expected:
                raise ValueError("Experiment state has changed")
            record = {**record, "proposal_id": proposal_id, "project_id": key,
                      "id": uuid4().hex, "created_at": datetime.now(timezone.utc).isoformat()}
            record["sha256"] = self.digest(record)
            db.execute("INSERT INTO reports VALUES (?,?,?)", (record["id"], key, json.dumps(record, allow_nan=False)))
            return record

    def publish_training(self, key, proposal_id, dataset, parent_id, feedback_id, added, validate_dataset):
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            def validate_stored():
                row = db.execute("SELECT body FROM datasets WHERE project_id=? AND id=?",
                                 (key, dataset["id"])).fetchone()
                try:
                    body = json.loads(row[0]) if row else {}
                except ValueError:
                    body = {}
                validate_dataset(dataset["id"], body)

            for row in db.execute("SELECT body FROM reports WHERE project_id=?", (key,)):
                record = json.loads(row[0])
                if record.get("proposal_id") == proposal_id and record["method"] == "training_update":
                    validate_stored()
                    return record
            db.execute("INSERT OR IGNORE INTO datasets VALUES (?,?,?)",
                       (dataset["id"], key, json.dumps(dataset, allow_nan=False)))
            validate_stored()
            record = {"id": uuid4().hex, "project_id": key, "proposal_id": proposal_id,
                      "created_at": datetime.now(timezone.utc).isoformat(), "method": "training_update",
                      "source_kind": dataset["source_kind"], "dataset_ids": [parent_id, dataset["id"]],
                      "report": {"parent_dataset_id": parent_id, "training_dataset_id": dataset["id"],
                                 "feedback_id": feedback_id, "added_observations": added,
                                 "limitations": ["Training update only; use a fresh independent holdout"]}}
            record["sha256"] = self.digest(record)
            db.execute("INSERT INTO reports VALUES (?,?,?)", (record["id"], key, json.dumps(record, allow_nan=False)))
            return record
