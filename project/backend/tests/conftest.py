"""
测试配置 - 使用运行中的后端数据库
"""

import os
import sqlite3
import pytest
from typing import Generator
from fastapi.testclient import TestClient

from main import app

# Use env vars for test credentials, fall back to defaults only in test context
TEST_ADMIN_USER = os.environ.get("TEST_ADMIN_USER", "admin")
TEST_ADMIN_PASS = os.environ.get("TEST_ADMIN_PASS", "admin123")

# Track whether we've already fixed the SQLite tables in this session
_sqlite_fixed = False


def _fix_sqlite_users_table():
    """
    Fix the users table to use INTEGER PRIMARY KEY AUTOINCREMENT.
    SQLAlchemy creates it with BigInteger which does NOT autoincrement in SQLite.
    This causes _ensure_default_admin to fail with NOT NULL constraint on id.
    Also fix operation_logs table for the same reason.
    """
    global _sqlite_fixed
    if _sqlite_fixed:
        return

    from app.core.database import engine
    db_url = str(engine.url)
    if "sqlite" not in db_url:
        _sqlite_fixed = True
        return

    # Extract path from sqlite URL
    db_path = db_url.split("///")[-1] if "///" in db_url else None
    if not db_path or not os.path.exists(db_path):
        return

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Check if users table has BIGINT id (needs fixing)
    cur.execute("PRAGMA table_info(users)")
    columns = cur.fetchall()
    if columns:
        id_col = columns[0]  # id is first column
        # id_col: (cid, name, type, notnull, dflt_value, pk)
        col_type = id_col[2].upper()
        if "BIGINT" in col_type or col_type == "BIGINT":
            # Need to recreate with INTEGER for autoincrement
            # First, save any existing user data
            cur.execute("SELECT * FROM users")
            existing_users = cur.fetchall()

            cur.execute("DROP TABLE users")
            cur.execute("""
                CREATE TABLE users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username VARCHAR(50) UNIQUE NOT NULL,
                    password_hash VARCHAR(255) NOT NULL,
                    email VARCHAR(100) UNIQUE,
                    role VARCHAR(20) NOT NULL DEFAULT 'viewer',
                    is_active BOOLEAN DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Re-insert existing users
            for user in existing_users:
                cur.execute(
                    "INSERT INTO users (id, username, password_hash, email, role, is_active, created_at, updated_at) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    user,
                )

    # Same fix for operation_logs
    cur.execute("PRAGMA table_info(operation_logs)")
    ol_columns = cur.fetchall()
    if ol_columns:
        ol_id_col = ol_columns[0]
        ol_type = ol_id_col[2].upper()
        if "BIGINT" in ol_type:
            cur.execute("DROP TABLE operation_logs")
            cur.execute("""
                CREATE TABLE operation_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id VARCHAR(50),
                    action VARCHAR(20),
                    resource_type VARCHAR(200),
                    resource_id VARCHAR(50),
                    details TEXT,
                    ip_address VARCHAR(50),
                    user_agent VARCHAR(500),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

    # Seed data for tests (INSERT OR IGNORE to avoid conflicts on re-runs)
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
        "INSERT OR IGNORE INTO skus (id, product_id, sku, price, stock, status) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (1, 1, "SKU-SEED-001", 29.99, 100, "active"),
    )
    cur.execute(
        "INSERT OR IGNORE INTO listings (id, sku_id, status) VALUES (?, ?, ?)",
        (1, 1, "draft"),
    )
    cur.execute(
        "INSERT OR IGNORE INTO pipelines (id, input_type, input_value, status) "
        "VALUES (?, ?, ?, ?)",
        (1, "keyword", "seed keyword", "pending"),
    )

    conn.commit()
    conn.close()
    _sqlite_fixed = True


@pytest.fixture
def client() -> Generator:
    """测试客户端 - 直接使用 app 的数据库"""
    with TestClient(app) as c:
        # Fix SQLite BigInteger issue after init_db() runs in lifespan
        _fix_sqlite_users_table()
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
