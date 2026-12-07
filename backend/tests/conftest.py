"""Pytest session isolation: keep tests off production MongoDB and uploads/."""
import os
import shutil
import tempfile
from pathlib import Path

import pytest

_TEST_DB_NAME = f"solar_inspect_pytest_{os.getpid()}"
_TEST_UPLOAD_DIR = Path(tempfile.mkdtemp(prefix="solar_pytest_uploads_"))

# Apply before test modules import `database` or `main` (overrides any local .env).
os.environ["DB_NAME"] = _TEST_DB_NAME
os.environ["UPLOAD_DIR"] = str(_TEST_UPLOAD_DIR)
os.environ.setdefault("AUTH_ENABLED", "false")
os.environ["ALLOW_IN_MEMORY_DEVELOPMENT"] = "true"
os.environ["HYBRID_THERMAL_ENABLED"] = "false"


@pytest.fixture(scope="session", autouse=True)
def _cleanup_pytest_session():
    yield
    try:
        from database import client, storage_mode

        if storage_mode == "mongodb" and _TEST_DB_NAME.startswith("solar_inspect_pytest_"):
            client.drop_database(_TEST_DB_NAME)
    except Exception:
        pass
    shutil.rmtree(_TEST_UPLOAD_DIR, ignore_errors=True)
