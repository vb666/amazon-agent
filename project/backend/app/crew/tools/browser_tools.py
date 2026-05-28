"""
CrewAI 浏览器自动化工具
"""

import sys
from pathlib import Path
from typing import Optional, Type
from crewai.tools import BaseTool
from pydantic import BaseModel, Field

# 添加项目根目录到路径 (F:\ai-demo\agent)
root_dir = Path(__file__).parent.parent.parent.parent.parent.parent
sys.path.insert(0, str(root_dir))

from utils.rpa.amazon_browser import AmazonBrowserAutomation


class LoginInput(BaseModel):
    """登录输入"""
    email: str = Field(..., description="Amazon 邮箱")
    password: str = Field(..., description="Amazon 密码")
    mfa_code: Optional[str] = Field(None, description="两步验证码")


class CreateListingInput(BaseModel):
    """创建 Listing 输入"""
    title: str = Field(..., description="商品标题")
    brand: str = Field(..., description="品牌")
    price: float = Field(..., description="价格")
    category: str = Field("Home & Kitchen", description="品类")
    bullet_points: list = Field(default_factory=list, description="五点描述")
    description: str = Field("", description="商品描述")
    images: list = Field(default_factory=list, description="图片路径列表")
    sku: str = Field("", description="SKU")


class PublishListingInput(BaseModel):
    """发布 Listing 输入"""
    asin: str = Field(..., description="Amazon ASIN")


class AmazonLoginTool(BaseTool):
    """Amazon 登录工具"""
    name: str = "amazon_login"
    description: str = "登录 Amazon Seller Central 账号"
    args_schema: Type[BaseModel] = LoginInput
    
    def _run(self, email: str, password: str, mfa_code: Optional[str] = None) -> str:
        """执行登录"""
        try:
            rpa = AmazonBrowserAutomation(headless=False)
            success = rpa.login(email, password, mfa_code)
            
            if success:
                return "登录成功"
            else:
                return "登录失败，请检查账号密码"
        except Exception as e:
            return f"登录异常: {str(e)}"


class CreateListingTool(BaseTool):
    """创建 Listing 工具"""
    name: str = "create_amazon_listing"
    description: str = "在 Amazon Seller Central 创建新的商品 Listing"
    args_schema: Type[BaseModel] = CreateListingInput
    
    def _run(
        self,
        title: str,
        brand: str,
        price: float,
        category: str = "Home & Kitchen",
        bullet_points: list = None,
        description: str = "",
        images: list = None,
        sku: str = ""
    ) -> str:
        """创建 Listing"""
        try:
            rpa = AmazonBrowserAutomation(headless=False)
            
            listing_data = {
                "title": title,
                "brand": brand,
                "price": price,
                "category": category,
                "bullet_points": bullet_points or [],
                "description": description,
                "images": images or [],
                "sku": sku
            }
            
            result = rpa.create_listing(listing_data)
            
            if result["success"]:
                return f"Listing 创建成功，ASIN: {result.get('asin', '未知')}"
            else:
                return f"Listing 创建失败: {result.get('error', '未知错误')}"
                
        except Exception as e:
            return f"创建 Listing 异常: {str(e)}"


class PublishListingTool(BaseTool):
    """发布 Listing 工具"""
    name: str = "publish_amazon_listing"
    description: str = "发布 Amazon Listing（从草稿状态变为在售状态）"
    args_schema: Type[BaseModel] = PublishListingInput
    
    def _run(self, asin: str) -> str:
        """发布 Listing"""
        try:
            rpa = AmazonBrowserAutomation(headless=False)
            result = rpa.publish_listing(asin)
            
            if result["success"]:
                return f"Listing 发布成功: {asin}"
            else:
                return f"Listing 发布失败: {result.get('error', '未知错误')}"
                
        except Exception as e:
            return f"发布 Listing 异常: {str(e)}"


class GetListingStatusTool(BaseTool):
    """获取 Listing 状态工具"""
    name: str = "get_listing_status"
    description: str = "获取 Amazon Listing 的当前状态"
    args_schema: Type[BaseModel] = PublishListingInput
    
    def _run(self, asin: str) -> str:
        """获取状态"""
        try:
            rpa = AmazonBrowserAutomation(headless=False)
            result = rpa.get_listing_status(asin)
            
            if "error" in result:
                return f"获取状态失败: {result['error']}"
            else:
                return f"ASIN: {result['asin']}, 状态: {result['status']}"
                
        except Exception as e:
            return f"获取状态异常: {str(e)}"


# 导出工具列表
amazon_browser_tools = [
    AmazonLoginTool(),
    CreateListingTool(),
    PublishListingTool(),
    GetListingStatusTool()
]
