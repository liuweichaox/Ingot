"""Provider-neutral, bounded research proposal interface. Proposals are not evidence."""
from .model import Model, ModelRequest, ModelResponse, ReplayModel
from .proposal import Proposal, parse_proposal
from .session import Session

__all__ = ["Model", "ModelRequest", "ModelResponse", "ReplayModel", "Proposal", "parse_proposal", "Session"]
