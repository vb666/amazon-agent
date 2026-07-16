"""Focused tests for the non-persistent competitor analysis workflow."""

import json

import pytest
from pydantic import ValidationError

from app.core.exceptions import ExternalServiceError
from app.schemas.competitor_analysis import CompetitorAnalysisRequest
from app.services.competitor_analysis_service import (
    CompetitorAnalysisService,
    PangolinInfoClient,
)


def test_request_accepts_url_or_asin_and_strictly_validates_amazon():
    assert CompetitorAnalysisRequest(source_url="https://www.amazon.com/dp/b0abc12345").asin == "B0ABC12345"
    assert CompetitorAnalysisRequest(asin="b0abc12345", sku=" SKU-1 ").sku == "SKU-1"
    with pytest.raises(ValidationError):
        CompetitorAnalysisRequest(source_url="https://example.com/dp/B0ABC12345")
    with pytest.raises(ValidationError):
        CompetitorAnalysisRequest(source_url="https://www.amazon.com/dp/B0ABC12345", asin="B0XYZ12345")
    with pytest.raises(ValidationError):
        CompetitorAnalysisRequest(asin="B01")


def test_pangolin_data_json_supports_string_and_object_arrays():
    assert PangolinInfoClient._extract_json_items(
        json.dumps([json.dumps({"asin": "B0ABC12345"})])
    ) == [{"asin": "B0ABC12345"}]
    assert PangolinInfoClient._extract_json_items([{"asin": "B0ABC12345"}]) == [{"asin": "B0ABC12345"}]
    assert PangolinInfoClient._extract_json_items(
        [{"code": 0, "data": {"results": [{"asin": "B0ABC12345"}]}}]
    ) == [{"asin": "B0ABC12345"}]
    with pytest.raises(ExternalServiceError):
        PangolinInfoClient._extract_json_items({"asin": "B0ABC12345"})


def test_pangolin_business_error_is_loud(monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "PANGOLINFO_API_KEY", "test-token")
    class Response:
        def raise_for_status(self):
            return None

        def json(self):
            return {"code": 401, "message": "invalid token"}

    class Client:
        async def post(self, *args, **kwargs):
            return Response()

    async def run():
        await PangolinInfoClient(Client())._request({"parserName": "amzKeyword"})

    with pytest.raises(ExternalServiceError, match="business error"):
        import asyncio
        asyncio.run(run())


def test_candidates_exclude_source_dedupe_and_rank_by_similarity():
    source = CompetitorAnalysisService._normalize_product(
        {"asin": "B0ABC12345", "title": "Stainless Water Bottle", "price": "$20", "star": "4.5"},
        "amz_us",
    )
    ranked = CompetitorAnalysisService._rank_candidates(
        source,
        [
            {"asin": "B0ABC12345", "title": "self", "price": "$1"},
            {"asin": "B0XYZ12345", "title": "Stainless Water Bottle Large", "price": "$21", "reviewCount": "50"},
            {"asin": "B0XYZ12345", "title": "duplicate", "price": "$22", "reviewCount": "500"},
            {"asin": "B0XYZ12346", "title": "Unrelated Chair", "price": "$100", "reviewCount": "1000"},
        ],
        "amz_us",
        3,
    )
    assert [item["asin"] for item in ranked] == ["B0XYZ12345", "B0XYZ12346"]
    assert ranked[0]["similarity_score"] > ranked[1]["similarity_score"]


def test_normalization_preserves_pangolin_rating_count_and_sku_attribute():
    product = CompetitorAnalysisService._normalize_product(
        {
            "asin": "B0ABC12345",
            "title": "Stainless Water Bottle",
            "star": "4.6",
            "rating": "1287",
            "attributes": {"Model Number": "WB-100"},
        },
        "amz_us",
    )
    assert product["rating"] == 4.6
    assert product["review_count"] == 1287
    assert product["sku"] == "WB-100"


@pytest.mark.asyncio
async def test_llm_fallback_is_explicit_in_metadata():
    class Client:
        async def product_detail(self, url):
            return {"asin": "B0ABC12345", "title": "Stainless Water Bottle", "price": "$20", "star": "4.5"}

        async def keyword_search(self, site, keywords):
            return [{"asin": "B0XYZ12345", "title": "Stainless Water Bottle Large", "price": "$21", "star": "4.2"}]

    service = CompetitorAnalysisService(Client(), provider_resolver=lambda: "none")
    result = await service.analyze(CompetitorAnalysisRequest(asin="B0ABC12345", competitor_limit=3))
    assert result["metadata"]["generated_by"] == "deterministic_fallback"
    assert result["metadata"]["llm_provider"] == "none"
    assert result["metadata"]["warnings"]
    assert "no LLM narrative" in result["executive_summary"]


def test_competitor_analysis_requires_authentication(client):
    response = client.post(
        "/api/v1/competitor-analysis/analyze",
        json={"source_url": "https://www.amazon.com/dp/B0ABC12345"},
    )
    # HTTPBearer's default missing-credentials response is 403 in this app.
    assert response.status_code == 403
