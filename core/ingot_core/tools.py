"""Versioned scientific tool descriptors, independent of model providers."""
from dataclasses import dataclass,asdict
from .artifacts import Capability

@dataclass(frozen=True,slots=True)
class Tool:
    name: str
    capability: Capability
    purpose: str
    requirements: tuple[str,...]
    evidence_kind: str

    def describe(self):
        return asdict(self)

def catalog(tools):
    tools=tuple(tools)
    if len({t.name for t in tools})!=len(tools):
        raise ValueError("Duplicate tool names")
    return [t.describe() for t in tools]
