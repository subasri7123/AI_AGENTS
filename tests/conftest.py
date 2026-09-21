import sys
import pytest
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from core.database import init_db, set_db_path, DB

@pytest.fixture(autouse=True)
def isolated_test_db(tmp_path):
    test_db = tmp_path / "test_agent.db"
    set_db_path(test_db)
    init_db()
    yield test_db
