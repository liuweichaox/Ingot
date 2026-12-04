"""Local immutable-by-convention evidence files; no authentication."""
import json
from pathlib import Path

from ingot_core import DatasetRef
from ingot_core.artifacts import canonical_json, digest

from .atomic import publish

MAX_BYTES = 20_000_000


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate evidence JSON key")
        result[key] = value
    return result


def store(root: Path, body: dict) -> str:
    checksum = digest(body)
    raw = canonical_json({"body": body, "sha256": checksum})
    if len(raw) > MAX_BYTES:
        raise ValueError("Evidence too large")
    root.mkdir(parents=True, exist_ok=True)
    path = root / (checksum + ".json")
    try:
        publish(path, raw)
    except FileExistsError:
        if canonical_json(load(root, checksum)) != canonical_json(body):
            raise ValueError("Existing evidence differs")
    return checksum


def load(root: Path, checksum: str) -> dict:
    DatasetRef(checksum)
    with (root / (checksum + ".json")).open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Evidence too large")
    artifact = json.loads(raw, object_pairs_hook=_unique_pairs)
    if (not isinstance(artifact, dict) or set(artifact) != {"body", "sha256"}
            or artifact["sha256"] != checksum or digest(artifact["body"]) != checksum
            or not isinstance(artifact["body"], dict)):
        raise ValueError("Evidence integrity mismatch")
    return artifact["body"]


def verify_round(root: Path, checksum: str) -> dict:
    """Verify referenced content and links, not scientific recomputation."""
    manifest = load(root, checksum)
    if manifest.get("schema") != "industrial-round-evidence/1":
        raise ValueError("Unsupported evidence manifest")
    items = {key: load(root, manifest[key]) for key in (
        "before", "after", "proposal", "review", "feedback", "screening",
        "measurement_schema", "measurements",
    )}
    if "environment" in manifest:
        environment = load(root, manifest["environment"])
        if environment.get("schema") != "industrial-environment/1":
            raise ValueError("Unsupported environment fingerprint")
    p, r, f = items["proposal"], items["review"], items["feedback"]
    before, after = items["before"], items["after"]
    if (len(after["rounds"]) != len(before["rounds"]) + 1
            or p["inputs"]["screening"] != manifest["screening"]
            or p["inputs"]["schema_sha256"] != manifest["measurement_schema"]
            or r["inputs"]["proposal"] != manifest["proposal"]
            or f["inputs"]["proposal"] != manifest["proposal"]
            or f["inputs"]["review"] != manifest["review"]
            or f["inputs"]["schema_sha256"] != manifest["measurement_schema"]
            or before["protocol_sha256"] != manifest["protocol"]
            or after["protocol_sha256"] != manifest["protocol"]
            or after["rounds"][:-1] != before["rounds"]):
        raise ValueError("Evidence linkage mismatch")
    if "dataset_sha256" in p["inputs"] and p["inputs"]["dataset_sha256"] != before["dataset"]["ref"]["sha256"]:
        raise ValueError("Proposal dataset mismatch")
    last = after["rounds"][-1]
    for key in ("proposal", "feedback", "batch_id", "sample_id"):
        if last[key] != manifest[key]:
            raise ValueError("Round record mismatch")
    if manifest["protocol"] is not None:
        protocol = load(root, manifest["protocol"])
        if protocol["schema_sha256"] != manifest["measurement_schema"]:
            raise ValueError("Protocol schema mismatch")
    return {"manifest": checksum, "after": manifest["after"],
            "integrity_verified": True, "replayed": False,
            "externally_verified": False}
