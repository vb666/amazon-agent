"""
监控服务
"""

import asyncio
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, cast, Date, text, case
from loguru import logger

from app.models.monitor import Monitor
from app.models.sku import SKU
from app.models.product import Product
from app.models.listing import Listing
from app.models.keyword import Keyword
from app.models.image import Image
from app.models.pipeline import Pipeline


class MonitorService:
    """监控服务"""

    @staticmethod
    async def get_dashboard_data(db: AsyncSession) -> dict:
        """获取监控看板数据（并发查询优化）"""
        results = await asyncio.gather(
            db.execute(select(func.count(SKU.id))),
            db.execute(select(func.count(SKU.id)).where(SKU.stock < 50)),
            db.execute(select(func.count(Monitor.id)).where(
                Monitor.type == "price",
                Monitor.is_alerted == True,
            )),
            db.execute(select(func.count(Monitor.id)).where(
                Monitor.type == "review",
                Monitor.is_alerted == True,
            )),
        )

        return {
            "summary": {
                "total_skus": results[0].scalar() or 0,
                "low_stock": results[1].scalar() or 0,
                "price_alerts": results[2].scalar() or 0,
                "negative_reviews": results[3].scalar() or 0,
            }
        }

    @staticmethod
    async def get_full_summary(db: AsyncSession) -> dict:
        """获取全模块汇总数据（并发查询优化）"""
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
                Monitor.type == "price",
                Monitor.is_alerted == True,
            )),
            db.execute(select(func.count(Monitor.id)).where(
                Monitor.type == "review",
                Monitor.is_alerted == True,
            )),
        )

        return {
            "total_products": results[0].scalar() or 0,
            "total_skus": results[1].scalar() or 0,
            "active_listings": results[2].scalar() or 0,
            "pending_reviews": results[3].scalar() or 0,
            "total_keywords": results[4].scalar() or 0,
            "total_images": results[5].scalar() or 0,
            "active_pipelines": results[6].scalar() or 0,
            "low_stock_skus": results[7].scalar() or 0,
            "price_alerts": results[8].scalar() or 0,
            "negative_reviews": results[9].scalar() or 0,
        }

    @staticmethod
    async def get_category_distribution(db: AsyncSession) -> List[dict]:
        """获取类目分布"""
        result = await db.execute(
            select(
                Product.category,
                func.count(Product.id).label("count"),
            )
            .where(Product.category.isnot(None))
            .group_by(Product.category)
            .order_by(func.count(Product.id).desc())
            .limit(15)
        )
        return [
            {"category": row.category or "未分类", "count": row.count}
            for row in result.all()
        ]

    @staticmethod
    async def get_listing_status_distribution(db: AsyncSession) -> List[dict]:
        """获取上架状态分布"""
        result = await db.execute(
            select(
                Listing.status,
                func.count(Listing.id).label("count"),
            )
            .group_by(Listing.status)
            .order_by(func.count(Listing.id).desc())
        )
        return [
            {"status": row.status, "count": row.count}
            for row in result.all()
        ]

    @staticmethod
    async def get_inventory_trend(db: AsyncSession, days: int = 7) -> List[dict]:
        """获取库存趋势数据"""
        since = datetime.utcnow() - timedelta(days=days)
        result = await db.execute(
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
        return [
            {
                "date": str(row.date),
                "total_stock": int(row.total_stock or 0),
                "fba_stock": int(row.fba_stock or 0),
            }
            for row in result.all()
        ]
    
    @staticmethod
    async def get_alerts(
        db: AsyncSession,
        alert_type: Optional[str] = None,
        limit: int = 100
    ) -> List[Monitor]:
        """获取告警列表"""
        query = select(Monitor).where(Monitor.is_alerted == True)
        
        if alert_type:
            query = query.where(Monitor.type == alert_type)
        
        query = query.order_by(Monitor.created_at.desc()).limit(limit)
        result = await db.execute(query)
        return result.scalars().all()
    
    @staticmethod
    async def create_monitor(
        db: AsyncSession,
        sku_id: int,
        monitor_type: str,
        value: dict,
        threshold: dict
    ) -> Monitor:
        """创建监控记录"""
        # 检查是否触发告警
        is_alerted = MonitorService._check_alert(monitor_type, value, threshold)
        
        monitor = Monitor(
            sku_id=sku_id,
            type=monitor_type,
            value=value,
            threshold=threshold,
            is_alerted=is_alerted,
            alerted_at=datetime.utcnow() if is_alerted else None
        )
        
        db.add(monitor)
        await db.flush()
        await db.refresh(monitor)
        
        if is_alerted:
            logger.warning(f"监控告警: sku_id={sku_id}, type={monitor_type}")
        
        return monitor
    
    @staticmethod
    def _check_alert(monitor_type: str, value: dict, threshold: dict) -> bool:
        """检查是否触发告警"""
        if monitor_type == "inventory":
            current_stock = value.get("stock", 0)
            min_stock = threshold.get("min_stock", 50)
            return current_stock < min_stock
        
        elif monitor_type == "price":
            price_change = value.get("change_percent", 0)
            max_change = threshold.get("max_change_percent", 10)
            return abs(price_change) > max_change
        
        elif monitor_type == "review":
            rating = value.get("rating", 5)
            min_rating = threshold.get("min_rating", 3)
            return rating < min_rating
        
        elif monitor_type == "bsr":
            rank_change = value.get("change_percent", 0)
            max_change = threshold.get("max_change_percent", 20)
            return rank_change > max_change
        
        return False
    
    @staticmethod
    async def check_inventory(db: AsyncSession, sku_id: int) -> dict:
        """检查库存"""
        result = await db.execute(select(SKU).where(SKU.id == sku_id))
        sku = result.scalar_one_or_none()
        
        if not sku:
            return {"error": "SKU not found"}
        
        return {
            "sku_id": sku_id,
            "stock": sku.stock,
            "fba_stock": sku.fba_stock,
            "is_low": sku.stock < 50
        }
    
    @staticmethod
    async def get_monitor_history(
        db: AsyncSession,
        sku_id: int,
        limit: int = 100
    ) -> List[Monitor]:
        """获取监控历史"""
        result = await db.execute(
            select(Monitor)
            .where(Monitor.sku_id == sku_id)
            .order_by(Monitor.created_at.desc())
            .limit(limit)
        )
        return result.scalars().all()

    @staticmethod
    async def acknowledge_alert(db: AsyncSession, alert_id: int) -> Optional[Monitor]:
        """确认告警：设置 is_alerted=False，status=acknowledged"""
        result = await db.execute(select(Monitor).where(Monitor.id == alert_id))
        monitor = result.scalar_one_or_none()
        if not monitor:
            return None

        monitor.is_alerted = False
        monitor.status = "acknowledged"
        monitor.acknowledged_at = datetime.utcnow()

        await db.flush()
        await db.refresh(monitor)
        logger.info(f"告警已确认: alert_id={alert_id}")
        return monitor

    @staticmethod
    async def dismiss_alert(db: AsyncSession, alert_id: int) -> Optional[Monitor]:
        """忽略告警：设置 is_alerted=False，status=dismissed"""
        result = await db.execute(select(Monitor).where(Monitor.id == alert_id))
        monitor = result.scalar_one_or_none()
        if not monitor:
            return None

        monitor.is_alerted = False
        monitor.status = "dismissed"
        monitor.dismissed_at = datetime.utcnow()

        await db.flush()
        await db.refresh(monitor)
        logger.info(f"告警已忽略: alert_id={alert_id}")
        return monitor

    @staticmethod
    async def escalate_alert(db: AsyncSession, alert_id: int) -> Optional[Monitor]:
        """升级告警：保持 is_alerted=True，设置 escalated_at"""
        result = await db.execute(select(Monitor).where(Monitor.id == alert_id))
        monitor = result.scalar_one_or_none()
        if not monitor:
            return None

        monitor.status = "escalated"
        monitor.escalated_at = datetime.utcnow()
        # is_alerted 保持 True

        await db.flush()
        await db.refresh(monitor)
        logger.warning(f"告警已升级: alert_id={alert_id}")
        return monitor
