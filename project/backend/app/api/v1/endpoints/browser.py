"""
浏览器自动化 API 端点
"""

from typing import List, Optional
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.core.security import get_current_user
from app.core.exceptions import BusinessLogicError
from app.models.user import User
from app.schemas.common import ResponseModel, success_response

router = APIRouter()


class LoginRequest(BaseModel):
    """登录请求"""
    email: str = Field(..., description="Amazon 邮箱")
    password: str = Field(..., description="Amazon 密码")
    mfa_code: Optional[str] = Field(None, description="两步验证码")
    store_id: Optional[int] = Field(None, description="店铺ID（用于获取已保存的凭据）")


class CreateListingRequest(BaseModel):
    """创建 Listing 请求"""
    title: str = Field(..., description="商品标题")
    brand: str = Field(..., description="品牌")
    price: float = Field(..., description="价格")
    category: str = Field("Home & Kitchen", description="品类")
    bullet_points: List[str] = Field(default_factory=list, description="五点描述")
    description: str = Field("", description="商品描述")
    images: List[str] = Field(default_factory=list, description="图片路径列表")
    sku: str = Field("", description="SKU")
    variants: Optional[List[dict]] = Field(None, description="变体列表")


class PublishRequest(BaseModel):
    """发布请求"""
    asin: str = Field(..., description="Amazon ASIN")


@router.post(
    "/login",
    response_model=ResponseModel,
    summary="浏览器自动登录",
    description="使用 Selenium 浏览器自动化登录 Amazon Seller Central，支持 MFA",
)
async def browser_login(
    request: LoginRequest,
    current_user: User = Depends(get_current_user)
):
    """
    浏览器自动化登录 Amazon Seller Central
    """
    from utils.rpa.amazon_browser import AmazonBrowserAutomation
    
    try:
        rpa = AmazonBrowserAutomation(headless=False)
        success = rpa.login(request.email, request.password, request.mfa_code)

        if success:
            return success_response(data={
                "success": True,
                "message": "登录成功"
            })
        else:
            raise BusinessLogicError(message="登录失败")

    except BusinessLogicError:
        raise
    except Exception as e:
        raise BusinessLogicError(message=str(e))


@router.post(
    "/create-listing",
    response_model=ResponseModel,
    summary="浏览器自动创建 Listing",
    description="使用浏览器自动化填写并提交 Amazon Listing",
)
async def browser_create_listing(
    request: CreateListingRequest,
    current_user: User = Depends(get_current_user)
):
    """
    浏览器自动化创建 Listing
    """
    from utils.rpa.amazon_browser import AmazonBrowserAutomation
    
    try:
        rpa = AmazonBrowserAutomation(headless=False)
        
        listing_data = {
            "title": request.title,
            "brand": request.brand,
            "price": request.price,
            "category": request.category,
            "bullet_points": request.bullet_points,
            "description": request.description,
            "images": request.images,
            "sku": request.sku,
            "variants": request.variants
        }
        
        result = rpa.create_listing(listing_data)

        if result["success"]:
            return success_response(data=result)
        else:
            raise BusinessLogicError(message=result.get("error", "创建失败"))

    except BusinessLogicError:
        raise
    except Exception as e:
        raise BusinessLogicError(message=str(e))


@router.post(
    "/publish",
    response_model=ResponseModel,
    summary="浏览器自动发布 Listing",
    description="使用浏览器自动化发布指定 ASIN 的 Listing",
)
async def browser_publish_listing(
    request: PublishRequest,
    current_user: User = Depends(get_current_user)
):
    """
    浏览器自动化发布 Listing
    """
    from utils.rpa.amazon_browser import AmazonBrowserAutomation
    
    try:
        rpa = AmazonBrowserAutomation(headless=False)
        result = rpa.publish_listing(request.asin)

        if result["success"]:
            return success_response(data=result)
        else:
            raise BusinessLogicError(message=result.get("error", "发布失败"))

    except BusinessLogicError:
        raise
    except Exception as e:
        raise BusinessLogicError(message=str(e))


@router.get(
    "/status/{asin}",
    response_model=ResponseModel,
    summary="获取 Listing 状态",
    description="查询指定 ASIN 的 Listing 上架状态",
)
async def get_listing_status(
    asin: str,
    current_user: User = Depends(get_current_user)
):
    """
    获取 Listing 状态
    """
    from utils.rpa.amazon_browser import AmazonBrowserAutomation
    
    try:
        rpa = AmazonBrowserAutomation(headless=False)
        result = rpa.get_listing_status(asin)

        if "error" in result:
            raise BusinessLogicError(message=result["error"])

        return success_response(data=result)

    except BusinessLogicError:
        raise
    except Exception as e:
        raise BusinessLogicError(message=str(e))
