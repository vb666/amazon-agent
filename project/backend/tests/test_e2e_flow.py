"""
End-to-end integration tests for the Amazon e-commerce agent.

Tests the complete flow: auth -> store -> product -> dashboard -> pipeline -> listings.
Each test is independent and uses the conftest.py fixtures (client, auth_headers).
"""

import uuid
import pytest


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _unique_suffix():
    """Short unique string to avoid collisions with existing data."""
    return uuid.uuid4().hex[:8]


# ---------------------------------------------------------------------------
# a) Login flow
# ---------------------------------------------------------------------------

class TestLoginFlow:
    """Authentication: login, token validation, protected endpoints."""

    def test_login_returns_token(self, client):
        """POST /api/v1/auth/login with valid credentials returns an access token."""
        response = client.post(
            "/api/v1/auth/login",
            json={"username": "admin", "password": "admin123"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 200
        assert "access_token" in data["data"]
        assert data["data"]["token_type"] == "bearer"

    def test_login_wrong_credentials(self, client):
        """POST /api/v1/auth/login with wrong credentials returns 401."""
        response = client.post(
            "/api/v1/auth/login",
            json={"username": "wrong", "password": "wrong"},
        )
        assert response.status_code == 401

    def test_protected_endpoint_without_token(self, client):
        """Accessing a protected endpoint without a token returns 401 or 403."""
        response = client.get("/api/v1/stores")
        assert response.status_code in (401, 403)

    def test_protected_endpoint_with_token(self, client, auth_headers):
        """Accessing a protected endpoint with a valid token succeeds."""
        response = client.get("/api/v1/stores", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 200

    def test_get_current_user(self, client, auth_headers):
        """GET /api/v1/auth/me returns the current user info."""
        response = client.get("/api/v1/auth/me", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 200


# ---------------------------------------------------------------------------
# b) Store management
# ---------------------------------------------------------------------------

class TestStoreManagement:
    """CRUD operations on stores."""

    def test_list_stores(self, client, auth_headers):
        """GET /api/v1/stores returns a list of stores."""
        response = client.get("/api/v1/stores", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 200
        assert isinstance(data["data"], list)
        # Seed store should be present
        assert len(data["data"]) >= 1

    def test_get_store_detail(self, client, auth_headers):
        """GET /api/v1/stores/{id} returns the store detail for the seed store."""
        response = client.get("/api/v1/stores/1", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 200
        assert data["data"]["id"] == 1
        assert data["data"]["name"] == "Seed Store US"
        assert data["data"]["marketplace"] == "US"

    def test_update_store(self, client, auth_headers):
        """PUT /api/v1/stores/{id} updates store fields and returns updated data."""
        new_name = f"Updated Store {_unique_suffix()}"
        response = client.put(
            "/api/v1/stores/1",
            json={"name": new_name},
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 200
        assert data["data"]["name"] == new_name

    def test_create_store(self, client, auth_headers):
        """POST /api/v1/stores creates a new store."""
        sfx = _unique_suffix()
        store_data = {
            "name": f"E2E Store {sfx}",
            "marketplace": "US",
            "seller_id": f"E2E_SELLER_{sfx}",
        }
        response = client.post(
            "/api/v1/stores", json=store_data, headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 200
        assert data["data"]["name"] == store_data["name"]

    def test_update_nonexistent_store(self, client, auth_headers):
        """PUT /api/v1/stores/999999 returns 404."""
        response = client.put(
            "/api/v1/stores/999999",
            json={"name": "Ghost"},
            headers=auth_headers,
        )
        assert response.status_code == 404


# ---------------------------------------------------------------------------
# c) Product management
# ---------------------------------------------------------------------------

class TestProductManagement:
    """CRUD operations on products."""

    def test_list_products(self, client, auth_headers):
        """GET /api/v1/products returns a paginated product list."""
        response = client.get("/api/v1/products", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 200
        body = data["data"]
        assert "items" in body
        assert "total" in body
        assert "page" in body
        assert "page_size" in body
        assert isinstance(body["items"], list)
        assert body["total"] >= 1  # seed product exists

    def test_get_product_detail(self, client, auth_headers):
        """GET /api/v1/products/{id} returns the product detail for the seed product."""
        response = client.get("/api/v1/products/1", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 200
        assert data["data"]["id"] == 1
        assert data["data"]["title_cn"] == "Seed Product"
        assert data["data"]["store_id"] == 1

    def test_create_product(self, client, auth_headers):
        """POST /api/v1/products creates a new product."""
        sfx = _unique_suffix()
        product_data = {
            "store_id": 1,
            "title_cn": f"E2E Test Product {sfx}",
            "category": "Electronics",
            "brand": "TestBrand",
        }
        response = client.post(
            "/api/v1/products", json=product_data, headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 200
        assert data["data"]["title_cn"] == product_data["title_cn"]

    def test_get_nonexistent_product(self, client, auth_headers):
        """GET /api/v1/products/999999 returns 404."""
        response = client.get("/api/v1/products/999999", headers=auth_headers)
        assert response.status_code == 404


# ---------------------------------------------------------------------------
# d) Dashboard
# ---------------------------------------------------------------------------

class TestDashboard:
    """Dashboard summary and recent activity endpoints."""

    def test_dashboard_summary(self, client, auth_headers):
        """GET /api/v1/dashboard/summary returns summary data with all expected fields."""
        response = client.get("/api/v1/dashboard/summary", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 200
        summary = data["data"]
        for field in (
            "total_products",
            "total_skus",
            "active_listings",
            "pending_reviews",
            "total_keywords",
            "total_images",
            "active_pipelines",
            "low_stock_skus",
            "price_alerts",
            "negative_reviews",
        ):
            assert field in summary, f"Missing field: {field}"
        assert summary["total_products"] >= 1

    def test_dashboard_recent_activity(self, client, auth_headers):
        """GET /api/v1/dashboard/recent-activity returns an activity list."""
        response = client.get("/api/v1/dashboard/recent-activity", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 200
        assert isinstance(data["data"], list)

    def test_dashboard_recent_activity_with_limit(self, client, auth_headers):
        """GET /api/v1/dashboard/recent-activity?limit=5 respects the limit."""
        response = client.get(
            "/api/v1/dashboard/recent-activity",
            params={"limit": 5},
            headers=auth_headers,
        )
        assert response.status_code == 200
        activities = response.json()["data"]
        assert isinstance(activities, list)
        assert len(activities) <= 5


# ---------------------------------------------------------------------------
# e) Pipeline
# ---------------------------------------------------------------------------

class TestPipeline:
    """Pipeline start, status, and listing endpoints."""

    def test_list_pipelines(self, client, auth_headers):
        """GET /api/v1/pipeline/list returns a list of pipelines."""
        response = client.get("/api/v1/pipeline/list", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 200

    def test_get_pipeline_status(self, client, auth_headers):
        """GET /api/v1/pipeline/{id} returns the pipeline status for the seed pipeline."""
        response = client.get("/api/v1/pipeline/1", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 200
        assert data["data"]["id"] == 1
        assert data["data"]["input_type"] == "keyword"
        assert data["data"]["input_value"] == "seed keyword"

    def test_start_pipeline_with_keyword(self, client, auth_headers):
        """POST /api/v1/pipeline/start with keyword input creates a pipeline."""
        response = client.post(
            "/api/v1/pipeline/start",
            json={
                "input_type": "keyword",
                "input_value": f"test keyword {_unique_suffix()}",
            },
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 200
        assert "id" in data["data"]

    def test_get_nonexistent_pipeline(self, client, auth_headers):
        """GET /api/v1/pipeline/999999 returns 404."""
        response = client.get("/api/v1/pipeline/999999", headers=auth_headers)
        assert response.status_code == 404


# ---------------------------------------------------------------------------
# f) Listings
# ---------------------------------------------------------------------------

class TestListings:
    """Listing endpoints (list and detail)."""

    def test_list_listings(self, client, auth_headers):
        """GET /api/v1/listings returns a paginated listing collection."""
        response = client.get("/api/v1/listings", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 200
        assert isinstance(data["data"]["items"], list)
        assert len(data["data"]["items"]) >= 1  # seed listing exists

    def test_list_listings_with_status_filter(self, client, auth_headers):
        """GET /api/v1/listings?status=draft filters paginated items by status."""
        response = client.get(
            "/api/v1/listings",
            params={"status": "draft"},
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 200
        for listing in data["data"]["items"]:
            assert listing["status"] == "draft"

    def test_get_listing_detail(self, client, auth_headers):
        """GET /api/v1/listings/{id} returns the listing detail for the seed listing."""
        response = client.get("/api/v1/listings/1", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 200
        assert data["data"]["id"] == 1
        assert data["data"]["sku_id"] == 1

    def test_get_nonexistent_listing(self, client, auth_headers):
        """GET /api/v1/listings/999999 returns 404."""
        response = client.get("/api/v1/listings/999999", headers=auth_headers)
        assert response.status_code == 404
