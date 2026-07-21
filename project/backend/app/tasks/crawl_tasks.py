"""Disabled legacy crawler tasks.

The supported crawler endpoints call the real crawler adapters under
``/api/v1/crawl``.  Stale Celery calls fail instead of returning sample data.
"""

from app.core.celery_app import celery_app


_DISABLED_MESSAGE = "Legacy crawler task disabled; use /api/v1/crawl"


@celery_app.task(bind=True, name="crawl_alibaba_products")
def crawl_alibaba_products(self, urls: list, store_id: int, source: str = "1688"):
    raise NotImplementedError(_DISABLED_MESSAGE)


@celery_app.task(bind=True, name="crawl_amazon_competitors")
def crawl_amazon_competitors(self, asin_list: list, category: str = None):
    raise NotImplementedError(_DISABLED_MESSAGE)
