"""Append-only local molding records."""
import json
from datetime import datetime, timezone


def prepare(db):
    db.execute("CREATE TABLE IF NOT EXISTS molding_cycles (id TEXT PRIMARY KEY, body TEXT NOT NULL)")
    db.execute("""CREATE TABLE IF NOT EXISTS lens_samples (
        id TEXT PRIMARY KEY, cycle TEXT REFERENCES molding_cycles(id), cavity TEXT,
        body TEXT NOT NULL, UNIQUE(cycle,cavity))""")
    db.execute("""CREATE TABLE IF NOT EXISTS lens_readings (
        sample TEXT REFERENCES lens_samples(id), body TEXT NOT NULL)""")


def insert(db, record):
    db.execute("BEGIN IMMEDIATE")
    prepare(db)
    body = json.dumps({**record, "recorded_at": datetime.now(timezone.utc).isoformat()}, allow_nan=False)
    if "metric" in record:
        db.execute("INSERT INTO lens_readings VALUES (?,?)", (record["sample"], body))
    elif "sample" in record:
        row = db.execute("SELECT body FROM molding_cycles WHERE id=?", (record["cycle"],)).fetchone()
        if not row or json.loads(row[0])["status"] != "completed":
            raise ValueError("Only completed cycles accept samples")
        db.execute("INSERT INTO lens_samples VALUES (?,?,?,?)",
                   (record["sample"], record["cycle"], record["cavity"], body))
    else:
        for (saved,) in db.execute("SELECT body FROM molding_cycles"):
            old = json.loads(saved)
            if (old["product"], old["revision"]) == (record["product"], record["revision"]):
                if any(old[k] != record[k] for k in ("thickness_mm","tolerance_mm","s1_limit_um","s2_limit_um")):
                    raise ValueError("Drawing limits changed without a revision")
            if old["machine"] == record["machine"] and old["recipe"] == record["recipe"]:
                if old["parameters"] != record["parameters"]:
                    raise ValueError("Recipe changed without a revision")
        db.execute("INSERT INTO molding_cycles VALUES (?,?)", (record["cycle"], body))


def history(db, include_trace):
    db.execute("BEGIN")
    prepare(db)
    cycles = {}
    for (body,) in db.execute("SELECT body FROM molding_cycles ORDER BY rowid DESC"):
        row = json.loads(body)
        if not include_trace:
            row.pop("trace")
        cycles[row["cycle"]] = dict(row, samples=[])
    samples = {}
    for (body,) in db.execute("SELECT body FROM lens_samples ORDER BY rowid"):
        row = dict(json.loads(body), readings=[])
        samples[row["sample"]] = row
        cycles[row["cycle"]]["samples"].append(row)
    for key, body in db.execute("SELECT sample, body FROM lens_readings ORDER BY rowid"):
        samples[key]["readings"].append(json.loads(body))
    return list(cycles.values())


def trace(db, cycle):
    prepare(db)
    row = db.execute("SELECT body FROM molding_cycles WHERE id=?", (cycle,)).fetchone()
    return json.loads(row[0])["trace"] if row else None
