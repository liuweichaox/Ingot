"""Minimal immutable cross-subsystem references."""
from dataclasses import dataclass
import re

@dataclass(frozen=True, slots=True)
class DatasetRef:
    sha256: str
    schema_version: str = "1"

    def __post_init__(self):
        if not re.fullmatch(r"[0-9a-f]{64}", self.sha256):
            raise ValueError("Invalid SHA-256 dataset reference")
