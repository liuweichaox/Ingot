"""Schema-bound immutable numeric tables, with row-level quality and lineage."""
from dataclasses import dataclass, asdict
from hashlib import sha256
from pathlib import Path
import csv
import io
import json
import math
from ingot_core import DatasetRef

@dataclass(frozen=True, slots=True)
class Variable:
    name: str
    unit: str
    role: str = "feature"
    minimum: float | None = None
    maximum: float | None = None

    def __post_init__(self):
        if not isinstance(self.name,str) or not self.name.strip() or not isinstance(self.unit,str) or not self.unit.strip():
            raise ValueError("Variable name and explicit unit are required; use '1' for dimensionless")
        if self.role not in ("feature","response"):
            raise ValueError("Invalid variable role")
        for value in (self.minimum,self.maximum):
            if value is not None and (isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value)):
                raise ValueError("Bounds must be finite numbers")
        if self.minimum is not None and self.maximum is not None and self.minimum > self.maximum:
            raise ValueError("Inverted variable bounds")

@dataclass(frozen=True, slots=True)
class Schema:
    observation_id: str
    variables: tuple[Variable, ...]
    version: str = "1"

    def __post_init__(self):
        names = [v.name for v in self.variables]
        if self.version != "1" or not isinstance(self.observation_id,str) or not self.observation_id.strip():
            raise ValueError("Unsupported schema version or missing observation ID column")
        if not names or len(names) != len(set(names)) or self.observation_id in names:
            raise ValueError("Variables must be distinct from one another and the observation ID")
        if sum(v.role == "response" for v in self.variables) != 1:
            raise ValueError("Exactly one response is required")

    @property
    def digest(self):
        return sha256(json.dumps(asdict(self),sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()).hexdigest()

def read_schema(path: Path) -> Schema:
    def unique(pairs):
        obj = {}
        for k,v in pairs:
            if k in obj:
                raise ValueError("Duplicate schema key")
            obj[k] = v
        return obj
    raw = json.loads(path.read_text(encoding="utf-8"),object_pairs_hook=unique)
    if not isinstance(raw,dict) or set(raw) != {"version","observation_id","variables"} or not isinstance(raw["variables"],list):
        raise ValueError("Invalid schema object")
    try:
        return Schema(raw["observation_id"],tuple(Variable(**v) for v in raw["variables"]),raw["version"])
    except (TypeError,AttributeError) as e:
        raise ValueError("Invalid variable specification") from e

@dataclass(frozen=True, slots=True)
class Issue:
    record: int
    variable: str
    code: str

@dataclass(frozen=True, slots=True)
class TableSnapshot:
    ref: DatasetRef
    schema: Schema
    ids: tuple[str, ...]
    rows: tuple[tuple[float | None, ...], ...]
    issues: tuple[Issue, ...]
    identifiers: tuple[tuple[str, tuple[str, ...]], ...] = ()

    @property
    def snapshot_id(self):
        return sha256(("numeric-csv/1:"+self.ref.sha256+":"+self.schema.digest).encode()).hexdigest()

    def profile(self):
        result = {}
        for i,v in enumerate(self.schema.variables):
            counts = {code:sum(issue.variable == v.name and issue.code == code for issue in self.issues)
                      for code in ("missing","invalid_numeric","out_of_range")}
            result[v.name] = {"unit":v.unit,"role":v.role,"usable":sum(row[i] is not None for row in self.rows),**counts}
        return result

def load_table(path: Path, schema: Schema) -> TableSnapshot:
    return parse_table(path.read_bytes(), schema)

def parse_table(raw: bytes, schema: Schema, *, identifier_columns: tuple[str, ...] = ()) -> TableSnapshot:
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"),newline=""),strict=True)
    header = next(reader,None)
    required = [schema.observation_id,*[v.name for v in schema.variables]]
    if not header or len(set(header)) != len(header) or any(not n.strip() for n in header) or not set(required).issubset(header):
        raise ValueError("CSV header does not satisfy schema")
    indices = [header.index(n) for n in required]
    identifiers = {name: (header.index(name), []) for name in identifier_columns if name in header}
    ids, rows, issues, seen = [], [], [], set()
    for record,row in enumerate(reader,1):
        if len(row) != len(header):
            raise ValueError(f"Incorrect field count in record {record}")
        obs = row[indices[0]].strip()
        if not obs or obs in seen:
            raise ValueError(f"Missing or duplicate observation ID in record {record}")
        seen.add(obs)
        ids.append(obs)
        for index, values in identifiers.values():
            values.append(row[index].strip())
        values = []
        for v,i in zip(schema.variables,indices[1:]):
            raw_value = row[i].strip()
            code = None
            value = None
            if not raw_value:
                code = "missing"
            else:
                try:
                    value = float(raw_value)
                    if not math.isfinite(value):
                        raise ValueError("nonfinite")
                except ValueError:
                    code = "invalid_numeric"
                if code is None and ((v.minimum is not None and value < v.minimum) or (v.maximum is not None and value > v.maximum)):
                    code = "out_of_range"
            if code:
                issues.append(Issue(record,v.name,code))
                value = None
            values.append(value)
        rows.append(tuple(values))
    return TableSnapshot(DatasetRef(sha256(raw).hexdigest()),schema,tuple(ids),tuple(rows),tuple(issues),
                         tuple((name, tuple(values)) for name, (_, values) in identifiers.items()))
