"""
RPA 自动化 API 端点
"""

from typing import List
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.core.security import get_current_user
from app.core.exceptions import BusinessLogicError
from app.models.user import User
from app.schemas.common import ResponseModel, success_response

router = APIRouter()


class RPALoginRequest(BaseModel):
    """RPA 登录请求"""
    store_id: int = Field(..., description="店铺ID")
    email: str = Field(..., description="Amazon 邮箱")
    password: str = Field(..., description="Amazon 密码")


class CreateListingRequest(BaseModel):
    """创建 Listing 请求"""
    store_id: int = Field(..., description="店铺ID")
    title: str = Field(..., description="标题")
    brand: str = Field(..., description="品牌")
    price: float = Field(..., description="价格")
    bullet_points: List[str] = Field(default_factory=list, description="五点描述")
    description: str = Field("", description="产品描述")
    images: List[str] = Field(default_factory=list, description="图片路径列表")
    category: str = Field("", description="品类")


@router.post(
    "/login",
    response_model=ResponseModel,
    summary="RPA 登录 Amazon",
    description="使用 Selenium 自动登录 Amazon Seller Central",
)
async def rpa_login(
    request: RPALoginRequest,
    current_user: User = Depends(get_current_user)
):
    """
    登录 Amazon Seller Central

    使用 Selenium 自动登录 Amazon 卖家中心
    """
    from utils.rpa.amazon_rpa import AmazonRPA

    rpa = AmazonRPA(headless=False)

    try:
        success = rpa.login(request.email, request.password)
        if success:
            return success_response(data={
                "status": "success",
                "message": "登录成功"
            })
        else:
            raise BusinessLogicError(message="登录失败，请检查账号密码")
    except BusinessLogicError:
        raise
    except Exception as e:
        raise BusinessLogicError(message=f"登录异常: {str(e)}")
    finally:
        rpa.close()


@router.post(
    "/create-listing",
    response_model=ResponseModel,
    summary="RPA 创建 Listing",
    description="使用 RPA 自动填写 Amazon Listing 信息并提交",
)
async def create_listing(
    request: CreateListingRequest,
    current_user: User = Depends(get_current_user)
):
    """
    创建 Amazon Listing

    使用 RPA 自动填写 Listing 信息并提交
    """
    from utils.rpa.amazon_rpa import AmazonRPA

    rpa = AmazonRPA(headless=False)

    try:
        listing_data = {
            "title": request.title,
            "brand": request.brand,
            "price": request.price,
            "bullet_points": request.bullet_points,
            "description": request.description,
            "images": request.images,
            "category": request.category,
        }

        result = rpa.create_listing(listing_data)

        if result.get("success"):
            # 更新数据库中的 Listing 状态
            from app.core.database import async_session_factory
            from app.models.listing import Listing
            from sqlalchemy import select

            async with async_session_factory() as db:
                # 这里可以添加更新 Listing 状态的逻辑
                pass

            return success_response(data={
                "status": "success",
                "asin": result.get("asin"),
                "message": "Listing 创建成功"
            })
        else:
            raise BusinessLogicError(message=f"创建失败: {result.get('error', 'Unknown error')}")
    except BusinessLogicError:
        raise
    except Exception as e:
        raise BusinessLogicError(message=f"创建异常: {str(e)}")
    finally:
        rpa.close()


@router.post(
    "/upload-images",
    response_model=ResponseModel,
    summary="RPA 上传图片",
    description="使用 RPA 自动上传商品图片到 Amazon",
)
async def upload_images(
    asin: str,
    images: List[str],
    current_user: User = Depends(get_current_user)
):
    """
    上传商品图片

    使用 RPA 自动上传图片到 Amazon
    """
    from utils.rpa.amazon_rpa import AmazonRPA

    rpa = AmazonRPA(headless=False)

    try:
        success = rpa.upload_images(asin, images)
        if success:
            return success_response(data={
                "status": "success",
                "message": "图片上传成功"
            })
        else:
            raise BusinessLogicError(message="图片上传失败")
    except BusinessLogicError:
        raise
    except Exception as e:
        raise BusinessLogicError(message=f"上传异常: {str(e)}")
    finally:
        rpa.close()


@router.get(
    "/status/{asin}",
    response_model=ResponseModel,
    summary="获取 Listing 状态",
    description="检查指定 ASIN 的 Listing 是否已上架",
)
async def get_listing_status(
    asin: str,
    current_user: User = Depends(get_current_user)
):
    """
    获取 Listing 状态

    检查 Listing 是否已上架
    """
    # 这里可以添加查询 Listing 状态的逻辑
    return success_response(data={
        "asin": asin,
        "status": "unknown",
        "message": "状态查询功能待实现"
    })
