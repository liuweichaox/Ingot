"""Explicit allowlisted capabilities; exact version and schema matching."""
from dataclasses import dataclass
from typing import Callable
from .artifacts import Capability

@dataclass(frozen=True,slots=True)
class Registered:
    capability: Capability
    handler: Callable

class Registry:
    def __init__(self):
        self._entries={}
        self._sealed=False

    def register(self,capability,handler):
        if self._sealed:
            raise ValueError("Registry is sealed")
        key=(capability.identifier,capability.version)
        if key in self._entries or not callable(handler):
            raise ValueError("Duplicate or invalid capability registration")
        self._entries[key]=Registered(capability,handler)

    def seal(self):
        self._sealed=True

    def resolve(self,identifier,version,input_schema,output_schema):
        if not self._sealed:
            raise ValueError("Registry must be sealed before execution")
        entry=self._entries.get((identifier,version))
        if entry is None:
            raise ValueError("Capability is not allowlisted at requested version")
        if (entry.capability.input_schema,entry.capability.output_schema)!=(input_schema,output_schema):
            raise ValueError("Capability schema mismatch")
        return entry
