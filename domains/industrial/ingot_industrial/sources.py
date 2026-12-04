"""Bounded local raw CSV retention with reproducible parsing."""
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path

from ingot_core import DatasetRef
from ingot_core.artifacts import digest

from .atomic import publish
from .dataset import IndustrialDataset, parse_csv
from .evidence import load, store

MAX_SOURCE_BYTES = 20_000_000


def _read(path: Path) -> bytes:
    with path.open("rb") as stream:
        raw = stream.read(MAX_SOURCE_BYTES + 1)
    if len(raw) > MAX_SOURCE_BYTES:
        raise ValueError("Source exceeds archive size limit")
    return raw


def archive_csv(root: Path, path: Path, columns: tuple[str, ...]) -> tuple[IndustrialDataset, str]:
    raw = _read(path)
    dataset = parse_csv(raw, columns)
    folder = root / "sources"
    folder.mkdir(parents=True, exist_ok=True)
    destination = folder / (dataset.ref.sha256 + ".csv")
    try:
        publish(destination, raw)
    except FileExistsError:
        if _read(destination) != raw:
            raise ValueError("Existing raw source differs")
    manifest = store(root, {"schema": "industrial-csv-source/1",
                            "raw_sha256": dataset.ref.sha256,
                            "columns": columns, "bytes": len(raw),
                            "dataset_sha256": digest(asdict(dataset))})
    return dataset, manifest


def reconstruct(root: Path, manifest: str) -> IndustrialDataset:
    body = load(root, manifest)
    if body.get("schema") != "industrial-csv-source/1":
        raise ValueError("Unsupported source manifest")
    checksum = body["raw_sha256"]
    DatasetRef(checksum)
    raw = _read(root / "sources" / (checksum + ".csv"))
    if sha256(raw).hexdigest() != checksum or len(raw) != body["bytes"]:
        raise ValueError("Raw source integrity mismatch")
    dataset = parse_csv(raw, tuple(body["columns"]))
    if digest(asdict(dataset)) != body["dataset_sha256"]:
        raise ValueError("Parsed dataset mismatch")
    return dataset
