"""
API 路由包
"""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth,
    users,
    stores,
    products,
    keywords,
    titles,
    images,
    listings,
    monitors,
    dashboard,
    crew,
    browser,
    image_gen,
    static_files,
    validator,
    crawl,
    rpa,
    pipeline,
    auth_1688,
    settings,
    audit,
    competitor_analysis,
)

api_router = APIRouter(prefix="/api/v1")

# 注册子路由
api_router.include_router(auth.router, prefix="/auth", tags=["认证"])
api_router.include_router(users.router, prefix="/users", tags=["用户管理"])
api_router.include_router(stores.router, prefix="/stores", tags=["店铺管理"])
api_router.include_router(products.router, prefix="/products", tags=["商品管理"])
api_router.include_router(keywords.router, prefix="/keywords", tags=["关键词管理"])
api_router.include_router(titles.router, prefix="/titles", tags=["标题管理"])
api_router.include_router(images.router, prefix="/images", tags=["图片管理"])
api_router.include_router(listings.router, prefix="/listings", tags=["上架管理"])
api_router.include_router(monitors.router, prefix="/monitors", tags=["监控管理"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["数据看板"])
api_router.include_router(crew.router, prefix="/crew", tags=["CrewAI Agent"])
api_router.include_router(browser.router, prefix="/browser", tags=["浏览器自动化"])
api_router.include_router(image_gen.router, prefix="/image-gen", tags=["AI图片生成"])
api_router.include_router(static_files.router, prefix="/static", tags=["静态文件"])
api_router.include_router(validator.router, prefix="/validator", tags=["合规校验"])
api_router.include_router(crawl.router, prefix="/crawl", tags=["数据采集"])
api_router.include_router(rpa.router, prefix="/rpa", tags=["RPA自动化"])
api_router.include_router(pipeline.router, prefix="/pipeline", tags=["智能流水线"])
api_router.include_router(auth_1688.router, prefix="/account", tags=["1688登录"])
api_router.include_router(settings.router, prefix="/settings", tags=["系统设置"])
api_router.include_router(audit.router, prefix="/audit", tags=["操作日志审计"])
api_router.include_router(competitor_analysis.router, prefix="/competitor-analysis", tags=["竞品分析"])
