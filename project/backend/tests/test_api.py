"""
API 测试
"""

import pytest


def test_health_check(client):
    """测试健康检查"""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"


def test_root(client):
    """测试根路径"""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data


def test_login(client):
    """测试登录"""
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "admin123"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data["data"]


def test_login_failed(client):
    """测试登录失败"""
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "wrong", "password": "wrong"}
    )
    assert response.status_code == 401


def test_get_stores(client, auth_headers):
    """测试获取店铺列表"""
    response = client.get("/api/v1/stores", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["code"] == 200


def test_create_store(client, auth_headers):
    """测试创建店铺"""
    store_data = {
        "name": "Test Store",
        "marketplace": "US",
        "seller_id": "TEST123"
    }
    response = client.post(
        "/api/v1/stores",
        json=store_data,
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["code"] == 200
    assert data["data"]["name"] == "Test Store"


def test_get_products(client, auth_headers):
    """测试获取商品列表"""
    response = client.get("/api/v1/products", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["code"] == 200


def test_get_monitors_dashboard(client, auth_headers):
    """测试获取监控看板"""
    response = client.get("/api/v1/monitors/dashboard", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["code"] == 200
    assert "summary" in data["data"]
