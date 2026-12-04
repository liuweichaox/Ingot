"""Local immutable-by-convention evidence files; no authentication."""
import json
from pathlib import Path

from ingot_core import DatasetRef
from ingot_core.artifacts import canonical_json, digest

MAX_BYTES = 20_000_000


def store(root: Path, body: dict) -> str:
    checksum = digest(body)
    raw = canonical_json({"body": body, "sha256": checksum})
    if len(raw) > MAX_BYTES:
        raise ValueError("Evidence too large")
    root.mkdir(parents=True, exist_ok=True)
    path = root / (checksum + ".json")
    try:
        with path.open("xb") as stream:
            stream.write(raw)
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
    artifact = json.loads(raw)
    if (not isinstance(artifact, dict) or set(artifact) != {"body", "sha256"}
            or artifact["sha256"] != checksum or digest(artifact["body"]) != checksum
            or not isinstance(artifact["body"], dict)):
        raise ValueError("Evidence integrity mismatch")
    return artifact["body"]
