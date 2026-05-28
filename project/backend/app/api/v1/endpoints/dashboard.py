"""
Dashboard 汇总接口 - 跨模块数据聚合
"""

import asyncio
import time
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, cast, Date, text, case
from loguru import logger

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.product import Product
from app.models.sku import SKU
from app.models.listing import Listing
from app.models.monitor import Monitor
from app.models.keyword import Keyword
from app.models.image import Image
from app.models.pipeline import Pipeline
from app.schemas.common import ResponseModel, success_response
from app.schemas.monitor import (
    DashboardSummary,
    RecentActivity,
    InventoryTrendItem,
    CategoryDistribution,
    ListingStatusDistribution,
)

router = APIRouter()

# In-memory response caches
_summary_cache: dict = {}
_category_cache: dict = {}
_keyword_cache: dict = {}
_summary_cache_ttl = 30   # 30 seconds
_category_cache_ttl = 300  # 5 minutes
_keyword_cache_ttl = 300   # 5 minutes


@router.get(
    "/summary",
    response_model=ResponseModel,
    summary="获取 Dashboard 汇总数据",
    description="跨模块统计：商品数、SKU数、活跃上架、待审核、关键词、图片、活跃流水线、低库存、价格告警、差评数",
)
async def get_dashboard_summary(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取全模块 Dashboard 汇总数据"""
    try:
        # Check cache
        cache_key = "summary"
        cached = _summary_cache.get(cache_key)
        if cached and cached["expiry"] > time.time():
            return ResponseModel(data=cached["data"])

        # Run all count queries concurrently
        results = await asyncio.gather(
            db.execute(select(func.count(Product.id))),
            db.execute(select(func.count(SKU.id))),
            db.execute(select(func.count(Listing.id)).where(Listing.status == "published")),
            db.execute(select(func.count(Listing.id)).where(Listing.status == "pending_review")),
            db.execute(select(func.count(Keyword.id))),
            db.execute(select(func.count(Image.id))),
            db.execute(select(func.count(Pipeline.id)).where(
                Pipeline.status.in_(["pending", "running", "paused"])
            )),
            db.execute(select(func.count(SKU.id)).where(SKU.stock < 50)),
            db.execute(select(func.count(Monitor.id)).where(
                Monitor.type == "price", Monitor.is_alerted == True,
            )),
            db.execute(select(func.count(Monitor.id)).where(
                Monitor.type == "review", Monitor.is_alerted == True,
            )),
        )

        summary = DashboardSummary(
            total_products=results[0].scalar() or 0,
            total_skus=results[1].scalar() or 0,
            active_listings=results[2].scalar() or 0,
            pending_reviews=results[3].scalar() or 0,
            total_keywords=results[4].scalar() or 0,
            total_images=results[5].scalar() or 0,
            active_pipelines=results[6].scalar() or 0,
            low_stock_skus=results[7].scalar() or 0,
            price_alerts=results[8].scalar() or 0,
            negative_reviews=results[9].scalar() or 0,
        )

        # Cache
        _summary_cache[cache_key] = {
            "data": summary,
            "expiry": time.time() + _summary_cache_ttl,
        }

        return success_response(data=summary)
    except Exception as e:
        logger.error(f"获取 Dashboard 汇总数据失败: {e}")
        return ResponseModel(code=500, message=f"获取汇总数据失败: {str(e)}")


@router.get(
    "/recent-activity",
    response_model=ResponseModel,
    summary="获取最近活动",
    description="跨模块获取最近的商品创建、上架操作、监控告警、流水线操作",
)
async def get_recent_activity(
    limit: int = 10,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取最近活动（跨模块）"""
    try:
        activities = []

        # 最近创建的商品
        recent_products = (await db.execute(
            select(Product).order_by(Product.created_at.desc()).limit(5)
        )).scalars().all()
        for p in recent_products:
            activities.append(RecentActivity(
                id=p.id,
                type="product",
                description=f"新增商品: {p.title_cn or p.spu}",
                created_at=p.created_at,
            ))

        # 最近的上架操作
        recent_listings = (await db.execute(
            select(Listing).order_by(Listing.created_at.desc()).limit(5)
        )).scalars().all()
        for l in recent_listings:
            status_label = {
                "draft": "草稿",
                "pending_review": "待审核",
                "approved": "已批准",
                "publishing": "上架中",
                "published": "已上架",
                "failed": "上架失败",
            }.get(l.status, l.status)
            activities.append(RecentActivity(
                id=l.id,
                type="listing",
                description=f"上架任务 (SKU#{l.sku_id}): {status_label}",
                created_at=l.created_at,
            ))

        # 最近的监控告警
        recent_alerts = (await db.execute(
            select(Monitor)
            .where(Monitor.is_alerted == True)
            .order_by(Monitor.created_at.desc())
            .limit(5)
        )).scalars().all()
        for m in recent_alerts:
            type_label = {
                "inventory": "库存告警",
                "price": "价格告警",
                "review": "评价告警",
                "bsr": "BSR告警",
            }.get(m.type, m.type)
            activities.append(RecentActivity(
                id=m.id,
                type="monitor",
                description=f"{type_label} (SKU#{m.sku_id})",
                created_at=m.created_at,
            ))

        # 最近的流水线操作
        recent_pipelines = (await db.execute(
            select(Pipeline).order_by(Pipeline.created_at.desc()).limit(5)
        )).scalars().all()
        for p in recent_pipelines:
            status_label = {
                "pending": "待处理",
                "running": "运行中",
                "paused": "已暂停",
                "completed": "已完成",
                "failed": "失败",
                "cancelled": "已取消",
            }.get(p.status, p.status)
            activities.append(RecentActivity(
                id=p.id,
                type="pipeline",
                description=f"流水线 (输入: {p.input_value}): {status_label}",
                created_at=p.created_at,
            ))

        # 按时间排序取前N条
        activities.sort(key=lambda x: x.created_at, reverse=True)
        activities = activities[:limit]

        return success_response(data=activities)
    except Exception as e:
        logger.error(f"获取最近活动失败: {e}")
        return ResponseModel(code=500, message=f"获取最近活动失败: {str(e)}")


@router.get(
    "/inventory-trend",
    response_model=ResponseModel,
    summary="获取库存趋势",
    description="查询最近 N 天的库存变化趋势（总库存/FBA库存）",
)
async def get_inventory_trend(
    days: int = 7,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取库存趋势数据"""
    try:
        since = datetime.utcnow() - timedelta(days=days)
        trend_result = await db.execute(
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
            .where(Monitor.created_at >= since)
            .where(Monitor.type == "inventory")
            .group_by(cast(Monitor.created_at, Date))
            .order_by(cast(Monitor.created_at, Date))
        )
        rows = trend_result.all()
        trend = [
            InventoryTrendItem(
                date=str(row.date),
                total_stock=int(row.total_stock or 0),
                fba_stock=int(row.fba_stock or 0),
            )
            for row in rows
        ]
        return success_response(data=trend)
    except Exception as e:
        logger.error(f"获取库存趋势失败: {e}")
        return ResponseModel(code=500, message=f"获取库存趋势失败: {str(e)}")


@router.get(
    "/category-distribution",
    response_model=ResponseModel,
    summary="获取类目分布",
    description="统计商品品类分布，返回 Top 15 类目",
)
async def get_category_distribution(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取类目分布"""
    try:
        # Check cache (5 min TTL)
        cache_key = "category"
        cached = _category_cache.get(cache_key)
        if cached and cached["expiry"] > time.time():
            return ResponseModel(data=cached["data"])

        cat_result = await db.execute(
            select(
                Product.category,
                func.count(Product.id).label("count"),
            )
            .where(Product.category.isnot(None))
            .group_by(Product.category)
            .order_by(func.count(Product.id).desc())
            .limit(15)
        )
        distribution = [
            CategoryDistribution(category=row.category or "未分类", count=row.count)
            for row in cat_result.all()
        ]

        _category_cache[cache_key] = {
            "data": distribution,
            "expiry": time.time() + _category_cache_ttl,
        }

        return success_response(data=distribution)
    except Exception as e:
        logger.error(f"获取类目分布失败: {e}")
        return ResponseModel(code=500, message=f"获取类目分布失败: {str(e)}")


@router.get(
    "/listing-status",
    response_model=ResponseModel,
    summary="获取上架状态分布",
    description="统计各状态（草稿/待审核/已批准/已上架等）的 Listing 数量",
)
async def get_listing_status_distribution(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取上架状态分布"""
    try:
        result = await db.execute(
            select(
                Listing.status,
                func.count(Listing.id).label("count"),
            )
            .group_by(Listing.status)
            .order_by(func.count(Listing.id).desc())
        )
        distribution = [
            ListingStatusDistribution(status=row.status, count=row.count)
            for row in result.all()
        ]
        return success_response(data=distribution)
    except Exception as e:
        logger.error(f"获取上架状态分布失败: {e}")
        return ResponseModel(code=500, message=f"获取上架状态分布失败: {str(e)}")


@router.get(
    "/keyword-volume",
    response_model=ResponseModel,
    summary="获取关键词搜索量排行",
    description="按搜索量降序排列关键词，返回 Top N",
)
async def get_keyword_volume(
    limit: int = 10,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取关键词搜索量排行"""
    try:
        # Check cache (5 min TTL)
        cache_key = f"keyword_{limit}"
        cached = _keyword_cache.get(cache_key)
        if cached and cached["expiry"] > time.time():
            return ResponseModel(data=cached["data"])

        result = await db.execute(
            select(
                Keyword.word,
                Keyword.search_volume,
            )
            .where(Keyword.search_volume.isnot(None))
            .order_by(Keyword.search_volume.desc())
            .limit(limit)
        )
        rows = result.all()
        keywords = [
            {"word": row.word, "search_volume": int(row.search_volume or 0)}
            for row in rows
        ]

        _keyword_cache[cache_key] = {
            "data": keywords,
            "expiry": time.time() + _keyword_cache_ttl,
        }

        return success_response(data=keywords)
    except Exception as e:
        logger.error(f"获取关键词搜索量失败: {e}")
        return ResponseModel(code=500, message=f"获取关键词搜索量失败: {str(e)}")
