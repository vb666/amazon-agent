"""
操作日志审计接口
"""

from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.common import ResponseModel, success_response, paginated_response
from app.services.audit_service import get_operation_logs

router = APIRouter()


@router.get(
    "/logs",
    response_model=ResponseModel,
    summary="查询操作日志",
    description="分页查询操作审计日志，支持按用户/操作类型/资源类型/日期筛选",
)
async def list_operation_logs(
    user_id: Optional[str] = Query(None, description="用户ID过滤"),
    action: Optional[str] = Query(None, description="操作类型过滤：CREATE/UPDATE/DELETE/LOGIN/LOGOUT"),
    resource_type: Optional[str] = Query(None, description="资源类型过滤（路径关键字）"),
    start_date: Optional[str] = Query(None, description="开始日期 (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="结束日期 (YYYY-MM-DD)"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(50, ge=1, le=200, description="每页数量"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """查询操作日志（仅管理员可访问）"""
    try:
        offset = (page - 1) * page_size
        logs, total = await get_operation_logs(
            db=db,
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            start_date=start_date,
            end_date=end_date,
            limit=page_size,
            offset=offset,
        )

        return paginated_response(
            items=[
                {
                    "id": log.id,
                    "user_id": log.user_id,
                    "action": log.action,
                    "resource_type": log.resource_type,
                    "resource_id": log.resource_id,
                    "details": log.details,
                    "ip_address": log.ip_address,
                    "user_agent": log.user_agent,
                    "created_at": log.created_at,
                }
                for log in logs
            ],
            total=total,
            page=page,
            page_size=page_size,
        )
    except Exception as e:
        logger.error(f"查询操作日志失败: {e}")
        return ResponseModel(code=500, message=f"查询失败: {str(e)}")


@router.get(
    "/actions",
    response_model=ResponseModel,
    summary="获取操作类型列表",
    description="返回所有已记录的操作类型，用于前端下拉筛选",
)
async def get_action_types(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取所有操作类型（用于前端下拉筛选）"""
    from sqlalchemy import select
    from app.models.operation_log import OperationLog

    result = await db.execute(
        select(OperationLog.action).distinct().order_by(OperationLog.action)
    )
    actions = [row[0] for row in result.all()]
    return success_response(data=actions)
