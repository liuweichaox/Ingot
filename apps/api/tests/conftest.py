import pytest
from apps.api.repositories.storage import Store
import apps.api.routers.workbench as api_main

@pytest.fixture(autouse=True)
def isolated_store(tmp_path, monkeypatch):
    monkeypatch.setattr(api_main, "store", Store(tmp_path / "research.sqlite3"))
