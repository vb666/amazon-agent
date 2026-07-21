"""Provider adapter tests; external image APIs are never called."""

import base64
from io import BytesIO

import pytest
import httpx
from PIL import Image

from app.core.config import settings
from app.services.image_gen_service import ImageGenerationService


def _png_bytes(size=(2048, 2048)) -> bytes:
    buffer = BytesIO()
    Image.new("RGB", size, "white").save(buffer, format="PNG")
    return buffer.getvalue()


@pytest.mark.asyncio
async def test_provider_adapter_fulfills_requested_count_and_dimensions(
    monkeypatch,
    tmp_path,
):
    payloads = []
    encoded_image = base64.b64encode(_png_bytes((2508, 1672))).decode("ascii")

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"data": [{"b64_json": encoded_image}]}

    class FakeClient:
        def __init__(self, timeout):
            self.timeout = timeout

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def post(self, url, json, headers):
            payloads.append(json)
            return FakeResponse()

    monkeypatch.setattr(settings, "VOLCENGINE_API_KEY", "test-key")
    monkeypatch.setattr(ImageGenerationService, "OUTPUT_DIR", tmp_path)
    monkeypatch.setattr(
        "app.services.image_gen_service.httpx.AsyncClient",
        FakeClient,
    )

    paths = await ImageGenerationService.generate_image(
        prompt="product in a room",
        width=1500,
        height=1000,
        num_images=2,
    )

    assert len(paths) == 2
    assert len(payloads) == 2
    assert all(payload["size"] == "2508x1672" for payload in payloads)
    assert all("width" not in payload for payload in payloads)
    assert all("height" not in payload for payload in payloads)
    assert all("num_images" not in payload for payload in payloads)
    assert all("negative_prompt" not in payload for payload in payloads)
    assert all(payload["output_format"] == "png" for payload in payloads)
    assert all(payload["watermark"] is False for payload in payloads)
    for path in paths:
        with Image.open(tmp_path / path) as image:
            assert image.size == (1500, 1000)


@pytest.mark.parametrize(
    ("width", "height", "message"),
    [
        (0, 1000, "必须大于 0"),
        (5000, 1000, "不能超过"),
        (64, 4096, "宽高比"),
    ],
)
def test_provider_adapter_rejects_unsupported_output_dimensions(width, height, message):
    with pytest.raises(ValueError, match=message):
        ImageGenerationService._get_api_size(width, height)


def test_provider_adapter_rejects_provider_aspect_ratio_mismatch(tmp_path):
    filepath = tmp_path / "normalized.png"
    with pytest.raises(ValueError, match="宽高比不符"):
        ImageGenerationService._save_normalized_image(
            _png_bytes((2048, 2048)),
            filepath,
            1500,
            1000,
        )
    assert not filepath.exists()


@pytest.mark.asyncio
async def test_provider_adapter_removes_partial_files_when_a_later_image_is_missing(
    monkeypatch,
    tmp_path,
):
    encoded_image = base64.b64encode(_png_bytes()).decode("ascii")
    call_count = 0

    class FakeResponse:
        def __init__(self, data):
            self.data = data

        def raise_for_status(self):
            return None

        def json(self):
            return {"data": self.data}

    class FakeClient:
        def __init__(self, timeout):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def post(self, url, json, headers):
            nonlocal call_count
            call_count += 1
            return FakeResponse([{"b64_json": encoded_image}] if call_count == 1 else [])

    monkeypatch.setattr(settings, "VOLCENGINE_API_KEY", "test-key")
    monkeypatch.setattr(ImageGenerationService, "OUTPUT_DIR", tmp_path)
    monkeypatch.setattr(
        "app.services.image_gen_service.httpx.AsyncClient",
        FakeClient,
    )

    with pytest.raises(ValueError, match="未返回"):
        await ImageGenerationService.generate_image(
            prompt="product",
            width=1200,
            height=1200,
            num_images=2,
        )

    assert list(tmp_path.iterdir()) == []


@pytest.mark.asyncio
async def test_provider_adapter_surfaces_structured_provider_error(monkeypatch, tmp_path):
    class FakeClient:
        def __init__(self, timeout):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def post(self, url, json, headers):
            request = httpx.Request("POST", url)
            response = httpx.Response(
                400,
                request=request,
                json={
                    "error": {
                        "code": "InvalidParameter",
                        "message": "size is not supported",
                    },
                    "request_id": "req-test",
                },
            )
            raise httpx.HTTPStatusError("bad request", request=request, response=response)

    monkeypatch.setattr(settings, "VOLCENGINE_API_KEY", "test-key")
    monkeypatch.setattr(ImageGenerationService, "OUTPUT_DIR", tmp_path)
    monkeypatch.setattr(
        "app.services.image_gen_service.httpx.AsyncClient",
        FakeClient,
    )

    with pytest.raises(RuntimeError, match="InvalidParameter.*size is not supported.*req-test"):
        await ImageGenerationService.generate_image(prompt="product")
