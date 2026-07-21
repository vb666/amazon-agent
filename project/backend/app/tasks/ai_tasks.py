"""Disabled legacy AI tasks.

Title generation now uses the synchronous API contract so results are saved
before the response is returned.  These task names remain only to reject stale
queue messages explicitly.
"""

from typing import List

from app.core.celery_app import celery_app


_DISABLED_MESSAGE = "Legacy AI task disabled; use the synchronous API endpoint"


@celery_app.task(bind=True, name="generate_titles_task")
def generate_titles_task(
    self,
    product_id: int,
    product_type: str,
    selling_points: List[str],
    target_keywords: List[str],
    count: int = 5,
    language: str = "en",
):
    raise NotImplementedError(_DISABLED_MESSAGE)


@celery_app.task(bind=True, name="analyze_competitor_titles_task")
def analyze_competitor_titles_task(self, asin_list: List[str]):
    raise NotImplementedError(_DISABLED_MESSAGE)
