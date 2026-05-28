"""
采集 API 端点
"""

from typing import List, Optional
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.core.security import get_current_user
from app.models.user import User
from app.schemas.common import ResponseModel, success_response

router = APIRouter()


class Crawl1688Request(BaseModel):
    """1688 采集请求"""
    urls: List[str] = Field(..., description="1688 商品URL列表")
    store_id: int = Field(..., description="目标店铺ID")


class CrawlAmazonRequest(BaseModel):
    """Amazon 竞品采集请求"""
    asin_list: List[str] = Field(..., description="Amazon ASIN 列表")
    category: Optional[str] = Field(None, description="品类")


@router.post(
    "/1688",
    response_model=ResponseModel,
    summary="采集 1688 商品数据",
    description="批量采集 1688 商品，返回基本信息、价格、图片，自动入库",
)
async def crawl_1688_products(
    request: Crawl1688Request,
    current_user: User = Depends(get_current_user)
):
    """
    采集 1688 商品数据

    支持批量采集，返回商品基本信息、价格、图片等
    """
    from utils.crawlers.alibaba_crawler import AlibabaCrawler

    crawler = AlibabaCrawler(headless=True)
    results = []

    try:
        for url in request.urls:
            try:
                product = crawler.crawl_product(url)
                if "error" not in product:
                    # 保存到数据库
                    from app.core.database import async_session_factory
                    from app.models.product import Product

                    async with async_session_factory() as db:
                        db_product = Product(
                            store_id=request.store_id,
                            title_cn=product.get("title", ""),
                            category=product.get("specs", {}).get("品类", ""),
                            brand=product.get("supplier", {}).get("name", ""),
                            source_url=url,
                            source_platform="1688",
                            selling_points=[],
                            status="draft"
                        )
                        db.add(db_product)
                        await db.commit()
                        await db.refresh(db_product)

                        product["db_id"] = db_product.id
                        results.append({
                            "url": url,
                            "status": "success",
                            "data": product
                        })
                else:
                    results.append({
                        "url": url,
                        "status": "failed",
                        "error": product.get("error", "Unknown error")
                    })
            except Exception as e:
                results.append({
                    "url": url,
                    "status": "failed",
                    "error": str(e)
                })
    finally:
        crawler.close()

    success_count = sum(1 for r in results if r["status"] == "success")
    return success_response(data={
        "results": results,
        "total": len(results),
        "success": success_count,
        "failed": len(results) - success_count
    })


@router.post(
    "/amazon",
    response_model=ResponseModel,
    summary="采集 Amazon 竞品数据",
    description="批量采集 Amazon 竞品的标题、价格、评分、BSR、评价数等",
)
async def crawl_amazon_competitors(
    request: CrawlAmazonRequest,
    current_user: User = Depends(get_current_user)
):
    """
    采集 Amazon 竞品数据

    采集竞品的标题、价格、评分、BSR、评价数等
    """
    from utils.crawlers.amazon_crawler import AmazonCrawler

    crawler = AmazonCrawler(headless=True)
    results = []

    try:
        for asin in request.asin_list:
            try:
                product = crawler.crawl_product(asin)
                if "error" not in product:
                    results.append({
                        "asin": asin,
                        "status": "success",
                        "data": product
                    })
                else:
                    results.append({
                        "asin": asin,
                        "status": "failed",
                        "error": product.get("error", "Unknown error")
                    })
            except Exception as e:
                results.append({
                    "asin": asin,
                    "status": "failed",
                    "error": str(e)
                })
    finally:
        crawler.close()

    success_count = sum(1 for r in results if r["status"] == "success")
    return success_response(data={
        "results": results,
        "total": len(results),
        "success": success_count,
        "failed": len(results) - success_count
    })


@router.post(
    "/test",
    response_model=ResponseModel,
    summary="测试采集器",
    description="测试 1688 采集器是否正常初始化",
)
async def test_crawler(
    current_user: User = Depends(get_current_user)
):
    """
    测试采集器是否正常工作
    """
    try:
        # 测试 1688 采集器
        from utils.crawlers.alibaba_crawler import AlibabaCrawler
        crawler = AlibabaCrawler(headless=True)
        crawler.close()

        return success_response(data={
            "status": "ok",
            "message": "采集器初始化成功"
        })
    except Exception as e:
        return ResponseModel(
            code=500,
            message=f"采集器初始化失败: {str(e)}"
        )
