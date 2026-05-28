"""
上架服务
"""

from typing import List, Optional
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from loguru import logger

from app.models.listing import Listing


class ListingService:
    """上架服务"""
    
    @staticmethod
    async def create_listing(db: AsyncSession, listing_data: dict) -> Listing:
        """创建上架任务"""
        listing = Listing(**listing_data)
        listing.status = "draft"
        db.add(listing)
        await db.flush()
        await db.refresh(listing)
        logger.info(f"创建上架任务: {listing.id}")
        return listing
    
    @staticmethod
    async def get_listing(db: AsyncSession, listing_id: int) -> Optional[Listing]:
        """获取上架任务"""
        result = await db.execute(select(Listing).where(Listing.id == listing_id))
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_listings(
        db: AsyncSession,
        status: Optional[str] = None,
        page: int = 1,
        page_size: int = 20
    ) -> tuple[List[Listing], int]:
        """获取上架任务列表"""
        query = select(Listing)
        
        if status:
            query = query.where(Listing.status == status)
        
        # 计算总数
        from sqlalchemy import func
        count_query = select(func.count()).select_from(query.subquery())
        total = (await db.execute(count_query)).scalar()
        
        # 分页查询
        query = query.order_by(Listing.created_at.desc())
        query = query.offset((page - 1) * page_size).limit(page_size)
        result = await db.execute(query)
        listings = result.scalars().all()
        
        return listings, total
    
    @staticmethod
    async def _review_listing(
        db: AsyncSession,
        listing_id: int,
        reviewer_id: int,
        new_status: str,
        note: Optional[str] = None
    ) -> Optional[Listing]:
        """
        审核上架任务（通用逻辑）

        Args:
            db: 数据库会话
            listing_id: 上架任务ID
            reviewer_id: 审核人ID
            new_status: 审核后的状态 (approved/rejected)
            note: 审核备注

        Returns:
            更新后的 Listing，如果状态不允许审核则返回 None
        """
        listing = await ListingService.get_listing(db, listing_id)
        if not listing or listing.status != "pending_review":
            return None

        listing.status = new_status
        listing.reviewer_id = reviewer_id
        listing.review_note = note
        listing.reviewed_at = datetime.utcnow()

        await db.flush()
        await db.refresh(listing)
        logger.info(f"上架任务审核{('通过' if new_status == 'approved' else '拒绝')}: {listing_id}")
        return listing

    @staticmethod
    async def approve_listing(
        db: AsyncSession,
        listing_id: int,
        reviewer_id: int,
        note: Optional[str] = None
    ) -> Optional[Listing]:
        """审核通过"""
        return await ListingService._review_listing(db, listing_id, reviewer_id, "approved", note)

    @staticmethod
    async def reject_listing(
        db: AsyncSession,
        listing_id: int,
        reviewer_id: int,
        note: Optional[str] = None
    ) -> Optional[Listing]:
        """审核拒绝"""
        return await ListingService._review_listing(db, listing_id, reviewer_id, "rejected", note)
    
    @staticmethod
    async def publish_listing(db: AsyncSession, listing_id: int) -> Optional[Listing]:
        """发布上架"""
        listing = await ListingService.get_listing(db, listing_id)
        if not listing or listing.status not in ["approved", "failed"]:
            return None
        
        listing.status = "publishing"
        await db.flush()
        
        # TODO: 调用 RPA 执行实际上架操作
        try:
            # 模拟上架成功
            listing.status = "published"
            listing.published_at = datetime.utcnow()
            listing.amazon_asin = "B0XXXXXXXX"  # 模拟 ASIN
            listing.amazon_url = f"https://www.amazon.com/dp/{listing.amazon_asin}"
            
            await db.flush()
            await db.refresh(listing)
            logger.info(f"上架成功: {listing_id}, ASIN: {listing.amazon_asin}")
            
        except Exception as e:
            listing.status = "failed"
            listing.error_message = str(e)
            listing.retry_count += 1
            await db.flush()
            logger.error(f"上架失败: {listing_id}, 错误: {e}")
        
        return listing
