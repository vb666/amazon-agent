"""
标题管理接口
"""

from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.security import get_current_user
from app.core.exceptions import NotFoundError
from app.models.user import User
from app.models.title import Title
from app.schemas.common import ResponseModel, TaskResponse, success_response
from app.schemas.title import TitleGenerateRequest, TitleUpdate, TitleResponse

router = APIRouter()


@router.post(
    "/generate",
    response_model=ResponseModel,
    summary="AI 生成标题",
    description="提交异步任务，使用 AI 为商品生成多个候选标题",
)
async def generate_titles(
    request: TitleGenerateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """AI 生成标题"""
    from app.tasks.ai_tasks import generate_titles_task
    
    task = generate_titles_task.delay(
        product_id=request.product_id,
        product_type=request.product_type,
        selling_points=request.selling_points,
        target_keywords=request.target_keywords,
        count=request.count,
        language=request.language
    )
    
    return success_response(data=TaskResponse(
        task_id=task.id,
        status="pending",
        message="标题生成任务已提交"
    ))


@router.get(
    "/{product_id}",
    response_model=ResponseModel,
    summary="获取商品标题列表",
    description="查询指定商品的所有候选标题",
)
async def get_titles(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取商品标题列表"""
    result = await db.execute(
        select(Title)
        .where(Title.product_id == product_id)
        .order_by(Title.created_at.desc())
    )
    titles = result.scalars().all()
    return success_response(data=[TitleResponse.from_orm(t) for t in titles])


@router.put(
    "/{title_id}",
    response_model=ResponseModel,
    summary="更新标题",
    description="编辑指定标题内容",
)
async def update_title(
    title_id: int,
    title_data: TitleUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """更新标题"""
    result = await db.execute(select(Title).where(Title.id == title_id))
    title = result.scalar_one_or_none()
    if not title:
        raise NotFoundError("标题")

    update_data = title_data.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(title, key, value)

    await db.flush()
    await db.commit()  # 显式提交事务
    await db.refresh(title)
    return success_response(data=TitleResponse.from_orm(title))


@router.post(
    "/{title_id}/select",
    response_model=ResponseModel,
    summary="选用标题",
    description="将指定标题设为该商品的使用标题，自动取消其他标题选中状态",
)
async def select_title(
    title_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """选择使用标题"""
    result = await db.execute(select(Title).where(Title.id == title_id))
    title = result.scalar_one_or_none()
    if not title:
        raise NotFoundError("标题")

    # 取消同商品其他标题的选中状态
    await db.execute(
        select(Title).where(
            Title.product_id == title.product_id,
            Title.id != title_id
        )
    )
    
    title.is_used = True
    await db.flush()
    await db.commit()  # 显式提交事务
    return success_response(message="标题已选中")
