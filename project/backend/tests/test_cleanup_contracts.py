from types import SimpleNamespace

import pytest

from app.core.config import settings
from app.core.exceptions import BusinessLogicError, ExternalServiceError
from app.api.v1.endpoints.stores import test_store_connection as store_connection_endpoint
from app.services.ai_service import AIService
from app.services.image_agent_graph import image_agent_graph
from app.services.listing_service import ListingService
from app.services.pipeline_service import PipelineService


def test_public_routes_exclude_retired_experiments(client):
    paths = {route.path for route in client.app.routes}

    assert "/api/v1/image-gen/agent" in paths
    assert "/api/v1/image-gen/generate" in paths
    assert "/api/v1/image-gen/product" not in paths
    assert "/api/v1/image-gen/batch" not in paths
    assert "/api/v1/images/generate" not in paths
    assert "/api/v1/products/crawl" not in paths
    assert not any(path.startswith("/api/v1/crew") for path in paths)
    assert not any(path.startswith("/api/v1/browser") for path in paths)
    assert not any(path.startswith("/api/v1/rpa") for path in paths)


@pytest.mark.asyncio
async def test_store_connection_does_not_report_fake_success():
    class Result:
        def scalar_one_or_none(self):
            return SimpleNamespace(id=1)

    class Session:
        async def execute(self, _query):
            return Result()

    with pytest.raises(BusinessLogicError) as exc_info:
        await store_connection_endpoint(1, Session(), SimpleNamespace(id=1))

    assert exc_info.value.status_code == 501


@pytest.mark.asyncio
async def test_title_generation_requires_a_real_provider(monkeypatch):
    for name in ("MIMO_API_KEY", "OPENAI_API_KEY", "CLAUDE_API_KEY"):
        monkeypatch.setattr(settings, name, None)

    with pytest.raises(ExternalServiceError):
        await AIService.generate_titles(
            product_type="water bottle",
            selling_points=["insulated"],
            target_keywords=["water bottle"],
        )


@pytest.mark.asyncio
async def test_unimplemented_listing_publish_preserves_status():
    listing = SimpleNamespace(status="approved")

    class Result:
        def scalar_one_or_none(self):
            return listing

    class Session:
        async def execute(self, _query):
            return Result()

    with pytest.raises(BusinessLogicError) as exc_info:
        await ListingService.publish_listing(Session(), 1)

    assert exc_info.value.status_code == 501
    assert listing.status == "approved"


@pytest.mark.asyncio
async def test_pipeline_image_stage_uses_shared_image_graph(monkeypatch):
    captured = {}

    async def fake_run(request):
        captured.update(request)
        return {
            "status": "completed",
            "images": {
                "main": {"status": "success", "image_path": "main.png"},
                "scene": {"status": "success", "image_path": "scene.png"},
                "info": {"status": "success", "image_path": "info.png"},
            },
            "quality": {"passed": True, "issues": [], "warnings": []},
            "steps": ["normalize", "compose", "generate", "validate", "finalize"],
        }

    async def discard_event(*_args, **_kwargs):
        return None

    monkeypatch.setattr(image_agent_graph, "run", fake_run)
    service = PipelineService()
    monkeypatch.setattr(service, "_emit_event", discard_event)

    result = await service._exec_image(
        1,
        {
            "research": {
                "product_info": {"title_en": "Travel Mug", "category": "Kitchenware"},
                "selling_points": ["Insulated", "Leak resistant"],
            }
        },
    )

    assert captured["image_types"] == ["main", "scene", "info"]
    assert captured["features"] == ["Insulated", "Leak resistant"]
    assert result["images"] == {
        "main": "main.png",
        "scene": "scene.png",
        "info": "info.png",
    }


def test_title_generation_returns_titles_and_persists_them(client, auth_headers, monkeypatch):
    async def fake_generate_titles(**_kwargs):
        return [
            {
                "content": "Insulated Water Bottle for Travel",
                "score": 8.7,
                "keywords": ["water bottle", "insulated"],
            }
        ]

    monkeypatch.setattr(AIService, "generate_titles", fake_generate_titles)
    response = client.post(
        "/api/v1/titles/generate",
        headers=auth_headers,
        json={
            "product_id": 1,
            "product_type": "water bottle",
            "selling_points": ["insulated"],
            "target_keywords": ["water bottle"],
            "count": 1,
            "language": "en",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["data"]["titles"][0]["content"] == "Insulated Water Bottle for Travel"

    history = client.get("/api/v1/titles/1", headers=auth_headers)
    assert history.status_code == 200
    assert any(
        item["content"] == "Insulated Water Bottle for Travel"
        for item in history.json()["data"]
    )
