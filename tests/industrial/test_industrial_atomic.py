from concurrent.futures import ThreadPoolExecutor

import pytest

from ingot_industrial import atomic
from ingot_industrial.evidence import load, store


def test_interrupted_publication(tmp_path, monkeypatch):
    path = tmp_path / "checkpoint.json"

    def fail(*args):
        raise OSError("simulated sync failure")

    monkeypatch.setattr(atomic.os, "fsync", fail)
    with pytest.raises(OSError):
        atomic.publish(path, b"complete")
    assert not path.exists()
    assert not list(tmp_path.iterdir())


def test_concurrent_publication(tmp_path):
    path = tmp_path / "checkpoint.json"

    def attempt(value):
        try:
            atomic.publish(path, value)
            return value
        except FileExistsError:
            return None

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(attempt, (b"a", b"b", b"c", b"d")))
    winners = [v for v in results if v is not None]
    assert len(winners) == 1
    assert path.read_bytes() == winners[0]
    assert list(tmp_path.iterdir()) == [path]


def test_concurrent_identical_evidence(tmp_path):
    with ThreadPoolExecutor(max_workers=4) as pool:
        hashes = list(pool.map(lambda _: store(tmp_path, {"value": 1}), range(8)))
    assert len(set(hashes)) == 1
    assert load(tmp_path, hashes[0]) == {"value": 1}
    assert len(list(tmp_path.iterdir())) == 1
