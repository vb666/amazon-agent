"""
上架记录 Schema
"""

import re
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator
from datetime import datetime


class ListingCreate(BaseModel):
    """创建上架任务"""
    sku_id: int = Field(..., description="SKU ID")
    title_id: Optional[int] = Field(None, description="标题ID")
    auto_publish: bool = Field(False, description="是否自动发布")


class ListingReviewRequest(BaseModel):
    """审核请求"""
    note: Optional[str] = Field(None, max_length=1000, description="审核备注")

    @field_validator("note", mode="before")
    @classmethod
    def strip_note(cls, v: Optional[str]) -> Optional[str]:
        """去除备注首尾空白"""
        if v is not None:
            v = v.strip()
            if not v:
                return None
        return v

    @field_validator("note", mode="after")
    @classmethod
    def sanitize_note(cls, v: Optional[str]) -> Optional[str]:
        """清理备注中的潜在 XSS 内容"""
        if v is not None:
            v = re.sub(r"<[^>]+>", "", v)
            v = re.sub(r"javascript\s*:", "", v, flags=re.IGNORECASE)
        return v


class ListingResponse(BaseModel):
    """上架记录响应"""
    id: int
    sku_id: int
    title_id: Optional[int]
    status: str
    review_note: Optional[str]
    reviewer_id: Optional[int]
    reviewed_at: Optional[datetime]
    amazon_asin: Optional[str]
    amazon_url: Optional[str]
    published_at: Optional[datetime]
    error_message: Optional[str]
    retry_count: int
    created_at: datetime
    updated_at: datetime

    @field_validator("amazon_asin", mode="before")
    @classmethod
    def validate_asin(cls, v: Optional[str]) -> Optional[str]:
        """验证 Amazon ASIN 格式（10位字母数字）"""
        if v is not None:
            v = v.strip().upper()
            if not v:
                return None
            if not re.match(r"^[A-Z0-9]{10}$", v):
                raise ValueError("ASIN 必须是10位字母数字组合")
        return v

    class Config:
        from_attributes = True


class SKUInfo(BaseModel):
    """SKU 基本信息（嵌套在详情中）"""
    id: int
    sku: str
    color: Optional[str] = None
    size: Optional[str] = None
    material: Optional[str] = None
    style: Optional[str] = None
    price: Optional[float] = None
    cost: Optional[float] = None
    shipping_cost: Optional[float] = None
    profit_margin: Optional[float] = None
    stock: int = 0
    fba_stock: int = 0
    upc: Optional[str] = None
    ean: Optional[str] = None
    weight: Optional[float] = None
    length: Optional[float] = None
    width: Optional[float] = None
    height: Optional[float] = None
    status: str = "active"

    class Config:
        from_attributes = True


class TitleInfo(BaseModel):
    """标题基本信息（嵌套在详情中）"""
    id: int
    product_id: int
    content: str
    language: str
    version: int
    score: Optional[float] = None
    keywords: Optional[List[str]] = None
    source: Optional[str] = None
    is_used: bool = False
    created_at: datetime

    class Config:
        from_attributes = True


class ListingDetailResponse(ListingResponse):
    """上架记录详情响应（含关联数据）"""
    sku: Optional[SKUInfo] = None
    title: Optional[TitleInfo] = None
