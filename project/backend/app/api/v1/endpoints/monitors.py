"""
监控管理接口
"""

import asyncio
import time
from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, case, cast, Date, text
from loguru import logger

from app.core.database import get_db
from app.core.security import get_current_user
from app.core.exceptions import NotFoundError
from app.models.user import User
from app.models.product import Product
from app.models.sku import SKU
from app.models.listing import Listing
from app.models.monitor import Monitor
from app.schemas.common import ResponseModel, success_response, paginated_response
from app.schemas.monitor import (
    MonitorDashboard,
    MonitorSummary,
    MonitorAlert,
    MonitorSettingRequest,
    RecentActivity,
    InventoryTrendItem,
    CategoryDistribution,
    ListingStatusDistribution,
)
from app.utils.export import create_csv_response, generate_csv_filename

# In-memory response cache for dashboard data
_dashboard_cache: dict = {}
_dashboard_cache_ttl = 30  # seconds

router = APIRouter()


@router.get(
    "/dashboard",
    response_model=ResponseModel,
    summary="获取监控看板数据",
    description="返回监控汇总（SKU总数/低库存/价格告警/差评）、最近活动、库存趋势、类目分布、上架状态分布",
)
async def get_dashboard(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取监控看板数据"""
    try:
        # Check response cache
        cache_key = "dashboard"
        cached = _dashboard_cache.get(cache_key)
        if cached and cached["expiry"] > time.time():
            return ResponseModel(data=cached["data"])

        # Run all independent count queries concurrently
        count_results = await asyncio.gather(
            db.execute(select(func.count(SKU.id))),
            db.execute(select(func.count(SKU.id)).where(SKU.stock < 50)),
            db.execute(select(func.count(Monitor.id)).where(
                Monitor.type == "price", Monitor.is_alerted == True
            )),
            db.execute(select(func.count(Monitor.id)).where(
                Monitor.type == "review", Monitor.is_alerted == True
            )),
        )

        total_skus = count_results[0].scalar() or 0
        low_stock = count_results[1].scalar() or 0
        price_alerts = count_results[2].scalar() or 0
        negative_reviews = count_results[3].scalar() or 0

        # Run remaining queries concurrently
        seven_days_ago = datetime.utcnow() - timedelta(days=7)
        activity_query, trend_query, cat_query, listing_query = await asyncio.gather(
            db.execute(select(Monitor).order_by(Monitor.created_at.desc()).limit(10)),
            db.execute(
                select(
                    cast(Monitor.created_at, Date).label("date"),
                    func.sum(
                        case(
                            (Monitor.type == "inventory",
                             func.cast(Monitor.value["stock"].astext, type_=text("INTEGER"))),
                            else_=0,
                        )
                    ).label("total_stock"),
                    func.sum(
                        case(
                            (Monitor.type == "inventory",
                             func.cast(Monitor.value["fba_stock"].astext, type_=text("INTEGER"))),
                            else_=0,
                        )
                    ).label("fba_stock"),
                )
                .where(Monitor.created_at >= seven_days_ago)
                .where(Monitor.type == "inventory")
                .group_by(cast(Monitor.created_at, Date))
                .order_by(cast(Monitor.created_at, Date))
            ),
            db.execute(
                select(Product.category, func.count(Product.id).label("count"))
                .where(Product.category.isnot(None))
                .group_by(Product.category)
                .order_by(func.count(Product.id).desc())
                .limit(10)
            ),
            db.execute(
                select(Listing.status, func.count(Listing.id).label("count"))
                .group_by(Listing.status)
                .order_by(func.count(Listing.id).desc())
            ),
        )

        # Process results
        recent_activity = []
        for m in activity_query.scalars().all():
            type_label = {
                "inventory": "库存监控", "price": "价格监控",
                "review": "评价监控", "bsr": "BSR监控", "setting": "设置更新",
            }.get(m.type, m.type)
            alert_suffix = " - 触发告警" if m.is_alerted else ""
            recent_activity.append(RecentActivity(
                id=m.id, type=m.type,
                description=f"{type_label} (SKU#{m.sku_id}){alert_suffix}",
                created_at=m.created_at,
            ))

        inventory_trend = [
            InventoryTrendItem(
                date=str(row.date),
                total_stock=int(row.total_stock or 0),
                fba_stock=int(row.fba_stock or 0),
            )
            for row in trend_query.all()
        ]

        category_distribution = [
            CategoryDistribution(category=row.category or "未分类", count=row.count)
            for row in cat_query.all()
        ]

        listing_status_distribution = [
            ListingStatusDistribution(status=row.status, count=row.count)
            for row in listing_query.all()
        ]

        dashboard_data = MonitorDashboard(
            summary=MonitorSummary(
                total_skus=total_skus,
                low_stock=low_stock,
                price_alerts=price_alerts,
                negative_reviews=negative_reviews,
            ),
            recent_activity=recent_activity,
            inventory_trend=inventory_trend,
            category_distribution=category_distribution,
            listing_status_distribution=listing_status_distribution,
        )

        # Cache the response
        _dashboard_cache[cache_key] = {
            "data": dashboard_data,
            "expiry": time.time() + _dashboard_cache_ttl,
        }

        return success_response(data=dashboard_data)
    except Exception as e:
        logger.error(f"获取监控看板数据失败: {e}")
        return ResponseModel(code=500, message=f"获取看板数据失败: {str(e)}")


@router.get("/export")
async def export_monitors(
    type: Optional[str] = None,
    status: Optional[str] = None,
    format: str = Query("csv", pattern="^(csv|json)$"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """导出监控告警数据为 CSV"""
    query = select(Monitor)

    if type:
        query = query.where(Monitor.type == type)
    if status:
        query = query.where(Monitor.status == status)

    query = query.order_by(Monitor.created_at.desc())
    result = await db.execute(query)
    monitors = result.scalars().all()

    headers = ["ID", "SKU ID", "类型", "监控值", "阈值", "是否告警", "创建时间"]
    rows = [
        [
            str(m.id),
            str(m.sku_id),
            m.type or "",
            str(m.value) if m.value else "",
            str(m.threshold) if m.threshold else "",
            "是" if m.is_alerted else "否",
            str(m.created_at) if m.created_at else "",
        ]
        for m in monitors
    ]

    filename = generate_csv_filename("monitors")
    return create_csv_response(headers=headers, rows=rows, filename=filename)


@router.get(
    "/alerts",
    response_model=ResponseModel,
    summary="获取告警列表",
    description="查询已触发的监控告警，支持按类型筛选",
)
async def get_alerts(
    type: str = Query(None, description="告警类型"),
    is_read: bool = Query(None, description="是否已读"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取告警列表"""
    query = select(Monitor).where(Monitor.is_alerted == True)
    if type:
        query = query.where(Monitor.type == type)

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar()

    # Paginate
    query = query.order_by(Monitor.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    alerts = result.scalars().all()
    return paginated_response(
        items=[MonitorAlert.from_orm(a) for a in alerts],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post(
    "/settings",
    response_model=ResponseModel,
    summary="设置监控阈值",
    description="为指定 SKU 配置库存/价格/评价监控阈值",
)
async def set_monitor_settings(
    settings: MonitorSettingRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """设置监控阈值"""
    # 创建或更新监控设置
    monitor = Monitor(
        sku_id=settings.sku_id,
        type="setting",
        threshold={
            "inventory": settings.inventory_threshold,
            "price_change": settings.price_change_threshold,
            "review_rating": settings.review_alert_rating
        }
    )
    db.add(monitor)
    await db.flush()
    await db.commit()  # 显式提交事务
    return success_response(message="监控设置已保存")


@router.get(
    "/history/{sku_id}",
    response_model=ResponseModel,
    summary="获取监控历史",
    description="查询指定 SKU 的最近 100 条监控记录",
)
async def get_monitor_history(
    sku_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取监控历史"""
    result = await db.execute(
        select(Monitor)
        .where(Monitor.sku_id == sku_id)
        .order_by(Monitor.created_at.desc())
        .limit(100)
    )
    history = result.scalars().all()
    return success_response(data=[MonitorAlert.from_orm(h) for h in history])


@router.post(
    "/alerts/{alert_id}/acknowledge",
    response_model=ResponseModel,
    summary="确认告警",
    description="将告警标记为已确认",
)
async def acknowledge_alert(
    alert_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """确认告警"""
    from app.services.monitor_service import MonitorService
    monitor = await MonitorService.acknowledge_alert(db, alert_id)
    if not monitor:
        raise NotFoundError("告警")
    return success_response(data=MonitorAlert.from_orm(monitor), message="告警已确认")


@router.post(
    "/alerts/{alert_id}/dismiss",
    response_model=ResponseModel,
    summary="忽略告警",
    description="将告警标记为已忽略",
)
async def dismiss_alert(
    alert_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """忽略告警"""
    from app.services.monitor_service import MonitorService
    monitor = await MonitorService.dismiss_alert(db, alert_id)
    if not monitor:
        raise NotFoundError("告警")
    return success_response(data=MonitorAlert.from_orm(monitor), message="告警已忽略")


@router.post(
    "/alerts/{alert_id}/escalate",
    response_model=ResponseModel,
    summary="升级告警",
    description="将告警升级处理",
)
async def escalate_alert(
    alert_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """升级告警"""
    from app.services.monitor_service import MonitorService
    monitor = await MonitorService.escalate_alert(db, alert_id)
    if not monitor:
        raise NotFoundError("告警")
    return success_response(data=MonitorAlert.from_orm(monitor), message="告警已升级")
