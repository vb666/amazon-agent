"""
上架管理接口
"""

from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from loguru import logger

from app.core.database import get_db
from app.core.security import get_current_user, require_role
from app.core.exceptions import NotFoundError, BusinessLogicError
from app.models.user import User
from app.models.listing import Listing
from app.schemas.common import ResponseModel, TaskResponse, success_response, paginated_response
from app.schemas.listing import (
    ListingCreate,
    ListingDetailResponse,
    ListingResponse,
    ListingReviewRequest,
)
from app.utils.export import create_csv_response, generate_csv_filename

router = APIRouter()


@router.get(
    "",
    response_model=ResponseModel,
    summary="获取上架任务列表",
    description="查询所有上架任务，支持按状态和店铺筛选",
)
async def get_listings(
    status: Optional[str] = Query(None, description="状态筛选"),
    store_id: Optional[int] = Query(None, description="店铺筛选"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取上架任务列表"""
    query = select(Listing)
    if status:
        query = query.where(Listing.status == status)

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar()

    # Paginate
    query = query.order_by(Listing.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    listings = result.scalars().all()
    return paginated_response(
        items=[ListingResponse.from_orm(l) for l in listings],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post(
    "",
    response_model=ResponseModel,
    summary="创建上架任务",
    description="创建新的 Listing 上架任务，需要 admin 或 operator 角色",
)
async def create_listing(
    listing_data: ListingCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin", "operator")),
):
    """创建上架任务"""
    listing = Listing(**listing_data.dict())
    db.add(listing)
    await db.flush()
    await db.refresh(listing)
    await db.commit()  # 显式提交事务
    logger.info(
        "Listing created: listing_id={listing_id}, sku_id={sku_id}, user_id={user_id}",
        listing_id=listing.id, sku_id=listing.sku_id, user_id=current_user.id,
    )
    return success_response(data=ListingResponse.from_orm(listing))


@router.get("/export")
async def export_listings(
    status: Optional[str] = None,
    format: str = Query("csv", pattern="^(csv|json)$"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """导出上架数据为 CSV"""
    query = select(Listing)

    if status:
        query = query.where(Listing.status == status)

    query = query.order_by(Listing.created_at.desc())
    result = await db.execute(query)
    listings = result.scalars().all()

    headers = ["ID", "SKU ID", "状态", "ASIN", "创建时间", "上架时间"]
    rows = [
        [
            str(l.id),
            str(l.sku_id),
            l.status or "",
            l.amazon_asin or "",
            str(l.created_at) if l.created_at else "",
            str(l.published_at) if l.published_at else "",
        ]
        for l in listings
    ]

    filename = generate_csv_filename("listings")
    return create_csv_response(headers=headers, rows=rows, filename=filename)


@router.get(
    "/{listing_id}",
    response_model=ResponseModel,
    summary="获取上架任务详情",
    description="获取上架任务详情，包含关联的 SKU 和标题数据",
)
async def get_listing(
    listing_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取上架任务详情（含 SKU 和标题数据）"""
    query = (
        select(Listing)
        .options(selectinload(Listing.sku), selectinload(Listing.title))
        .where(Listing.id == listing_id)
    )
    result = await db.execute(query)
    listing = result.scalar_one_or_none()
    if not listing:
        raise NotFoundError("上架任务")
    return success_response(data=ListingDetailResponse.from_orm(listing))


@router.put(
    "/{listing_id}/approve",
    response_model=ResponseModel,
    summary="审核通过",
    description="将上架任务标记为审核通过，需要 admin 或 operator 角色",
)
async def approve_listing(
    listing_id: int,
    request: ListingReviewRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin", "operator")),
):
    """审核通过"""
    result = await db.execute(select(Listing).where(Listing.id == listing_id))
    listing = result.scalar_one_or_none()
    if not listing:
        raise NotFoundError("上架任务")

    if listing.status != "pending_review":
        raise BusinessLogicError(message="当前状态不允许审核")

    listing.status = "approved"
    listing.review_note = request.note
    listing.reviewer_id = current_user.id

    from datetime import datetime
    listing.reviewed_at = datetime.utcnow()

    await db.flush()
    logger.info(
        "Listing approved: listing_id={listing_id}, reviewer_id={user_id}",
        listing_id=listing_id, user_id=current_user.id,
    )
    return success_response(message="审核通过")


@router.put(
    "/{listing_id}/reject",
    response_model=ResponseModel,
    summary="审核拒绝",
    description="将上架任务标记为审核拒绝，需要 admin 或 operator 角色",
)
async def reject_listing(
    listing_id: int,
    request: ListingReviewRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin", "operator")),
):
    """审核拒绝"""
    result = await db.execute(select(Listing).where(Listing.id == listing_id))
    listing = result.scalar_one_or_none()
    if not listing:
        raise NotFoundError("上架任务")

    if listing.status != "pending_review":
        raise BusinessLogicError(message="当前状态不允许审核")

    listing.status = "rejected"
    listing.review_note = request.note
    listing.reviewer_id = current_user.id

    from datetime import datetime
    listing.reviewed_at = datetime.utcnow()

    await db.flush()
    logger.info(
        "Listing rejected: listing_id={listing_id}, reviewer_id={user_id}",
        listing_id=listing_id, user_id=current_user.id,
    )
    return success_response(message="已拒绝")


@router.post(
    "/{listing_id}/publish",
    response_model=ResponseModel,
    summary="触发上架",
    description="提交异步上架任务，仅允许 approved 或 failed 状态的任务",
)
async def publish_listing(
    listing_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin", "operator")),
):
    """触发上架"""
    result = await db.execute(select(Listing).where(Listing.id == listing_id))
    listing = result.scalar_one_or_none()
    if not listing:
        raise NotFoundError("上架任务")

    if listing.status not in ["approved", "failed"]:
        raise BusinessLogicError(message="当前状态不允许上架")

    from app.tasks.listing_tasks import publish_listing_task

    task = publish_listing_task.delay(listing_id=listing_id)
    listing.status = "publishing"

    await db.flush()
    logger.info(
        "Listing publish triggered: listing_id={listing_id}, task_id={task_id}, user_id={user_id}",
        listing_id=listing_id, task_id=task.id, user_id=current_user.id,
    )
    return success_response(data=TaskResponse(
        task_id=task.id,
        status="publishing",
        message="上架任务已提交"
    ))
