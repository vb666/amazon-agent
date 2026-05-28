"""
通用 Schema - 统一响应格式
"""

from typing import Any, List, Optional
from pydantic import BaseModel, Field
from datetime import datetime


class ResponseModel(BaseModel):
    """统一响应模型

    所有 API 端点使用此模型返回响应。

    Examples:
        成功响应:
            {"code": 200, "message": "success", "data": {...}, "timestamp": 1716883200}

        分页响应:
            {"code": 200, "message": "success", "data": {"items": [...], "total": 100, "page": 1, "page_size": 20, "pages": 5}, "timestamp": 1716883200}

        错误响应:
            {"code": 404, "message": "请求的资源不存在", "data": null, "timestamp": 1716883200}
    """
    code: int = Field(200, description="状态码")
    message: str = Field("success", description="消息")
    data: Optional[Any] = Field(None, description="数据")
    timestamp: int = Field(default_factory=lambda: int(datetime.now().timestamp()))


class PaginatedData(BaseModel):
    """分页数据结构

    用于封装分页响应中的 data 字段。

    Examples:
        {"items": [...], "total": 100, "page": 1, "page_size": 20, "pages": 5}
    """
    items: List[Any] = Field(..., description="数据列表")
    total: int = Field(..., description="总数")
    page: int = Field(1, description="当前页")
    page_size: int = Field(20, description="每页数量")
    pages: int = Field(1, description="总页数")


class TaskResponse(BaseModel):
    """异步任务响应

    Examples:
        {"task_id": "abc-123", "status": "pending", "message": "任务已提交"}
    """
    task_id: str = Field(..., description="任务ID")
    status: str = Field("pending", description="任务状态")
    message: Optional[str] = Field(None, description="消息")


class ErrorResponse(BaseModel):
    """错误响应

    Examples:
        {"code": 422, "message": "数据验证失败", "errors": [{"field": "title", "message": "不能为空"}]}
    """
    code: int = Field(..., description="错误码")
    message: str = Field(..., description="错误消息")
    errors: Optional[List[dict]] = Field(None, description="详细错误")


def success_response(data: Any = None, message: str = "success") -> ResponseModel:
    """构建成功响应

    Args:
        data: 响应数据，可以是单个对象、列表或 None
        message: 响应消息

    Returns:
        ResponseModel 实例

    Examples:
        # 返回单个对象
        success_response(data=user)

        # 返回列表
        success_response(data=[user1, user2])

        # 无数据
        success_response(message="删除成功")
    """
    return ResponseModel(code=200, message=message, data=data)


def paginated_response(
    items: List[Any],
    total: int,
    page: int = 1,
    page_size: int = 20,
    message: str = "success",
) -> ResponseModel:
    """构建分页响应

    Args:
        items: 当前页数据列表
        total: 总记录数
        page: 当前页码
        page_size: 每页数量
        message: 响应消息

    Returns:
        包含分页数据的 ResponseModel 实例

    Examples:
        paginated_response(items=products, total=100, page=1, page_size=20)
        # => ResponseModel(data={"items": [...], "total": 100, "page": 1, "page_size": 20, "pages": 5})
    """
    pages = (total + page_size - 1) // page_size if page_size > 0 else 1
    return ResponseModel(
        code=200,
        message=message,
        data={
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "pages": pages,
        },
    )
