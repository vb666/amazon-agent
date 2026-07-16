"""Competitor analysis API."""

from fastapi import APIRouter, Depends
from loguru import logger

from app.core.exceptions import AppException, ExternalServiceError
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.common import ResponseModel, success_response
from app.schemas.competitor_analysis import CompetitorAnalysisRequest
from app.services.competitor_analysis_service import competitor_analysis_service


router = APIRouter()


@router.post(
    "/analyze",
    response_model=ResponseModel,
    summary="竞品分析",
    description="从 Amazon 商品 URL 或 ASIN 获取商品与竞品数据，并生成多维度分析报告。",
)
async def analyze_competitors(
    request: CompetitorAnalysisRequest,
    current_user: User = Depends(get_current_user),
):
    try:
        result = await competitor_analysis_service.analyze(request)
        logger.info(
            "Competitor analysis completed: asin={asin}, user_id={user_id}, competitor_count={count}",
            asin=request.asin,
            user_id=current_user.id,
            count=len(result["competitor_pool"]),
        )
        return success_response(data=result)
    except AppException:
        raise
    except Exception as exc:
        logger.exception("Competitor analysis failed: asin={}, error={}", request.asin, exc)
        raise ExternalServiceError("CompetitorAnalysis", "analysis failed") from exc
