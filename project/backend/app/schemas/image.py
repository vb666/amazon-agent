"""
图片 Schema
"""

from typing import List, Optional
from pydantic import BaseModel, Field
from datetime import datetime


class ImageGenerateRequest(BaseModel):
    """图片生成请求"""
    sku_ids: List[int] = Field(..., min_items=1, description="SKU ID列表")
    types: List[str] = Field(..., description="图片类型：main/scene/info/size/a_plus")
    template_ids: Optional[List[str]] = Field(None, description="模板ID列表")
    original_images: Optional[List[str]] = Field(None, description="原始图片URL")


class ImageResponse(BaseModel):
    """图片响应"""
    id: int
    sku_id: int
    type: str
    url: str
    template_id: Optional[str]
    sort_order: int
    width: Optional[int]
    height: Optional[int]
    file_size: Optional[int]
    status: str
    created_at: datetime
    
    class Config:
        from_attributes = True


class TemplateCreate(BaseModel):
    """创建模板请求"""
    id: str = Field(..., max_length=50, description="模板ID")
    name: str = Field(..., max_length=100, description="模板名称")
    type: str = Field(..., description="类型：main/scene/info/size/a_plus")
    category: Optional[str] = Field(None, description="品类")
    config: dict = Field(..., description="模板配置")


class TemplateResponse(BaseModel):
    """模板响应"""
    id: str
    name: str
    type: str
    category: Optional[str]
    config: dict
    preview_url: Optional[str]
    is_builtin: bool
    created_at: datetime
    
    class Config:
        from_attributes = True
