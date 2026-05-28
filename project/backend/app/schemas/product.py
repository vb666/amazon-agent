"""
商品 Schema
"""

import re
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator
from datetime import datetime


class ProductBase(BaseModel):
    """商品基础模型"""
    title_cn: Optional[str] = Field(None, max_length=500, description="中文标题")
    title_en: Optional[str] = Field(None, max_length=500, description="英文标题")
    category: Optional[str] = Field(None, max_length=200, description="主类目")
    sub_category: Optional[str] = Field(None, max_length=200, description="子类目")
    brand: Optional[str] = Field(None, max_length=100, description="品牌")

    @field_validator("title_cn", "title_en", "category", "sub_category", "brand", mode="before")
    @classmethod
    def strip_whitespace(cls, v: Optional[str]) -> Optional[str]:
        """去除字符串首尾空白"""
        if v is not None:
            v = v.strip()
            if not v:
                return None
        return v

    @field_validator("title_cn", "title_en", mode="after")
    @classmethod
    def sanitize_title(cls, v: Optional[str]) -> Optional[str]:
        """清理标题中的潜在 XSS 内容"""
        if v is not None:
            # 移除 HTML 标签
            v = re.sub(r"<[^>]+>", "", v)
            # 移除 javascript: 协议
            v = re.sub(r"javascript\s*:", "", v, flags=re.IGNORECASE)
        return v


class ProductCreate(ProductBase):
    """创建商品请求"""
    store_id: int = Field(..., description="所属店铺ID")
    selling_points: Optional[List[str]] = Field(None, description="核心卖点")
    source_url: Optional[str] = Field(None, description="来源URL")
    source_platform: Optional[str] = Field(None, description="来源平台")

    @field_validator("source_url", mode="before")
    @classmethod
    def validate_source_url(cls, v: Optional[str]) -> Optional[str]:
        """验证来源 URL 格式"""
        if v is not None:
            v = v.strip()
            if not v:
                return None
            if not re.match(r"^https?://", v):
                raise ValueError("来源URL必须以 http:// 或 https:// 开头")
        return v


class ProductUpdate(BaseModel):
    """更新商品请求"""
    title_cn: Optional[str] = Field(None, max_length=500, description="中文标题")
    title_en: Optional[str] = Field(None, max_length=500, description="英文标题")
    category: Optional[str] = Field(None, max_length=200, description="类目")
    brand: Optional[str] = Field(None, max_length=100, description="品牌")
    description: Optional[str] = Field(None, max_length=5000, description="描述")
    selling_points: Optional[List[str]] = Field(None, description="卖点")
    status: Optional[str] = Field(None, description="状态")

    @field_validator("title_cn", "title_en", "category", "brand", mode="before")
    @classmethod
    def strip_whitespace(cls, v: Optional[str]) -> Optional[str]:
        """去除字符串首尾空白"""
        if v is not None:
            v = v.strip()
            if not v:
                return None
        return v

    @field_validator("title_cn", "title_en", mode="after")
    @classmethod
    def sanitize_title(cls, v: Optional[str]) -> Optional[str]:
        """清理标题中的潜在 XSS 内容"""
        if v is not None:
            v = re.sub(r"<[^>]+>", "", v)
            v = re.sub(r"javascript\s*:", "", v, flags=re.IGNORECASE)
        return v

    @field_validator("status", mode="before")
    @classmethod
    def validate_status(cls, v: Optional[str]) -> Optional[str]:
        """验证状态值"""
        if v is not None:
            v = v.strip().lower()
            allowed = {"active", "inactive", "draft", "archived"}
            if v not in allowed:
                raise ValueError(f"状态必须是以下之一: {', '.join(allowed)}")
        return v


class ProductResponse(ProductBase):
    """商品响应"""
    id: int
    store_id: int
    spu: Optional[str]
    title_en: Optional[str]
    description: Optional[str]
    selling_points: Optional[List[str]]
    source_url: Optional[str]
    source_platform: Optional[str]
    status: str
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class CrawlRequest(BaseModel):
    """采集请求"""
    source: str = Field(..., description="来源：1688/alibaba")
    urls: List[str] = Field(..., min_items=1, description="采集URL列表")
    store_id: int = Field(..., description="目标店铺ID")
