"""
标题管理接口
"""

from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.security import get_current_user
from app.core.exceptions import NotFoundError, ValidationError
from app.models.user import User
from app.models.product import Product
from app.models.title import Title
from app.schemas.common import ResponseModel, success_response
from app.schemas.title import TitleGenerateRequest, TitleUpdate, TitleResponse

router = APIRouter()


@router.post(
    "/generate",
    response_model=ResponseModel,
    summary="AI 生成标题",
    description="使用 AI 生成并保存多个候选标题",
)
async def generate_titles(
    request: TitleGenerateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """同步生成并保存标题，避免异步任务与前端响应契约分裂。"""
    product_result = await db.execute(select(Product).where(Product.id == request.product_id))
    if product_result.scalar_one_or_none() is None:
        raise NotFoundError("商品", str(request.product_id))

    from app.services.ai_service import AIService

    generated = await AIService.generate_titles(
        product_type=request.product_type,
        selling_points=request.selling_points,
        target_keywords=request.target_keywords,
        count=request.count,
        language=request.language,
    )
    if not isinstance(generated, list) or not generated:
        raise ValidationError(message="AI 未返回可用标题")

    titles = []
    for item in generated[: request.count]:
        if not isinstance(item, dict):
            continue
        content = str(item.get("content") or item.get("title") or "").strip()
        if not content:
            continue
        title = Title(
            product_id=request.product_id,
            content=content[:200],
            language=request.language,
            score=item.get("score"),
            keywords=item.get("keywords") or request.target_keywords,
            source="ai",
        )
        db.add(title)
        titles.append(title)

    if not titles:
        raise ValidationError(message="AI 未返回可保存标题")

    await db.commit()
    for title in titles:
        await db.refresh(title)
    return success_response(
        data={"titles": [TitleResponse.model_validate(title) for title in titles]},
        message="标题生成成功",
    )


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
