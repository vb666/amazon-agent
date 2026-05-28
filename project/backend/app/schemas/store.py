"""
店铺 Schema
"""

from typing import Optional
from pydantic import BaseModel, Field, field_validator
from datetime import datetime

# 支持的 Amazon 站点列表
MARKETPLACES = {"US", "UK", "DE", "FR", "JP", "CA", "AU", "IT", "ES", "MX", "IN", "BR", "SG", "NL", "SE", "PL", "BE", "TR", "SA", "AE", "EG"}


class StoreBase(BaseModel):
    """店铺基础模型"""
    name: str = Field(..., min_length=1, max_length=100, description="店铺名称")
    marketplace: str = Field("US", description="站点：US/UK/DE/FR/JP/CA/AU 等")
    seller_id: str = Field(..., min_length=1, max_length=50, description="Amazon Seller ID")

    @field_validator("name", mode="before")
    @classmethod
    def strip_name(cls, v: str) -> str:
        """去除店铺名称首尾空白"""
        if v is not None:
            v = v.strip()
            if not v:
                raise ValueError("店铺名称不能为空")
        return v

    @field_validator("marketplace", mode="before")
    @classmethod
    def validate_marketplace(cls, v: str) -> str:
        """验证站点代码"""
        if v is not None:
            v = v.strip().upper()
            if v not in MARKETPLACES:
                raise ValueError(f"站点必须是以下之一: {', '.join(sorted(MARKETPLACES))}")
        return v

    @field_validator("seller_id", mode="before")
    @classmethod
    def validate_seller_id(cls, v: str) -> str:
        """验证 Seller ID 格式"""
        if v is not None:
            v = v.strip()
            if not v:
                raise ValueError("Seller ID 不能为空")
        return v


class StoreCreate(StoreBase):
    """创建店铺请求"""
    api_key: Optional[str] = Field(None, description="API Key")
    api_secret: Optional[str] = Field(None, description="API Secret")
    refresh_token: Optional[str] = Field(None, description="Refresh Token")


class StoreUpdate(BaseModel):
    """更新店铺请求"""
    name: Optional[str] = Field(None, max_length=100, description="店铺名称")
    marketplace: Optional[str] = Field(None, description="站点：US/UK/DE/FR/JP/CA/AU 等")
    api_key: Optional[str] = Field(None, description="API Key")
    api_secret: Optional[str] = Field(None, description="API Secret")
    refresh_token: Optional[str] = Field(None, description="Refresh Token")
    status: Optional[str] = Field(None, description="状态")

    @field_validator("name", mode="before")
    @classmethod
    def strip_name(cls, v: Optional[str]) -> Optional[str]:
        """去除店铺名称首尾空白"""
        if v is not None:
            v = v.strip()
            if not v:
                return None
        return v

    @field_validator("marketplace", mode="before")
    @classmethod
    def validate_marketplace(cls, v: Optional[str]) -> Optional[str]:
        """验证站点代码"""
        if v is not None:
            v = v.strip().upper()
            if v not in MARKETPLACES:
                raise ValueError(f"站点必须是以下之一: {', '.join(sorted(MARKETPLACES))}")
        return v

    @field_validator("status", mode="before")
    @classmethod
    def validate_status(cls, v: Optional[str]) -> Optional[str]:
        """验证状态值"""
        if v is not None:
            v = v.strip().lower()
            allowed = {"active", "inactive", "suspended"}
            if v not in allowed:
                raise ValueError(f"状态必须是以下之一: {', '.join(allowed)}")
        return v


class StoreResponse(StoreBase):
    """店铺响应"""
    id: int
    status: str
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True
