"""Contract tests for the ecommerce image graph; no external API calls."""

from pathlib import Path

import pytest
from PIL import Image

from app.services.image_agent_graph import (
    ImageAgentGraph,
    compose_plans,
    normalize_request,
)


_TYPE_BY_SIZE = {
    (1500, 1000): "scene",
    (970, 600): "a_plus",
}


class FakeImageProvider:
    def __init__(
        self,
        output_dir: Path,
        *,
        failures=None,
        corrupt_attempts=None,
        missing_attempts=None,
        returned_counts=None,
        actual_sizes=None,
    ):
        self.OUTPUT_DIR = output_dir
        self.failures = dict(failures or {})
        self.corrupt_attempts = dict(corrupt_attempts or {})
        self.missing_attempts = dict(missing_attempts or {})
        self.returned_counts = dict(returned_counts or {})
        self.actual_sizes = dict(actual_sizes or {})
        self.calls = []

    async def generate_image(self, **kwargs):
        image_type = _TYPE_BY_SIZE[(kwargs["width"], kwargs["height"])]
        self.calls.append(image_type)
        call_number = self.calls.count(image_type)

        remaining_failures = self.failures.get(image_type, 0)
        if remaining_failures:
            self.failures[image_type] = remaining_failures - 1
            raise RuntimeError(f"temporary {image_type} failure")

        returned_count = self.returned_counts.get(image_type, kwargs["num_images"])
        paths = []
        for index in range(returned_count):
            filename = f"{image_type}-{call_number}-{index}.png"
            path = self.OUTPUT_DIR / filename
            if self.missing_attempts.get(image_type, 0):
                continue
            if self.corrupt_attempts.get(image_type, 0):
                path.write_bytes(b"not a png")
            else:
                actual_size = self.actual_sizes.get(
                    image_type, (kwargs["width"], kwargs["height"])
                )
                Image.new("RGB", actual_size, "white").save(path)
            paths.append(filename)

        if self.missing_attempts.get(image_type, 0):
            self.missing_attempts[image_type] -= 1
            paths = [f"missing-{image_type}-{call_number}.png"]
        if self.corrupt_attempts.get(image_type, 0):
            self.corrupt_attempts[image_type] -= 1
        return paths


def _request(**overrides):
    request = {
        "product_name": "Mug",
        "product_type": "Kitchenware",
        "image_types": ["a_plus"],
        "max_retries": 1,
    }
    request.update(overrides)
    return request


def test_normalize_and_compose_keep_safe_ecommerce_defaults():
    state = normalize_request(
        {
            "request": {
                "product_name": "  Ceramic Mug ",
                "product_type": "Kitchenware",
                "image_types": "main, scene",
                "negative_prompt": "   ",
            },
            "steps": [],
        }
    )
    assert state["normalized"]["image_types"] == ["main", "scene"]
    assert "watermark" in state["normalized"]["negative_prompt"]
    assert "width" not in state["normalized"]
    assert "height" not in state["normalized"]

    composed = compose_plans(state)
    assert [plan["type"] for plan in composed["plans"]] == ["main", "scene"]
    assert all("no watermark" in plan["prompt"] for plan in composed["plans"])


@pytest.mark.parametrize("image_types", [[], "", ["main", "unknown"]])
def test_normalize_rejects_explicit_empty_or_unknown_image_types(image_types):
    with pytest.raises(ValueError):
        normalize_request(
            {
                "request": {
                    "product_name": "Mug",
                    "product_type": "Kitchenware",
                    "image_types": image_types,
                }
            }
        )


@pytest.mark.asyncio
async def test_graph_routes_only_failed_module_back_to_generation(tmp_path):
    provider = FakeImageProvider(tmp_path, failures={"scene": 1})
    graph = ImageAgentGraph(provider=provider)

    result = await graph.run(
        _request(image_types=["scene", "a_plus"], max_retries=1)
    )

    assert result["status"] == "completed"
    assert result["count"] == 2
    assert result["quality"]["passed"] is True
    assert provider.calls.count("scene") == 2
    assert provider.calls.count("a_plus") == 1
    assert result["steps"] == [
        "normalize",
        "compose",
        "generate",
        "validate",
        "generate",
        "validate",
        "finalize",
    ]
    assert result["images"]["scene"]["attempts"] == 2
    assert result["engine"] == "langgraph"


@pytest.mark.asyncio
async def test_successful_retry_clears_stale_validation_issue(tmp_path):
    provider = FakeImageProvider(tmp_path, corrupt_attempts={"a_plus": 1})
    graph = ImageAgentGraph(provider=provider)

    result = await graph.run(_request(max_retries=1))

    assert result["status"] == "completed"
    assert result["quality"] == {"passed": True, "issues": [], "warnings": []}
    assert result["images"]["a_plus"]["status"] == "success"
    assert result["images"]["a_plus"]["attempts"] == 2
    failed_validation = next(
        event
        for event in result["trace"]
        if event["node"] == "validate" and event["status"] == "failed"
    )
    assert failed_validation["attempt"] == 1
    assert failed_validation["issues"][0]["code"] == "unreadable_image"
    assert failed_validation["will_retry"] is True
    assert result["trace"][-1]["node"] == "finalize"


@pytest.mark.asyncio
async def test_corrupt_file_fails_quality_and_final_status(tmp_path):
    provider = FakeImageProvider(tmp_path, corrupt_attempts={"a_plus": 1})
    graph = ImageAgentGraph(provider=provider)

    result = await graph.run(_request(max_retries=0))

    assert result["status"] == "failed"
    assert result["count"] == 0
    assert result["images"]["a_plus"]["status"] == "failed"
    assert result["quality"]["passed"] is False
    assert {issue["code"] for issue in result["quality"]["issues"]} == {
        "unreadable_image"
    }


@pytest.mark.asyncio
async def test_missing_file_is_retried_then_fails_with_stable_code(tmp_path):
    provider = FakeImageProvider(tmp_path, missing_attempts={"a_plus": 2})
    graph = ImageAgentGraph(provider=provider)

    result = await graph.run(_request(max_retries=1))

    assert result["status"] == "failed"
    assert result["images"]["a_plus"]["attempts"] == 2
    assert provider.calls == ["a_plus", "a_plus"]
    assert result["quality"]["issues"][0]["code"] == "file_not_found"


@pytest.mark.asyncio
async def test_count_mismatch_exhausts_retries_and_is_not_counted(tmp_path):
    provider = FakeImageProvider(tmp_path, returned_counts={"a_plus": 1})
    graph = ImageAgentGraph(provider=provider)

    result = await graph.run(
        _request(counts={"a_plus": 2}, max_retries=1)
    )

    assert result["status"] == "failed"
    assert result["count"] == 0
    assert result["images"]["a_plus"]["attempts"] == 2
    assert result["quality"]["issues"][0]["code"] == "count_mismatch"
    assert list(tmp_path.iterdir()) == []


@pytest.mark.asyncio
async def test_dimension_mismatch_fails_with_stable_code(tmp_path):
    provider = FakeImageProvider(tmp_path, actual_sizes={"a_plus": (900, 600)})
    graph = ImageAgentGraph(provider=provider)

    result = await graph.run(_request(max_retries=0))

    assert result["status"] == "failed"
    assert result["count"] == 0
    assert result["quality"]["issues"][0]["code"] == "dimension_mismatch"
    assert list(tmp_path.iterdir()) == []


@pytest.mark.asyncio
async def test_graph_reports_partial_when_one_module_exhausts_retries(tmp_path):
    provider = FakeImageProvider(tmp_path, failures={"scene": 3})
    graph = ImageAgentGraph(provider=provider)

    result = await graph.run(
        _request(image_types=["scene", "a_plus"], max_retries=1)
    )

    assert result["status"] == "partial"
    assert result["count"] == 1
    assert result["images"]["scene"]["status"] == "failed"
    assert result["images"]["a_plus"]["status"] == "success"
    assert result["quality"]["issues"][0]["code"] == "generation_failed"
