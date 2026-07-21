"""Disabled legacy image tasks.

Image generation is owned by ``/api/v1/image-gen/agent``.  These task names
remain registered temporarily so stale workers fail clearly instead of
returning fabricated image URLs.
"""

from typing import List, Optional

from app.core.celery_app import celery_app


_DISABLED_MESSAGE = "Legacy image task disabled; use /api/v1/image-gen/agent"


@celery_app.task(bind=True, name="generate_images_task")
def generate_images_task(
    self,
    sku_ids: List[int],
    types: List[str],
    template_ids: Optional[List[str]] = None,
    original_images: Optional[List[str]] = None,
):
    raise NotImplementedError(_DISABLED_MESSAGE)


@celery_app.task(bind=True, name="process_product_images_task")
def process_product_images_task(self, product_id: int, images: List[str]):
    raise NotImplementedError(_DISABLED_MESSAGE)
