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
    width: int = Field(1024, ge=64, le=4096, description="图片宽度")
    height: int = Field(1024, ge=64, le=4096, description="图片高度")
    num_images: int = Field(1, ge=1, le=4, description="生成数量")


class AgentImageRequest(BaseModel):
    """LangGraph 商业生图套图请求。"""

    product_name: str = Field(..., min_length=1, description="商品名称")
    product_type: str = Field(..., min_length=1, description="商品类型")
    image_types: List[str] = Field(
        default_factory=lambda: ["main", "scene", "info"],
        description="套图类型: main/scene/info/size/a_plus",
    )
    color: str = Field("white", description="商品颜色")
    style: str = Field("modern", description="视觉风格")
    scene: str = Field("home", description="场景")
    marketplace: str = Field("amazon_us", description="目标平台")
    language: str = Field("en", description="图片文案语言")
    product_brief: str = Field("", description="产品 brief")
    negative_prompt: str = Field("", description="全局负面提示词")
    features: Optional[List[str]] = Field(None, description="商品卖点")
    counts: Optional[dict[str, int]] = Field(None, description="每个模块生成数量")
    max_retries: int = Field(1, ge=0, le=3, description="模块生成或质检失败后的重试次数")


@router.post(
    "/agent",
    response_model=ResponseModel,
    summary="LangGraph 商品套图",
    description="按主图、场景图、信息图等节点编排生成商品套图，并返回确定性质检结果",
)
async def generate_agent_images(
    request: AgentImageRequest,
    current_user: User = Depends(get_current_user),
):
    """执行可选 LangGraph 编排；旧生图接口不受影响。"""
    from app.services.image_agent_graph import image_agent_graph

    try:
        result = await image_agent_graph.run(request.model_dump())
        return success_response(data=result)
    except (ValueError, TypeError) as exc:
        raise BusinessLogicError(message=str(exc), code=422)
    except Exception as exc:
        raise BusinessLogicError(message=str(exc))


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
