import pytest

from ingot_industrial.sources import archive_csv, reconstruct


def test_raw_source(tmp_path):
    path = tmp_path / "input.csv"
    raw = b"\xef\xbb\xbfexperiment_id,batch_id,sample_id,x,y\r\na,b,c,1,2\r\n"
    path.write_bytes(raw)
    root = tmp_path / "archive"
    data, manifest = archive_csv(root, path, ("x", "y"))
    assert archive_csv(root, path, ("x", "y")) == (data, manifest)
    other, other_manifest = archive_csv(root, path, ("y", "x"))
    assert other.ref == data.ref
    assert other_manifest != manifest
    assert reconstruct(root, other_manifest) == other
    path.unlink()
    assert reconstruct(root, manifest) == data
    stored = root / "sources" / (data.ref.sha256 + ".csv")
    assert stored.read_bytes() == raw
    stored.write_bytes(raw + b"\n")
    with pytest.raises(ValueError, match="integrity"):
        reconstruct(root, manifest)
