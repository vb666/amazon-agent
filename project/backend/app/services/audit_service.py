"""
操作日志审计服务 - 异步写入，不阻塞请求
"""

import asyncio
from typing import Optional
from loguru import logger
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import async_session_factory
from app.models.operation_log import OperationLog


# The queue must belong to the loop that owns the current app lifespan.  A
# module-level asyncio.Queue otherwise leaks across TestClient event loops.
_log_queue: Optional[asyncio.Queue] = None
_queue_loop: Optional[asyncio.AbstractEventLoop] = None
_background_task: Optional[asyncio.Task] = None


def _get_log_queue() -> asyncio.Queue:
    global _log_queue, _queue_loop
    loop = asyncio.get_running_loop()
    if _log_queue is None or _queue_loop is not loop:
        _log_queue = asyncio.Queue(maxsize=10000)
        _queue_loop = loop
    return _log_queue


async def _process_log_queue(log_queue: asyncio.Queue):
    """后台任务：从队列中取出日志并批量写入数据库"""
    batch: list[dict] = []
    flush_interval = 2.0  # 每2秒刷一次

    while True:
        try:
            # 尝试批量收集
            try:
                item = await asyncio.wait_for(log_queue.get(), timeout=flush_interval)
                batch.append(item)
                # 尝试再取几个，最多批量50条
                for _ in range(49):
                    try:
                        item = log_queue.get_nowait()
                        batch.append(item)
                    except asyncio.QueueEmpty:
                        break
            except asyncio.TimeoutError:
                pass  # 超时，检查是否需要flush

            if batch:
                await _flush_logs(batch)
                batch = []
        except asyncio.CancelledError:
            # 关闭前 flush 剩余
            if batch:
                await _flush_logs(batch)
            break
        except Exception as e:
            logger.error(f"审计日志后台任务异常: {e}")
            batch = []  # 丢弃失败批次


async def _flush_logs(logs: list[dict]):
    """批量写入日志到数据库"""
    try:
        async with async_session_factory() as session:
            for log_data in logs:
                log = OperationLog(**log_data)
                session.add(log)
            await session.commit()
    except Exception as e:
        logger.error(f"审计日志写入失败 ({len(logs)} 条): {e}")


def start_audit_worker():
    """启动审计日志后台写入任务（在应用启动时调用）"""
    global _background_task
    if _background_task is None or _background_task.done():
        _background_task = asyncio.create_task(_process_log_queue(_get_log_queue()))
        logger.info("审计日志后台写入任务已启动")


def stop_audit_worker():
    """停止审计日志后台写入任务（在应用关闭时调用）"""
    global _background_task, _log_queue, _queue_loop
    if _background_task and not _background_task.done():
        _background_task.cancel()
        _background_task = None
        _log_queue = None
        _queue_loop = None
        logger.info("审计日志后台写入任务已停止")


async def log_operation(
    user_id: str,
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    details: Optional[dict] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
):
    """
    异步记录操作日志（放入队列，非阻塞）

    Args:
        user_id: 用户ID
        action: 操作类型 (CREATE/UPDATE/DELETE/LOGIN/LOGOUT)
        resource_type: 资源类型（通常是请求路径）
        resource_id: 资源ID（可选）
        details: 操作详情
        ip_address: 客户端IP
        user_agent: 浏览器User-Agent
    """
    log_data = {
        "user_id": str(user_id),
        "action": action,
        "resource_type": resource_type,
        "resource_id": str(resource_id) if resource_id else None,
        "details": details,
        "ip_address": ip_address,
        "user_agent": user_agent[:500] if user_agent else None,
    }

    try:
        _get_log_queue().put_nowait(log_data)
    except asyncio.QueueFull:
        logger.warning("审计日志队列已满，丢弃日志")


async def get_operation_logs(
    db: AsyncSession,
    user_id: Optional[str] = None,
    action: Optional[str] = None,
    resource_type: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
):
    """
    查询操作日志

    Args:
        db: 数据库会话
        user_id: 按用户ID过滤
        action: 按操作类型过滤
        resource_type: 按资源类型过滤
        start_date: 开始日期
        end_date: 结束日期
        limit: 每页数量
        offset: 偏移量

    Returns:
        (logs, total) 元组
    """
    query = select(OperationLog)
    count_query = select(func.count(OperationLog.id))

    # 应用过滤条件
    if user_id:
        query = query.where(OperationLog.user_id == user_id)
        count_query = count_query.where(OperationLog.user_id == user_id)
    if action:
        query = query.where(OperationLog.action == action)
        count_query = count_query.where(OperationLog.action == action)
    if resource_type:
        query = query.where(OperationLog.resource_type.contains(resource_type))
        count_query = count_query.where(
            OperationLog.resource_type.contains(resource_type)
        )
    if start_date:
        query = query.where(OperationLog.created_at >= start_date)
        count_query = count_query.where(OperationLog.created_at >= start_date)
    if end_date:
        query = query.where(OperationLog.created_at <= end_date)
        count_query = count_query.where(OperationLog.created_at <= end_date)

    # 总数
    total = (await db.execute(count_query)).scalar() or 0

    # 分页查询
    query = query.order_by(OperationLog.created_at.desc()).offset(offset).limit(limit)
    result = await db.execute(query)
    logs = result.scalars().all()

    return logs, total
