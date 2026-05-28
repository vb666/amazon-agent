"""
数据导入 Schema
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ImportError(BaseModel):
    """导入错误详情"""
    row: int = Field(..., description="出错的行号")
    field: str = Field("", description="出错的字段名")
    message: str = Field(..., description="错误描述")


class ImportResult(BaseModel):
    """导入结果"""
    total: int = Field(..., description="总行数")
    success: int = Field(..., description="成功导入数")
    failed: int = Field(..., description="失败数")
    errors: List[ImportError] = Field(default_factory=list, description="错误详情列表")
    skipped: int = Field(0, description="跳过的行数（空行等）")


class ColumnMapping(BaseModel):
    """列名映射配置"""
    source_column: str = Field(..., description="源文件列名")
    target_field: str = Field(..., description="目标模型字段")


class ImportPreview(BaseModel):
    """导入预览"""
    headers: List[str] = Field(..., description="文件列名列表")
    preview_rows: List[Dict[str, Any]] = Field(..., description="预览数据行")
    total_rows: int = Field(..., description="总数据行数")
    suggested_mapping: Optional[Dict[str, str]] = Field(None, description="建议的列名映射")


class ProductImportRow(BaseModel):
    """商品导入行验证"""
    title_cn: Optional[str] = Field(None, max_length=500, description="中文标题")
    title_en: Optional[str] = Field(None, max_length=500, description="英文标题")
    category: Optional[str] = Field(None, max_length=200, description="品类")
    sub_category: Optional[str] = Field(None, max_length=200, description="子品类")
    brand: Optional[str] = Field(None, max_length=100, description="品牌")
    description: Optional[str] = Field(None, max_length=5000, description="描述")
    source_url: Optional[str] = Field(None, max_length=500, description="来源链接")
    source_platform: Optional[str] = Field(None, max_length=20, description="来源平台")
    selling_points: Optional[List[str]] = Field(None, description="核心卖点")
    store_id: Optional[int] = Field(None, description="店铺ID")


class KeywordImportRow(BaseModel):
    """关键词导入行验证"""
    word: str = Field(..., min_length=1, max_length=200, description="关键词")
    search_volume: Optional[int] = Field(None, ge=0, description="月搜索量")
    competition: Optional[str] = Field(None, description="竞争度")
    cpc: Optional[float] = Field(None, ge=0, description="CPC出价")
    category: Optional[str] = Field(None, max_length=100, description="品类")
    source: Optional[str] = Field(None, max_length=20, description="数据来源")
