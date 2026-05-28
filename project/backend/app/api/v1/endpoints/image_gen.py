"""
图片生成 API 端点
"""

from typing import List, Optional
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.core.security import get_current_user
from app.core.exceptions import BusinessLogicError
from app.models.user import User
from app.schemas.common import ResponseModel, success_response

router = APIRouter()


class GenerateImageRequest(BaseModel):
    """生成图片请求"""
    prompt: str = Field(..., description="图片描述")
    negative_prompt: str = Field("", description="负面提示词")
    width: int = Field(1024, description="图片宽度")
    height: int = Field(1024, description="图片高度")
    num_images: int = Field(1, ge=1, le=4, description="生成数量")


class ProductImageRequest(BaseModel):
    """商品图片请求"""
    product_name: str = Field(..., description="产品名称")
    product_type: str = Field(..., description="产品类型")
    image_type: str = Field("main", description="图片类型: main/scene/info")
    color: str = Field("white", description="背景颜色")
    style: str = Field("modern", description="风格")
    features: Optional[List[str]] = Field(None, description="卖点列表（信息图用）")


@router.post(
    "/generate",
    response_model=ResponseModel,
    summary="AI 生成图片",
    description="使用火山引擎 doubao-seedream 模型根据 prompt 生成图片",
)
async def generate_image(
    request: GenerateImageRequest,
    current_user: User = Depends(get_current_user)
):
    """
    AI 生成图片

    使用火山引擎 doubao-seedream 模型生成图片
    """
    from app.services.image_gen_service import image_gen_service
    
    try:
        image_paths = await image_gen_service.generate_image(
            prompt=request.prompt,
            negative_prompt=request.negative_prompt,
            width=request.width,
            height=request.height,
            num_images=request.num_images
        )

        return success_response(data={
            "images": image_paths,
            "count": len(image_paths)
        })
    except Exception as e:
        raise BusinessLogicError(message=str(e))


@router.post(
    "/product",
    response_model=ResponseModel,
    summary="生成商品图片",
    description="根据商品信息生成主图/场景图/信息图",
)
async def generate_product_image(
    request: ProductImageRequest,
    current_user: User = Depends(get_current_user)
):
    """
    生成商品图片

    支持主图、场景图、信息图
    """
    from app.services.image_gen_service import image_gen_service
    
    try:
        if request.image_type == "main":
            image_path = await image_gen_service.generate_product_main_image(
                product_name=request.product_name,
                product_type=request.product_type,
                color=request.color,
                style=request.style
            )
        elif request.image_type == "scene":
            image_path = await image_gen_service.generate_product_scene_image(
                product_name=request.product_name,
                scene=request.style,
                style=request.style
            )
        elif request.image_type == "info":
            features = request.features or ["High Quality", "Durable", "Modern Design"]
            image_path = await image_gen_service.generate_info_graphic(
                product_name=request.product_name,
                features=features,
                style=request.style
            )
        else:
            raise BusinessLogicError(message=f"不支持的图片类型: {request.image_type}")

        return success_response(data={
            "image_path": image_path,
            "image_type": request.image_type
        })
    except BusinessLogicError:
        raise
    except Exception as e:
        raise BusinessLogicError(message=str(e))


@router.post(
    "/batch",
    response_model=ResponseModel,
    summary="批量生成商品图片",
    description="一键生成主图+场景图+信息图三类商品图片",
)
async def batch_generate_product_images(
    product_name: str,
    product_type: str,
    current_user: User = Depends(get_current_user)
):
    """
    批量生成商品图片（主图+场景图+信息图）
    """
    from app.services.image_gen_service import image_gen_service
    
    try:
        results = {}
        
        # 生成主图
        main_image = await image_gen_service.generate_product_main_image(
            product_name=product_name,
            product_type=product_type
        )
        results["main"] = main_image
        
        # 生成场景图
        scene_image = await image_gen_service.generate_product_scene_image(
            product_name=product_name,
            scene="kitchen"
        )
        results["scene"] = scene_image
        
        # 生成信息图
        info_image = await image_gen_service.generate_info_graphic(
            product_name=product_name,
            features=["Premium Quality", "Modern Design", "Easy to Use"]
        )
        results["info"] = info_image

        return success_response(data={
            "images": results,
            "count": len(results)
        })
    except Exception as e:
        raise BusinessLogicError(message=str(e))
