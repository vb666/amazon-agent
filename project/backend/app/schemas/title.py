"""
标题 Schema
"""

import re
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator
from datetime import datetime

# 支持的语言列表
SUPPORTED_LANGUAGES = {"en", "de", "fr", "ja", "es", "it"}


class TitleGenerateRequest(BaseModel):
    """标题生成请求"""
    product_id: int = Field(..., description="商品ID")
    product_type: str = Field(..., min_length=1, max_length=100, description="产品类型")
    selling_points: List[str] = Field(..., min_length=1, description="核心卖点")
    target_keywords: List[str] = Field(..., min_length=1, description="目标关键词")
    count: int = Field(5, ge=1, le=10, description="生成数量")
    language: str = Field("en", description="语言：en/de/fr/ja/es/it")

    @field_validator("product_type", mode="before")
    @classmethod
    def strip_product_type(cls, v: str) -> str:
        """去除产品类型首尾空白"""
        if v is not None:
            v = v.strip()
            if not v:
                raise ValueError("产品类型不能为空")
        return v

    @field_validator("language", mode="before")
    @classmethod
    def validate_language(cls, v: str) -> str:
        """验证语言代码"""
        if v is not None:
            v = v.strip().lower()
            if v not in SUPPORTED_LANGUAGES:
                raise ValueError(f"语言必须是以下之一: {', '.join(sorted(SUPPORTED_LANGUAGES))}")
        return v

    @field_validator("selling_points", "target_keywords", mode="before")
    @classmethod
    def strip_list_items(cls, v: List[str]) -> List[str]:
        """去除列表中每项的首尾空白，过滤空项"""
        if v is not None:
            cleaned = [item.strip() for item in v if item.strip()]
            if not cleaned:
                raise ValueError("列表不能为空")
            return cleaned
        return v


class TitleUpdate(BaseModel):
    """标题更新请求"""
    content: Optional[str] = Field(None, max_length=200, description="标题内容（Amazon 限制200字符）")

    @field_validator("content", mode="before")
    @classmethod
    def strip_content(cls, v: Optional[str]) -> Optional[str]:
        """去除标题首尾空白"""
        if v is not None:
            v = v.strip()
            if not v:
                return None
        return v

    @field_validator("content", mode="after")
    @classmethod
    def sanitize_content(cls, v: Optional[str]) -> Optional[str]:
        """清理标题中的潜在 XSS 内容"""
        if v is not None:
            v = re.sub(r"<[^>]+>", "", v)
            v = re.sub(r"javascript\s*:", "", v, flags=re.IGNORECASE)
        return v


class TitleResponse(BaseModel):
    """标题响应"""
    id: int
    product_id: int
    content: str
    language: str
    version: int
    score: Optional[float]
    keywords: Optional[List[str]]
    source: Optional[str]
    is_used: bool
    created_at: datetime

    @field_validator("content", mode="before")
    @classmethod
    def validate_content_length(cls, v: str) -> str:
        """验证标题长度（Amazon 限制200字符）"""
        if v is not None and len(v) > 200:
            raise ValueError("标题内容不能超过200个字符（Amazon 限制）")
        return v

    class Config:
        from_attributes = True
