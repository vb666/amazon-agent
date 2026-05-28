"""
Listing 合规校验 API 端点
"""

from typing import List
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.core.security import get_current_user
from app.models.user import User
from app.schemas.common import ResponseModel, success_response
from app.validators.listing_validator import listing_validator

router = APIRouter()


class ValidateTitleRequest(BaseModel):
    """标题校验请求"""
    title: str = Field(..., description="标题文本")
    marketplace: str = Field("US", description="站点")


class ValidateBulletPointsRequest(BaseModel):
    """五点描述校验请求"""
    bullets: List[str] = Field(..., description="五点描述列表")


class ValidateSearchTermsRequest(BaseModel):
    """搜索词校验请求"""
    terms: str = Field(..., description="搜索词")
    title: str = Field("", description="标题（用于检查重复）")


class ValidateListingRequest(BaseModel):
    """综合校验请求"""
    title: str = Field(..., description="标题")
    bullets: List[str] = Field(..., description="五点描述")
    search_terms: str = Field("", description="搜索词")
    marketplace: str = Field("US", description="站点")


@router.post(
    "/title",
    response_model=ResponseModel,
    summary="校验标题合规性",
    description="检查标题长度（≤200字符）、违禁词、特殊符号、大写规则",
)
async def validate_title(
    request: ValidateTitleRequest,
    current_user: User = Depends(get_current_user)
):
    """
    校验标题合规性

    - 检查长度（≤200字符）
    - 检查违禁词
    - 检查特殊符号
    - 检查大写规则
    """
    result = listing_validator.validate_title(
        title=request.title,
        marketplace=request.marketplace
    )
    return success_response(data=result.to_dict())


@router.post(
    "/bullet-points",
    response_model=ResponseModel,
    summary="校验五点描述合规性",
    description="检查数量（≤5条）、每条长度（≤500字符）、HTML标签、促销内容",
)
async def validate_bullet_points(
    request: ValidateBulletPointsRequest,
    current_user: User = Depends(get_current_user)
):
    """
    校验五点描述合规性

    - 检查数量（≤5条）
    - 检查每条长度（≤500字符）
    - 检查HTML标签
    - 检查促销内容
    """
    result = listing_validator.validate_bullet_points(
        bullets=request.bullets
    )
    return success_response(data=result.to_dict())


@router.post(
    "/search-terms",
    response_model=ResponseModel,
    summary="校验搜索词合规性",
    description="检查长度（≤250字节）、分隔符、与标题重复",
)
async def validate_search_terms(
    request: ValidateSearchTermsRequest,
    current_user: User = Depends(get_current_user)
):
    """
    校验搜索词合规性

    - 检查长度（≤250字节）
    - 检查分隔符
    - 检查与标题重复
    """
    result = listing_validator.validate_search_terms(
        terms=request.terms,
        title=request.title
    )
    return success_response(data=result.to_dict())


@router.post(
    "/listing",
    response_model=ResponseModel,
    summary="综合校验 Listing",
    description="一次性校验标题、五点描述、搜索词的合规性",
)
async def validate_listing(
    request: ValidateListingRequest,
    current_user: User = Depends(get_current_user)
):
    """
    综合校验 Listing

    一次性校验标题、五点描述、搜索词
    """
    result = listing_validator.validate_listing(
        title=request.title,
        bullets=request.bullets,
        search_terms=request.search_terms,
        marketplace=request.marketplace
    )
    return success_response(data=result)
