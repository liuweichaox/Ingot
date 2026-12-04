"""Publish complete files without replacing an existing destination."""
import os
from pathlib import Path
import tempfile


def publish(path: Path, raw: bytes) -> None:
    """Stage on the same filesystem, sync contents, then link exclusively.

    Requires hard-link support. Directory metadata is not fsynced; this is
    atomic visibility, not a power-loss durability or transaction guarantee.
    """
    fd, name = tempfile.mkstemp(prefix=".ingot-stage-", suffix=".tmp", dir=path.parent)
    staged = Path(name)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(staged, path)
    finally:
        staged.unlink(missing_ok=True)
