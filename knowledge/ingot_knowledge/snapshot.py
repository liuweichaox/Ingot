"""Immutable knowledge snapshots and review history."""
from dataclasses import dataclass, asdict
from ingot_core.artifacts import digest
from .records import Source, Claim, Review

@dataclass(frozen=True,slots=True)
class Snapshot:
    sources: tuple[Source,...]
    claims: tuple[Claim,...]
    reviews: tuple[Review,...]=()

    def __post_init__(self):
        for records,cls in ((self.sources,Source),(self.claims,Claim),(self.reviews,Review)):
            if type(records) is not tuple or any(not isinstance(r,cls) for r in records):
                raise ValueError("Invalid immutable snapshot records")
            if len({r.id for r in records})!=len(records):
                raise ValueError("Duplicate record")
        sources={s.id:s for s in self.sources}
        claims={c.id:c for c in self.claims}
        for c in self.claims:
            if any(e.source_id not in sources for e in c.evidence):
                raise ValueError("Unknown evidence source")
        for r in self.reviews:
            if r.claim_id not in claims:
                raise ValueError("Unknown reviewed claim")
            if r.decision=="accepted" and not any(e.relation=="supports" for e in claims[r.claim_id].evidence):
                raise ValueError("Cannot accept a claim without supporting evidence")

    @property
    def id(self):
        return digest(self.body())

    def body(self):
        return {"schema":"knowledge-snapshot/1","sources":[asdict(s) for s in self.sources],
                "claims":[asdict(c) for c in self.claims],"reviews":[asdict(r) for r in self.reviews]}

    def status(self,claim_id):
        if claim_id not in {c.id for c in self.claims}:
            raise ValueError("Unknown claim")
        return next((r.decision for r in reversed(self.reviews) if r.claim_id==claim_id),"pending")

    def append_review(self,review):
        return Snapshot(self.sources,self.claims,(*self.reviews,review))
