"""Local CSV ingestion, immutable snapshots and explicit data quality."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import csv
import io
import math
from ingot_core import DatasetRef

@dataclass(frozen=True, slots=True)
class Quality:
    rows: int
    usable: int
    missing: int
    invalid: int

@dataclass(frozen=True, slots=True)
class DatasetVersion:
    ref: DatasetRef
    columns: tuple[str, str]
    pairs: tuple[tuple[float, float], ...]
    quality: Quality

def load_csv(path: Path, x: str, y: str) -> DatasetVersion:
    if not x or not y or x == y:
        raise ValueError("Choose two distinct named columns")
    raw = path.read_bytes()
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    header = next(reader, None)
    if not header or any(not h.strip() for h in header) or len(set(header)) != len(header):
        raise ValueError("CSV requires unique, nonempty column names")
    if x not in header or y not in header:
        raise ValueError("Requested column does not exist")
    xi, yi = header.index(x), header.index(y)
    rows = missing = invalid = 0
    pairs = []
    for row in reader:
        rows += 1
        if len(row) != len(header):
            raise ValueError(f"Malformed CSV row {rows + 1}: incorrect field count")
        a, b = row[xi].strip(), row[yi].strip()
        if not a or not b:
            missing += 1
            continue
        try:
            pair = (float(a), float(b))
            if not all(math.isfinite(v) for v in pair):
                raise ValueError("nonfinite")
        except ValueError:
            invalid += 1
            continue
        pairs.append(pair)
    return DatasetVersion(DatasetRef(sha256(raw).hexdigest()), (x, y), tuple(pairs),
                          Quality(rows, len(pairs), missing, invalid))
