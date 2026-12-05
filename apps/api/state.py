"""Shared local workbench persistence."""
import os
from pathlib import Path
from apps.api.repositories.storage import Store

store = Store(os.environ.get('INGOT_DB_PATH', str(Path.home() / '.ingot' / 'research.sqlite3')))
