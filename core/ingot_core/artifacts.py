"""Versioned capability metadata and deterministic content references."""
from dataclasses import asdict, dataclass
from hashlib import sha256
import json

def canonical_json(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode("utf-8")

def digest(value):
    return sha256(canonical_json(value)).hexdigest()

@dataclass(frozen=True, slots=True)
class Capability:
    identifier: str
    version: str
    input_schema: str
    output_schema: str
    assumptions: tuple[str,...]

    def __post_init__(self):
        if not all((self.identifier,self.version,self.input_schema,self.output_schema)):
            raise ValueError("Capability identity and schemas are required")

def envelope(capability, inputs, parameters, result, environment):
    body={"schema":"computation-artifact/1","capability":asdict(capability),
          "inputs":inputs,"parameters":parameters,"result":result,"environment":environment}
    return {"sha256":digest(body),"body":body}

def verify(artifact):
    return isinstance(artifact,dict) and set(artifact)=={"sha256","body"} and artifact["sha256"]==digest(artifact["body"])
