"""Regression tests for durable product deletion."""

import sqlite3
import uuid


def _create_product(client, auth_headers):
    response = client.post(
        "/api/v1/products",
        json={"store_id": 1, "title_cn": f"Delete regression {uuid.uuid4().hex}"},
        headers=auth_headers,
    )
    assert response.status_code == 200
    return response.json()["data"]["id"]


def test_delete_product_is_persisted(client, auth_headers):
    """A successful DELETE must remain deleted in the next request/session."""
    product_id = _create_product(client, auth_headers)

    response = client.delete(f"/api/v1/products/{product_id}", headers=auth_headers)

    assert response.status_code == 200
    assert client.get(
        f"/api/v1/products/{product_id}", headers=auth_headers
    ).status_code == 404


def test_delete_product_preserves_pipeline_history(
    client, auth_headers, test_database_path
):
    """Deleting a product must detach, rather than discard, its pipeline history."""
    product_id = _create_product(client, auth_headers)
    pipeline_id = uuid.uuid4().int % 1_000_000_000
    with sqlite3.connect(test_database_path) as connection:
        connection.execute(
            "INSERT INTO pipelines "
            "(id, product_id, input_type, input_value, status) VALUES (?, ?, ?, ?, ?)",
            (pipeline_id, product_id, "keyword", "delete regression", "completed"),
        )

    response = client.delete(f"/api/v1/products/{product_id}", headers=auth_headers)

    assert response.status_code == 200
    with sqlite3.connect(test_database_path) as connection:
        row = connection.execute(
            "SELECT product_id FROM pipelines WHERE id = ?", (pipeline_id,)
        ).fetchone()
    assert row == (None,)
