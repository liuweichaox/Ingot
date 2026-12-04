"""Optional local campaign journal with one committed successor per state."""
from dataclasses import asdict
from pathlib import Path

from ingot_core import DatasetRef

from .atomic import publish
from .continuous import ResearchState
from .evidence import load, store
from .persistence import restore_state
from .replay import replay_history


def initialize(root: Path, state: ResearchState) -> None:
    """Initialize a new journal at a frozen, ready campaign state."""
    if state.status != "ready" or state.rounds or state.retired_holdouts or not state.protocol_sha256:
        raise ValueError("Expected initial frozen campaign")
    restore_state(asdict(state))
    root.mkdir(parents=True, exist_ok=True)
    store(root / "evidence", asdict(state))
    publish(root / "initial", state.sha256.encode("ascii"))


def _chain(root: Path) -> tuple[ResearchState, tuple[str, ...]]:
    evidence = root / "evidence"
    cursor = (root / "initial").read_text(encoding="ascii")
    DatasetRef(cursor)
    history: list[str] = []
    seen = set()
    while True:
        if cursor in seen or len(history) > 200:
            raise ValueError("Invalid campaign chain")
        seen.add(cursor)
        state = restore_state(load(evidence, cursor))
        try:
            checksum = (root / cursor).read_text(encoding="ascii")
        except FileNotFoundError:
            return state, tuple(history)
        DatasetRef(checksum)
        manifest = load(evidence, checksum)
        if manifest["before"] != cursor:
            raise ValueError("Campaign predecessor mismatch")
        history.append(checksum)
        cursor = manifest["after"]


def head(root: Path) -> ResearchState:
    state, history = _chain(root)
    if history:
        replay_history(root / "evidence", history, state)
    return state


def commit(root: Path, expected: str, manifest_sha256: str) -> ResearchState:
    """Verify a transition before exclusively publishing its successor pointer."""
    DatasetRef(expected)
    DatasetRef(manifest_sha256)
    state, history = _chain(root)
    if state.sha256 != expected:
        raise ValueError("Stale campaign state")
    evidence = root / "evidence"
    manifest = load(evidence, manifest_sha256)
    if manifest["before"] != expected:
        raise ValueError("Campaign predecessor mismatch")
    updated = restore_state(load(evidence, manifest["after"]))
    replay_history(evidence, (*history, manifest_sha256), updated)
    publish(root / expected, manifest_sha256.encode("ascii"))
    return updated
