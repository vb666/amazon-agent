from pathlib import Path
import sqlite3

from app.core.config import settings
from app.core.database import engine


def test_pytest_uses_disposable_database(test_database_path):
    """Tests must never read from or write to the development SQLite file."""
    assert settings.APP_ENV == "test"
    assert Path(engine.url.database).resolve() == test_database_path
    assert settings.DATABASE_URL_SYNC == f"sqlite:///{test_database_path.as_posix()}"
    assert test_database_path.name == "amazon_agent_test.db"
    assert test_database_path.parent.name.startswith("amazon-agent-tests-")

    with sqlite3.connect(test_database_path) as connection:
        for table in ("users", "stores", "titles"):
            columns = connection.execute(f"PRAGMA table_info({table})").fetchall()
            assert columns[0][2] == "INTEGER"


def test_rate_limit_does_not_leak_between_tests(client):
    """Repeated auth requests in one test must not throttle later tests."""
    for _ in range(7):
        response = client.post(
            "/api/v1/auth/login",
            json={"username": "missing-user", "password": "invalid"},
        )
        assert response.status_code != 429
