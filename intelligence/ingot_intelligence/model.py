"""Provider-neutral model contracts and offline replay."""
from dataclasses import dataclass
from typing import Protocol

@dataclass(frozen=True,slots=True)
class ModelRequest:
    question: str
    features: tuple[str,...]
    maximum_output_tokens: int
    context: dict | None = None

@dataclass(frozen=True,slots=True)
class ModelResponse:
    text: str
    model: str
    output_tokens: int | None = None

class Model(Protocol):
    def propose(self,request: ModelRequest) -> ModelResponse: ...

class ReplayModel:
    """Deterministic offline adapter for tests and explicitly supplied model proposals."""
    def __init__(self,text):
        self.text=text

    def propose(self,request):
        return ModelResponse(self.text,"offline-replay/1")
