"""Scientific knowledge records and review attestations."""
from dataclasses import dataclass, asdict
import re
from ingot_core.artifacts import digest

def required(value, name, limit=4096):
    if not isinstance(value,str) or not value.strip() or len(value)>limit:
        raise ValueError("Invalid "+name)

@dataclass(frozen=True,slots=True)
class Source:
    title: str
    locator: str
    version: str
    kind: str

    def __post_init__(self):
        for key in ("title","locator","version"):
            required(getattr(self,key),key)
        if self.kind not in ("literature","dataset","computation","protocol","synthetic"):
            raise ValueError("Unsupported source kind")

    @property
    def id(self):
        return digest({"type":"source/1",**asdict(self)})

@dataclass(frozen=True,slots=True)
class Evidence:
    source_id: str
    location: str
    relation: str
    note: str

    def __post_init__(self):
        if not re.fullmatch("[0-9a-f]{64}",self.source_id):
            raise ValueError("Invalid source reference")
        if self.relation not in ("supports","contradicts","context"):
            raise ValueError("Invalid evidence relation")
        required(self.location,"evidence location")
        required(self.note,"evidence note")

@dataclass(frozen=True,slots=True)
class Claim:
    statement: str
    scope: str
    limitations: str
    evidence: tuple[Evidence,...]
    tags: tuple[str,...]=()

    def __post_init__(self):
        for key in ("statement","scope","limitations"):
            required(getattr(self,key),key)
        if type(self.evidence) is not tuple or not self.evidence or any(not isinstance(e,Evidence) for e in self.evidence):
            raise ValueError("Claim requires explicit evidence references")
        if len({digest(asdict(e)) for e in self.evidence})!=len(self.evidence):
            raise ValueError("Duplicate evidence")
        if type(self.tags) is not tuple or len(set(self.tags))!=len(self.tags):
            raise ValueError("Invalid tags")
        for t in self.tags:
            required(t,"tag",128)

    @property
    def id(self):
        return digest({"type":"claim/1",**asdict(self)})

@dataclass(frozen=True,slots=True)
class Review:
    claim_id: str
    reviewer: str
    decision: str
    rationale: str

    def __post_init__(self):
        if not re.fullmatch("[0-9a-f]{64}",self.claim_id):
            raise ValueError("Invalid claim reference")
        required(self.reviewer,"reviewer",256)
        required(self.rationale,"review rationale")
        if self.decision not in ("accepted","rejected","withdrawn"):
            raise ValueError("Invalid review decision")

    @property
    def id(self):
        return digest({"type":"review/1",**asdict(self)})
