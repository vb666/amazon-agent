"""
图片生成服务 - 基于火山引擎 doubao-seedream
"""

import os
import httpx
import base64
from typing import List
from pathlib import Path
from loguru import logger

from app.core.config import settings


class ImageGenerationService:
    """图片生成服务"""
    
    # 图片保存目录
    OUTPUT_DIR = Path(r"F:\ai-demo\agent\project\backend\generated_images")
    
    @classmethod
    def _ensure_output_dir(cls):
        """确保输出目录存在"""
        cls.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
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
        
        payload = {
            "model": settings.VOLCENGINE_IMAGE_MODEL,
            "prompt": prompt,
            "negative_prompt": negative_prompt,
            "width": width,
            "height": height,
            "num_images": num_images,
            "response_format": "b64_json"
        }
        
        try:
            logger.info(f"开始生成图片: {prompt[:50]}...")
            
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(url, json=payload, headers=headers)
                response.raise_for_status()
                result = response.json()
            
            # 保存图片
            image_paths = []
            for i, img_data in enumerate(result.get("data", [])):
                if "b64_json" in img_data:
                    img_bytes = base64.b64decode(img_data["b64_json"])
                    
                    # 生成文件名
                    import time
                    timestamp = int(time.time())
                    filename = f"img_{timestamp}_{i}.png"
                    filepath = ImageGenerationService.OUTPUT_DIR / filename
                    
                    # 保存图片
                    with open(filepath, "wb") as f:
                        f.write(img_bytes)
                    
                    image_paths.append(filename)
                    logger.info(f"图片已保存: {filepath}")
            
            return image_paths
            
        except httpx.HTTPStatusError as e:
            logger.error(f"图片生成 API 错误: {e.response.status_code} - {e.response.text}")
            raise
        except Exception as e:
            logger.error(f"图片生成失败: {e}")
            raise
    
    @staticmethod
    async def generate_product_main_image(
        product_name: str,
        product_type: str,
        color: str = "white",
        style: str = "professional"
    ) -> str:
        """
        生成商品主图（符合 Amazon 主图规范）
        
        Amazon 主图规范：
        - 纯白色背景 RGB(255, 255, 255)
        - 产品占画面 ≥ 85%
        - 最小 1600×1600 像素
        - 无文字、水印、Logo
        """
        prompt = f"""
        Professional Amazon product main image, {product_name} ({product_type}),
        pure white background (RGB 255,255,255), studio lighting, high resolution,
        product centered and occupying 85% of frame, clean and minimal,
        no text, no watermark, no logo, no border,
        professional e-commerce photography, 4K quality, 2000x2000 pixels
        """.strip()
        
        negative_prompt = "blurry, low quality, text, watermark, logo, shadow, reflection, colored background, pattern, texture, border, frame"
        
        images = await ImageGenerationService.generate_image(
            prompt=prompt,
            negative_prompt=negative_prompt,
            width=2000,
            height=2000
        )
        
        return images[0] if images else ""
    
    @staticmethod
    async def generate_product_scene_image(
        product_name: str,
        scene: str = "kitchen",
        style: str = "modern"
    ) -> str:
        """
        生成商品场景图
        
        Args:
            product_name: 产品名称
            scene: 场景
            style: 风格
        
        Returns:
            图片路径
        """
        prompt = f"""
        Lifestyle product photography, {product_name} in a {style} {scene} setting,
        natural lighting, cozy atmosphere, home decor style,
        product in use, realistic environment, high quality photography,
        suitable for Amazon listing lifestyle image
        """.strip()
        
        negative_prompt = "blurry, low quality, text, watermark, logo, unrealistic"
        
        images = await ImageGenerationService.generate_image(
            prompt=prompt,
            negative_prompt=negative_prompt,
            width=1024,
            height=1024
        )
        
        return images[0] if images else ""
    
    @staticmethod
    async def generate_info_graphic(
        product_name: str,
        features: List[str],
        style: str = "modern"
    ) -> str:
        """
        生成卖点信息图
        
        Args:
            product_name: 产品名称
            features: 卖点列表
            style: 风格
        
        Returns:
            图片路径
        """
        features_text = ", ".join(features[:5])
        
        prompt = f"""
        Product infographic design for {product_name},
        highlighting key features: {features_text},
        {style} clean design, white background,
        icons and text layout, professional e-commerce style,
        suitable for Amazon A+ content
        """.strip()
        
        negative_prompt = "blurry, low quality, cluttered, messy, unprofessional"
        
        images = await ImageGenerationService.generate_image(
            prompt=prompt,
            negative_prompt=negative_prompt,
            width=1024,
            height=1024
        )
        
        return images[0] if images else ""


# 全局服务实例
image_gen_service = ImageGenerationService()
