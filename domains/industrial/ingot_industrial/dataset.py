"""Strict, immutable industrial experiment records with source provenance."""
import csv
import io
import math
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from ingot_core import DatasetRef


@dataclass(frozen=True, slots=True)
class Experiment:
    experiment_id: str
    batch_id: str
    sample_id: str
    values: tuple[float, ...]

    def __post_init__(self):
        if any(not v or v != v.strip() for v in (
            self.experiment_id, self.batch_id, self.sample_id
        )):
            raise ValueError("Identifiers must be nonempty and trimmed")
        if not self.values or not all(math.isfinite(v) for v in self.values):
            raise ValueError("Measurements must be finite")


@dataclass(frozen=True, slots=True)
class IndustrialDataset:
    ref: DatasetRef
    columns: tuple[str, ...]
    records: tuple[Experiment, ...]

    def __post_init__(self):
        reserved = {"experiment_id", "batch_id", "sample_id"}
        if (not self.columns or len(set(self.columns)) != len(self.columns)
                or any(not c or c != c.strip() or c in reserved for c in self.columns)):
            raise ValueError("Invalid measurement columns")
        if not self.records:
            raise ValueError("Empty dataset")
        if len({r.experiment_id for r in self.records}) != len(self.records):
            raise ValueError("Duplicate experiment identifier")
        if any(len(r.values) != len(self.columns) for r in self.records):
            raise ValueError("Measurement width mismatch")


def load_csv(path: Path, columns: tuple[str, ...]) -> IndustrialDataset:
    """Reject malformed rows rather than silently excluding experiments."""
    return parse_csv(path.read_bytes(), columns)


def parse_csv(raw: bytes, columns: tuple[str, ...]) -> IndustrialDataset:
    """Parse the exact bytes used to calculate the source digest."""
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    header = next(reader, None)
    if not header or len(set(header)) != len(header) or any(not h.strip() for h in header):
        raise ValueError("Invalid CSV header")
    required = ("experiment_id", "batch_id", "sample_id", *columns)
    if any(c not in header for c in required):
        raise ValueError("Missing required column")
    indices = [header.index(c) for c in required]
    records = []
    for line, row in enumerate(reader, 2):
        if len(row) != len(header):
            raise ValueError(f"Malformed row {line}")
        try:
            a, b, c = (row[i].strip() for i in indices[:3])
            records.append(Experiment(a, b, c, tuple(float(row[i]) for i in indices[3:])))
        except ValueError as exc:
            raise ValueError(f"Invalid experiment at row {line}") from exc
    return IndustrialDataset(DatasetRef(sha256(raw).hexdigest()), columns, tuple(records))
