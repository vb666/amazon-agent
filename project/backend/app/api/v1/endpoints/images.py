"""
图片管理接口
"""

from typing import List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.security import get_current_user
from app.core.exceptions import NotFoundError
from app.models.user import User
from app.models.image import Image
from app.models.image_template import ImageTemplate
from app.schemas.common import ResponseModel, TaskResponse, success_response
from app.schemas.image import (
    ImageGenerateRequest,
    ImageResponse,
    TemplateCreate,
    TemplateResponse,
)

router = APIRouter()


@router.post(
    "/generate",
    response_model=ResponseModel,
    summary="批量生成图片",
    description="提交异步任务，为指定 SKU 批量生成多类型商品图片",
)
async def generate_images(
    request: ImageGenerateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """批量生成图片"""
    from app.tasks.image_tasks import generate_images_task
    
    task = generate_images_task.delay(
        sku_ids=request.sku_ids,
        types=request.types,
        template_ids=request.template_ids,
        original_images=request.original_images
    )
    
    return success_response(data=TaskResponse(
        task_id=task.id,
        status="pending",
        message="图片生成任务已提交"
    ))


@router.get(
    "/{sku_id}",
    response_model=ResponseModel,
    summary="获取 SKU 图片列表",
    description="查询指定 SKU 下的所有图片，按排序号返回",
)
async def get_images(
    sku_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取 SKU 图片列表"""
    result = await db.execute(
        select(Image)
        .where(Image.sku_id == sku_id)
        .order_by(Image.sort_order)
    )
    images = result.scalars().all()
    return success_response(data=[ImageResponse.from_orm(i) for i in images])


@router.delete("/{image_id}", response_model=ResponseModel)
async def delete_image(
    image_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """删除图片"""
    result = await db.execute(select(Image).where(Image.id == image_id))
    image = result.scalar_one_or_none()
    if not image:
        raise NotFoundError("图片")

    await db.delete(image)
    return success_response(message="删除成功")


# 模板管理
@router.get(
    "/templates/list",
    response_model=ResponseModel,
    summary="获取图片模板列表",
    description="查询图片模板，支持按类型和品类筛选",
)
async def get_templates(
    type: str = Query(None, description="模板类型"),
    category: str = Query(None, description="品类"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取模板列表"""
    query = select(ImageTemplate)
    if type:
        query = query.where(ImageTemplate.type == type)
    if category:
        query = query.where(ImageTemplate.category == category)
    
    result = await db.execute(query)
    templates = result.scalars().all()
    return success_response(data=[TemplateResponse.from_orm(t) for t in templates])


@router.post(
    "/templates",
    response_model=ResponseModel,
    summary="创建图片模板",
    description="创建自定义图片模板，可用于批量生成图片",
)
async def create_template(
    template_data: TemplateCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """创建自定义模板"""
    template = ImageTemplate(**template_data.dict(), is_builtin=False)
    db.add(template)
    await db.flush()
    await db.commit()  # 显式提交事务
    await db.refresh(template)
    return success_response(data=TemplateResponse.from_orm(template))
