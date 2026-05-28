"""
系统设置 Schema
"""

from typing import Optional, Dict, Any
from pydantic import BaseModel, Field


class SettingsData(BaseModel):
    """设置数据"""
    data: Dict[str, Any] = Field(..., description="设置键值对")


class SettingsResponse(BaseModel):
    """设置响应"""
    category: str = Field(..., description="设置类别")
    data: Dict[str, Any] = Field(default_factory=dict, description="设置数据")


class AITestRequest(BaseModel):
    """AI 连接测试请求"""
    provider: str = Field("mimo", description="AI 服务商：mimo/openai/claude")
    api_key: str = Field(..., description="API Key")
    api_base: Optional[str] = Field(None, description="API Base URL")
