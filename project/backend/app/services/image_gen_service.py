"""
图片生成服务 - 基于火山引擎 doubao-seedream
"""

import httpx
import base64
import math
import time
from io import BytesIO
from typing import List
from pathlib import Path
from loguru import logger
from PIL import Image, ImageOps

from app.core.config import settings


class ImageGenerationService:
    """图片生成服务"""

    API_TARGET_PIXELS = 2048 * 2048
    MAX_OUTPUT_DIMENSION = 4096
    
    # 图片保存目录
    OUTPUT_DIR = Path(settings.GENERATED_IMAGES_DIR)
    
    @classmethod
    def _ensure_output_dir(cls):
        """确保输出目录存在"""
        cls.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    @classmethod
    def _get_api_size(cls, width: int, height: int) -> str:
        """Scale small business dimensions to a model-friendly 2K canvas."""
        if width <= 0 or height <= 0:
            raise ValueError("图片宽高必须大于 0")
        if width > cls.MAX_OUTPUT_DIMENSION or height > cls.MAX_OUTPUT_DIMENSION:
            raise ValueError(f"图片宽高不能超过 {cls.MAX_OUTPUT_DIMENSION}px")
        ratio = width / height
        if not 1 / 16 <= ratio <= 16:
            raise ValueError("图片宽高比必须在 1:16 到 16:1 之间")

        scale = math.sqrt(cls.API_TARGET_PIXELS / (width * height))
        api_width = max(1, round(width * scale))
        api_height = max(1, round(height * scale))
        return f"{api_width}x{api_height}"

    @staticmethod
    def _save_normalized_image(
        image_bytes: bytes,
        filepath: Path,
        width: int,
        height: int,
    ) -> None:
        """Persist a provider image using the exact dimensions promised upstream."""
        with Image.open(BytesIO(image_bytes)) as source:
            source_ratio = source.width / source.height
            target_ratio = width / height
            ratio_error = abs(source_ratio - target_ratio) / target_ratio
            if ratio_error > 0.03:
                raise ValueError(
                    "供应商返回图片宽高比不符: "
                    f"{source.width}x{source.height}, 目标 {width}x{height}"
                )
            normalized = ImageOps.pad(
                source.convert("RGB"),
                (width, height),
                method=Image.Resampling.LANCZOS,
                color="white",
            )
            normalized.save(filepath, format="PNG")

    @staticmethod
    def _get_http_error_message(response: httpx.Response) -> str:
        """Extract the provider's stable error fields without exposing headers."""
        try:
            payload = response.json()
        except ValueError:
            payload = {}
        error = payload.get("error", payload) if isinstance(payload, dict) else {}
        code = error.get("code") if isinstance(error, dict) else None
        message = error.get("message") if isinstance(error, dict) else None
        request_id = (
            error.get("request_id") or payload.get("request_id")
            if isinstance(error, dict) and isinstance(payload, dict)
            else None
        )
        parts = ["火山引擎图片生成失败"]
        if code:
            parts.append(f"[{code}]")
        if message:
            parts.append(str(message))
        if request_id:
            parts.append(f"(request_id: {request_id})")
        if not code and not message:
            parts.append(f"HTTP {response.status_code}")
        return " ".join(parts)
    
    @staticmethod
    async def generate_image(
        prompt: str,
        negative_prompt: str = "",
        width: int = 1024,
        height: int = 1024,
        num_images: int = 1
    ) -> List[str]:
        """
        生成图片
        
        Args:
            prompt: 图片描述
            negative_prompt: 负面提示词
            width: 图片宽度
            height: 图片高度
            num_images: 生成数量
        
        Returns:
            图片路径列表
        """
        if not settings.VOLCENGINE_API_KEY:
            raise ValueError("未配置火山引擎 API Key")
        
        ImageGenerationService._ensure_output_dir()
        
        url = f"{settings.VOLCENGINE_API_BASE}/images/generations"
        
        headers = {
            "Authorization": f"Bearer {settings.VOLCENGINE_API_KEY}",
            "Content-Type": "application/json"
        }
        
        api_size = ImageGenerationService._get_api_size(width, height)
        provider_prompt = prompt.strip()
        if negative_prompt.strip():
            provider_prompt = f"{provider_prompt}\nAvoid: {negative_prompt.strip()}."
        image_paths = []

        try:
            logger.info(f"开始生成图片: {prompt[:50]}...")

            async with httpx.AsyncClient(timeout=120.0) as client:
                for index in range(num_images):
                    payload = {
                        "model": settings.VOLCENGINE_IMAGE_MODEL,
                        "prompt": provider_prompt,
                        "size": api_size,
                        "output_format": "png",
                        "response_format": "b64_json",
                        "watermark": False,
                    }
                    response = await client.post(url, json=payload, headers=headers)
                    response.raise_for_status()
                    data = response.json().get("data", [])
                    if not data or not data[0].get("b64_json"):
                        raise ValueError("图片生成 API 未返回 b64_json 图片数据")

                    image_bytes = base64.b64decode(data[0]["b64_json"])
                    filename = f"img_{time.time_ns()}_{index}.png"
                    filepath = ImageGenerationService.OUTPUT_DIR / filename
                    ImageGenerationService._save_normalized_image(
                        image_bytes,
                        filepath,
                        width,
                        height,
                    )
                    image_paths.append(filename)
                    logger.info(f"图片已保存: {filepath}")

            return image_paths

        except httpx.HTTPStatusError as e:
            message = ImageGenerationService._get_http_error_message(e.response)
            logger.error(message)
            raise RuntimeError(message) from e
        except Exception as e:
            logger.error(f"图片生成失败: {e}")
            raise
        finally:
            if len(image_paths) != num_images:
                for image_path in image_paths:
                    (ImageGenerationService.OUTPUT_DIR / image_path).unlink(missing_ok=True)
    
# 全局服务实例
image_gen_service = ImageGenerationService()
