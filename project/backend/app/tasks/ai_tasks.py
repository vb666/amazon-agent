"""
AI 任务
"""

from typing import List
from app.core.celery_app import celery_app
from loguru import logger


@celery_app.task(bind=True, name="generate_titles_task")
def generate_titles_task(
    self,
    product_id: int,
    product_type: str,
    selling_points: List[str],
    target_keywords: List[str],
    count: int = 5,
    language: str = "en"
):
    """
    AI 生成标题任务
    
    Args:
        product_id: 商品ID
        product_type: 产品类型
        selling_points: 核心卖点
        target_keywords: 目标关键词
        count: 生成数量
        language: 语言
    """
    logger.info(f"开始生成标题: product_id={product_id}")
    
    try:
        # 生成标题
        import asyncio
        from app.services.ai_service import AIService
        
        loop = asyncio.new_event_loop()
        titles = loop.run_until_complete(
            AIService.generate_titles(
                product_type=product_type,
                selling_points=selling_points,
                target_keywords=target_keywords,
                count=count,
                language=language
            )
        )
        loop.close()
        
        # 保存到数据库
        # TODO: 实际保存逻辑
        
        logger.info(f"标题生成完成: product_id={product_id}, count={len(titles)}")
        return {"product_id": product_id, "titles": titles}
        
    except Exception as e:
        logger.error(f"标题生成失败: product_id={product_id}, error={e}")
        raise


@celery_app.task(bind=True, name="analyze_competitor_titles_task")
def analyze_competitor_titles_task(self, asin_list: List[str]):
    """
    分析竞品标题
    
    Args:
        asin_list: ASIN列表
    """
    logger.info(f"开始分析竞品标题: asin_list={asin_list}")
    
    try:
        import asyncio
        from app.services.ai_service import AIService
        
        # TODO: 获取竞品标题
        titles = ["Competitor Title 1", "Competitor Title 2"]
        
        loop = asyncio.new_event_loop()
        analysis = loop.run_until_complete(
            AIService.analyze_competitor_titles(titles)
        )
        loop.close()
        
        return {"analysis": analysis}
        
    except Exception as e:
        logger.error(f"竞品标题分析失败: {e}")
        raise
