"""
CrewAI API 端点
"""

from typing import List
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.core.security import get_current_user
from app.core.exceptions import ExternalServiceError
from app.models.user import User
from app.schemas.common import ResponseModel, success_response
from app.services.crew_service import crew_service

router = APIRouter()


class ResearchRequest(BaseModel):
    """选品调研请求"""
    category: str = Field(..., description="品类")
    keywords: str = Field(..., description="关键词")


class TitleOptimizeRequest(BaseModel):
    """标题优化请求"""
    product_info: str = Field(..., description="产品信息")
    keywords: str = Field(..., description="目标关键词")


class ImageDesignRequest(BaseModel):
    """图片设计请求"""
    product_info: str = Field(..., description="产品信息")
    selling_points: List[str] = Field(..., description="核心卖点")


class FullProcessRequest(BaseModel):
    """完整流程请求"""
    category: str = Field(..., description="品类")
    keywords: str = Field(..., description="关键词")
    product_info: str = Field(..., description="产品信息")
    selling_points: List[str] = Field(..., description="核心卖点")


@router.post(
    "/research",
    response_model=ResponseModel,
    summary="选品调研",
    description="使用 CrewAI Agent 进行市场分析和选品评估",
)
async def research_product(
    request: ResearchRequest,
    current_user: User = Depends(get_current_user)
):
    """
    选品调研

    使用 CrewAI Agent 进行市场分析和选品评估
    """
    result = await crew_service.research_product(
        category=request.category,
        keywords=request.keywords
    )

    if not result["success"]:
        raise ExternalServiceError(service="CrewAI", message=result["error"])

    return success_response(data=result)


@router.post(
    "/optimize-titles",
    response_model=ResponseModel,
    summary="标题优化",
    description="使用 CrewAI Agent 生成优化的 Amazon 标题",
)
async def optimize_titles(
    request: TitleOptimizeRequest,
    current_user: User = Depends(get_current_user)
):
    """
    标题优化

    使用 CrewAI Agent 生成优化的 Amazon 标题
    """
    result = await crew_service.optimize_titles(
        product_info=request.product_info,
        keywords=request.keywords
    )

    if not result["success"]:
        raise ExternalServiceError(service="CrewAI", message=result["error"])

    return success_response(data=result)


@router.post(
    "/design-images",
    response_model=ResponseModel,
    summary="图片设计",
    description="使用 CrewAI Agent 设计商品图片方案",
)
async def design_images(
    request: ImageDesignRequest,
    current_user: User = Depends(get_current_user)
):
    """
    图片设计

    使用 CrewAI Agent 设计商品图片方案
    """
    result = await crew_service.design_images(
        product_info=request.product_info,
        selling_points=request.selling_points
    )

    if not result["success"]:
        raise ExternalServiceError(service="CrewAI", message=result["error"])

    return success_response(data=result)


@router.post(
    "/full-process",
    response_model=ResponseModel,
    summary="完整流程",
    description="使用 CrewAI 多 Agent 协作完成选品到上架全流程",
)
async def full_process(
    request: FullProcessRequest,
    current_user: User = Depends(get_current_user)
):
    """
    完整流程

    使用 CrewAI 多 Agent 协作完成选品到上架全流程
    """
    result = await crew_service.run_full_process(
        category=request.category,
        keywords=request.keywords,
        product_info=request.product_info,
        selling_points=request.selling_points
    )

    if not result["success"]:
        raise ExternalServiceError(service="CrewAI", message=result["error"])

    return success_response(data=result)
