"""
上架任务
"""

from app.core.celery_app import celery_app
from loguru import logger


@celery_app.task(bind=True, name="publish_listing_task")
def publish_listing_task(self, listing_id: int):
    """
    发布上架任务
    
    Args:
        listing_id: 上架任务ID
    """
    logger.info(f"开始上架: listing_id={listing_id}")
    
    try:
        import asyncio
        from app.services.listing_service import ListingService
        from app.core.database import async_session_factory
        
        async def publish():
            async with async_session_factory() as db:
                listing = await ListingService.publish_listing(db, listing_id)
                return listing
        
        loop = asyncio.new_event_loop()
        listing = loop.run_until_complete(publish())
        loop.close()
        
        if listing:
            logger.info(f"上架完成: listing_id={listing_id}, status={listing.status}")
            return {
                "listing_id": listing_id,
                "status": listing.status,
                "asin": listing.amazon_asin
            }
        else:
            logger.error(f"上架失败: listing_id={listing_id}, 任务不存在或状态错误")
            return {"listing_id": listing_id, "status": "failed", "error": "任务不存在或状态错误"}
        
    except Exception as e:
        logger.error(f"上架失败: listing_id={listing_id}, error={e}")
        raise


@celery_app.task(bind=True, name="batch_publish_listings_task")
def batch_publish_listings_task(self, listing_ids: list):
    """
    批量上架
    
    Args:
        listing_ids: 上架任务ID列表
    """
    logger.info(f"开始批量上架: listing_ids={listing_ids}")
    
    results = []
    
    for listing_id in listing_ids:
        try:
            result = publish_listing_task(listing_id)
            results.append(result)
            
            self.update_state(
                state="PROGRESS",
                meta={"current": len(results), "total": len(listing_ids)}
            )
            
        except Exception as e:
            logger.error(f"批量上架失败: listing_id={listing_id}, error={e}")
            results.append({
                "listing_id": listing_id,
                "status": "failed",
                "error": str(e)
            })
    
    logger.info(f"批量上架完成: {len(results)} 个任务")
    return {"results": results}
