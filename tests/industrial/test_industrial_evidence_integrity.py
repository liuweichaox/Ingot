import pytest

from ingot_industrial.evidence import load, store


def test_duplicate_keys(tmp_path):
    checksum = store(tmp_path, {"value": 1})
    path = tmp_path / (checksum + ".json")
    raw = path.read_text(encoding="utf-8")
    assert load(tmp_path, checksum) == {"value": 1}
    path.write_text(raw.replace('"value":1', '"value":2,"value":1'), encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate"):
        load(tmp_path, checksum)
    path.write_text(raw.replace('"body":', '"body":{},"body":'), encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate"):
        load(tmp_path, checksum)
