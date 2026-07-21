"""Pytest fixtures backed by an isolated temporary SQLite database."""

import asyncio
import os
import sqlite3
import tempfile
from pathlib import Path
import pytest
from typing import Generator
from fastapi.testclient import TestClient

# Settings and the application are constructed during import, so the test
# environment must be selected before importing either one.
_TEST_DB_DIR = tempfile.TemporaryDirectory(
    prefix="amazon-agent-tests-",
    ignore_cleanup_errors=True,
)
TEST_DATABASE_PATH = Path(_TEST_DB_DIR.name, "amazon_agent_test.db").resolve()
os.environ["APP_ENV"] = "test"
os.environ["APP_DEBUG"] = "false"
os.environ["DATABASE_TYPE"] = "sqlite"
os.environ["SQLITE_DATABASE_PATH"] = str(TEST_DATABASE_PATH)
os.environ["LOG_FILE"] = str(Path(_TEST_DB_DIR.name, "test.log"))

import app.core.database as database
import app.models  # noqa: F401 - register every model with Base.metadata
import main as main_module

app = main_module.app

# Audit persistence is orthogonal to API tests and otherwise leaves a
# background SQLite writer alive while pytest tears down the temporary file.
async def _discard_audit_log(**_kwargs):
    return None


main_module.start_audit_worker = lambda: None
main_module.stop_audit_worker = lambda: None
main_module.log_operation = _discard_audit_log

# Use env vars for test credentials, fall back to defaults only in test context
TEST_ADMIN_USER = os.environ.get("TEST_ADMIN_USER", "admin")
TEST_ADMIN_PASS = os.environ.get("TEST_ADMIN_PASS", "admin123")

def _seed_test_database():
    """Insert the minimal stable records shared by API tests."""
    db_path = str(TEST_DATABASE_PATH)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        "INSERT OR IGNORE INTO stores (id, name, marketplace, seller_id, status) "
        "VALUES (?, ?, ?, ?, ?)",
        (1, "Seed Store US", "US", "SEED_SELLER_001", "active"),
    )
    cur.execute(
        "INSERT OR IGNORE INTO products (id, store_id, title_cn, title_en, category, brand, status) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (1, 1, "Seed Product", "Seed Product EN", "Electronics", "TestBrand", "draft"),
    )
    cur.execute(
        "INSERT OR IGNORE INTO skus (id, product_id, sku, price, stock, fba_stock, status) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (1, 1, "SKU-SEED-001", 29.99, 100, 0, "active"),
    )
    cur.execute(
        "INSERT OR IGNORE INTO listings (id, sku_id, status, retry_count) "
        "VALUES (?, ?, ?, ?)",
        (1, 1, "draft", 0),
    )
    cur.execute(
        "INSERT OR IGNORE INTO pipelines (id, input_type, input_value, status) "
        "VALUES (?, ?, ?, ?)",
        (1, "keyword", "seed keyword", "pending"),
    )

    conn.commit()
    conn.close()


@pytest.fixture(scope="session", autouse=True)
def test_database_path():
    """Create one disposable schema for this pytest session."""
    asyncio.run(database.init_db())
    _seed_test_database()
    yield TEST_DATABASE_PATH
    from loguru import logger

    logger.remove()
    asyncio.run(database.engine.dispose())
    _TEST_DB_DIR.cleanup()


@pytest.fixture
def client(test_database_path) -> Generator:
    """Test client connected only to the disposable SQLite schema."""
    with TestClient(app) as c:
        yield c


@pytest.fixture
def auth_headers(client) -> dict:
    """认证头"""
    response = client.post(
        "/api/v1/auth/login",
        json={"username": TEST_ADMIN_USER, "password": TEST_ADMIN_PASS},
    )
    token = response.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}
