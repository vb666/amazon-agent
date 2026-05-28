"""
流水线 Schema
"""

import re
from typing import Optional, List, Dict
from pydantic import BaseModel, Field, field_validator

# 支持的输入类型
INPUT_TYPES = {"keyword", "url"}


class PipelineStartRequest(BaseModel):
    """启动流水线请求"""
    input_type: str = Field(..., description="输入类型：keyword/url")
    input_value: str = Field(..., min_length=1, max_length=500, description="输入值：关键词或1688 URL")
    store_id: Optional[int] = Field(None, description="目标店铺ID")

    @field_validator("input_type", mode="before")
    @classmethod
    def validate_input_type(cls, v: str) -> str:
        """验证输入类型"""
        if v is not None:
            v = v.strip().lower()
            if v not in INPUT_TYPES:
                raise ValueError(f"输入类型必须是以下之一: {', '.join(sorted(INPUT_TYPES))}")
        return v

    @field_validator("input_value", mode="before")
    @classmethod
    def strip_input_value(cls, v: str) -> str:
        """去除输入值首尾空白"""
        if v is not None:
            v = v.strip()
            if not v:
                raise ValueError("输入值不能为空")
        return v

    @field_validator("input_value", mode="after")
    @classmethod
    def validate_input_value(cls, v: str, info) -> str:
        """根据输入类型验证输入值格式"""
        if v is not None and hasattr(info, "data"):
            input_type = info.data.get("input_type", "").strip().lower()
            if input_type == "url":
                if not re.match(r"^https?://", v):
                    raise ValueError("URL 类型的输入必须以 http:// 或 https:// 开头")
            elif input_type == "keyword":
                if len(v) > 200:
                    raise ValueError("关键词长度不能超过200个字符")
        return v


class PipelineApproveRequest(BaseModel):
    """审核请求"""
    stage_name: str = Field(..., min_length=1, max_length=100, description="阶段名称")
    approved: bool = Field(True, description="是否通过")
    feedback: Optional[str] = Field(None, max_length=2000, description="反馈意见")
    selected_title_id: Optional[int] = Field(None, description="选中的标题ID（标题阶段用）")

    @field_validator("stage_name", mode="before")
    @classmethod
    def strip_stage_name(cls, v: str) -> str:
        """去除阶段名称首尾空白"""
        if v is not None:
            v = v.strip()
            if not v:
                raise ValueError("阶段名称不能为空")
        return v

    @field_validator("feedback", mode="before")
    @classmethod
    def strip_feedback(cls, v: Optional[str]) -> Optional[str]:
        """去除反馈意见首尾空白"""
        if v is not None:
            v = v.strip()
            if not v:
                return None
        return v

    @field_validator("feedback", mode="after")
    @classmethod
    def sanitize_feedback(cls, v: Optional[str]) -> Optional[str]:
        """清理反馈意见中的潜在 XSS 内容"""
        if v is not None:
            v = re.sub(r"<[^>]+>", "", v)
            v = re.sub(r"javascript\s*:", "", v, flags=re.IGNORECASE)
        return v


class PipelineRetryRequest(BaseModel):
    """重试请求"""
    stage_name: str = Field(..., min_length=1, max_length=100, description="要重试的阶段名称")

    @field_validator("stage_name", mode="before")
    @classmethod
    def strip_stage_name(cls, v: str) -> str:
        """去除阶段名称首尾空白"""
        if v is not None:
            v = v.strip()
            if not v:
                raise ValueError("阶段名称不能为空")
        return v


class PipelineStageResponse(BaseModel):
    """阶段响应"""
    id: int
    stage_name: str
    status: str
    input_data: Dict = {}
    output_data: Dict = {}
    error_message: Optional[str] = None
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    retry_count: int = 0

    class Config:
        from_attributes = True


class PipelineResponse(BaseModel):
    """流水线响应"""
    id: int
    product_id: Optional[int] = None
    input_type: str
    input_value: str
    store_id: Optional[int] = None
    status: str
    current_stage: Optional[str] = None
    context: Dict = {}
    stages: List[PipelineStageResponse] = []
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    completed_at: Optional[str] = None

    class Config:
        from_attributes = True
