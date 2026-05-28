"""
Pipeline API - 流水线管理 + SSE 实时事件
"""

import json
from typing import Optional
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from loguru import logger

from app.core.security import get_current_user
from app.core.exceptions import NotFoundError, BusinessLogicError
from app.models.user import User
from app.schemas.common import ResponseModel, success_response
from app.schemas.pipeline import (
    PipelineStartRequest,
    PipelineApproveRequest,
    PipelineRetryRequest,
)
from app.services.pipeline_service import pipeline_service

router = APIRouter()


@router.post(
    "/start",
    response_model=ResponseModel,
    summary="启动流水线",
    description="创建并启动新的智能流水线，支持通过 ASIN/SPU/1688 URL 输入",
)
async def start_pipeline(
    request: PipelineStartRequest,
    current_user: User = Depends(get_current_user),
):
    """启动流水线"""
    try:
        # 将 store_id 写入 context 供后续使用
        pipeline = await pipeline_service.start_pipeline(request)

        # 补充 context 中的输入信息
        from app.core.database import async_session_factory
        from app.models.pipeline import Pipeline
        from sqlalchemy import update

        async with async_session_factory() as db:
            await db.execute(
                update(Pipeline).where(Pipeline.id == pipeline["id"]).values(
                    context={
                        "_input_type": request.input_type,
                        "_input_value": request.input_value,
                        "_store_id": request.store_id,
                    }
                )
            )
            await db.commit()

        logger.info(
            "Pipeline started: pipeline_id={pipeline_id}, input_type={input_type}, user_id={user_id}",
            pipeline_id=pipeline["id"], input_type=request.input_type, user_id=current_user.id,
        )
        return success_response(data=pipeline)
    except Exception as e:
        logger.error("Pipeline start failed: user_id={user_id}, error={error}", user_id=current_user.id, error=str(e))
        raise BusinessLogicError(message=str(e))


@router.get(
    "/list",
    response_model=ResponseModel,
    summary="列出所有流水线",
    description="查询所有流水线记录，按创建时间倒序",
)
async def list_pipelines(
    current_user: User = Depends(get_current_user),
):
    """列出所有流水线"""
    pipelines = await pipeline_service.list_pipelines()
    return success_response(data=pipelines)


@router.get(
    "/{pipeline_id}",
    response_model=ResponseModel,
    summary="查询流水线状态",
    description="获取指定流水线的当前状态和各阶段详情",
)
async def get_pipeline(
    pipeline_id: int,
    current_user: User = Depends(get_current_user),
):
    """查询流水线状态"""
    pipeline = await pipeline_service.get_pipeline(pipeline_id)
    if not pipeline:
        raise NotFoundError("流水线")
    return success_response(data=pipeline)


@router.get(
    "/{pipeline_id}/events",
    summary="SSE 实时事件流",
    description="通过 Server-Sent Events 实时接收流水线进度更新",
)
async def pipeline_events(pipeline_id: int):
    """SSE 实时事件流"""
    queue = pipeline_service.subscribe(pipeline_id)

    async def event_generator():
        try:
            while True:
                event = await queue.get()
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
                # 流水线结束时关闭
                if event.get("type") in ("pipeline_completed", "pipeline_failed", "pipeline_cancelled"):
                    break
        finally:
            pipeline_service.unsubscribe(pipeline_id, queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post(
    "/{pipeline_id}/approve",
    response_model=ResponseModel,
    summary="审核阶段",
    description="对流水线中等待审核的阶段进行审批（通过/拒绝），可选择标题",
)
async def approve_stage(
    pipeline_id: int,
    request: PipelineApproveRequest,
    current_user: User = Depends(get_current_user),
):
    """审核阶段"""
    result = await pipeline_service.approve_stage(
        pipeline_id=pipeline_id,
        stage_name=request.stage_name,
        approved=request.approved,
        feedback=request.feedback,
        selected_title_id=request.selected_title_id,
    )
    if "error" in result:
        logger.warning(
            "Pipeline stage approve failed: pipeline_id={pipeline_id}, stage={stage}, error={error}",
            pipeline_id=pipeline_id, stage=request.stage_name, error=result["error"],
        )
        raise BusinessLogicError(message=result["error"])
    logger.info(
        "Pipeline stage approved: pipeline_id={pipeline_id}, stage={stage}, approved={approved}, user_id={user_id}",
        pipeline_id=pipeline_id, stage=request.stage_name, approved=request.approved, user_id=current_user.id,
    )
    return success_response(data=result)


@router.post(
    "/{pipeline_id}/retry",
    response_model=ResponseModel,
    summary="重试失败阶段",
    description="重新执行流水线中失败的阶段",
)
async def retry_stage(
    pipeline_id: int,
    request: PipelineRetryRequest,
    current_user: User = Depends(get_current_user),
):
    """重试失败阶段"""
    result = await pipeline_service.retry_stage(pipeline_id, request.stage_name)
    if "error" in result:
        logger.warning(
            "Pipeline stage retry failed: pipeline_id={pipeline_id}, stage={stage}, error={error}",
            pipeline_id=pipeline_id, stage=request.stage_name, error=result["error"],
        )
        raise BusinessLogicError(message=result["error"])
    logger.info(
        "Pipeline stage retry: pipeline_id={pipeline_id}, stage={stage}, user_id={user_id}",
        pipeline_id=pipeline_id, stage=request.stage_name, user_id=current_user.id,
    )
    return success_response(data=result)


@router.post(
    "/{pipeline_id}/cancel",
    response_model=ResponseModel,
    summary="取消流水线",
    description="取消正在运行的流水线",
)
async def cancel_pipeline(
    pipeline_id: int,
    current_user: User = Depends(get_current_user),
):
    """取消流水线"""
    result = await pipeline_service.cancel_pipeline(pipeline_id)
    logger.info(
        "Pipeline cancelled: pipeline_id={pipeline_id}, user_id={user_id}",
        pipeline_id=pipeline_id, user_id=current_user.id,
    )
    return success_response(data=result)
