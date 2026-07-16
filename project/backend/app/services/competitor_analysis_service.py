"""Pangolinfo-backed, non-persistent competitor analysis service."""

import asyncio
import json
import re
from statistics import mean
from typing import Any, Callable, Dict, Iterable, List, Optional

import httpx
from loguru import logger

from app.core.config import settings
from app.core.exceptions import ExternalServiceError
from app.schemas.competitor_analysis import (
    ASIN_PATTERN,
    AMAZON_SITES,
    CompetitorAnalysisRequest,
    CompetitorAnalysisResult,
    amazon_site_from_url,
)


def _default_llm_factory(*args, **kwargs):
    from app.core.llm_factory import create_llm
    return create_llm(*args, **kwargs)


def _default_provider_resolver():
    try:
        from app.core.llm_factory import get_ai_provider
        return get_ai_provider()
    except ImportError:
        return "none"


_STOP_WORDS = {
    "and", "for", "the", "with", "from", "this", "that", "your", "you",
    "pack", "set", "new", "best", "amazon", "inch", "size", "color",
}
_SITE_DOMAINS = {site: domain for domain, site in AMAZON_SITES.items()}


def _first(data: Dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = data.get(key)
        if value not in (None, "", [], {}):
            return value
    return None


def _number(value: Any) -> Optional[float]:
    if isinstance(value, dict):
        value = _first(value, "value", "amount", "price", "displayAmount")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    if not isinstance(value, str):
        return None
    match = re.search(r"-?\d[\d,]*(?:\.\d+)?", value)
    return float(match.group(0).replace(",", "")) if match else None


def _integer(value: Any) -> Optional[int]:
    number = _number(value)
    return int(number) if number is not None else None


def _round(value: Optional[float], digits: int = 2) -> Optional[float]:
    return round(value, digits) if value is not None else None


class PangolinInfoClient:
    def __init__(self, http_client: Optional[httpx.AsyncClient] = None):
        self._http_client = http_client

    @staticmethod
    def _extract_json_items(raw_json: Any) -> List[Dict[str, Any]]:
        """Decode data.json and unwrap the provider's result envelope.

        Pangolinfo documents ``data.json`` as strings, while observed responses
        can contain either objects or an object such as
        ``{"code": 0, "data": {"results": [...]}}``.  Keep this tolerance
        inside the client so the matching code only sees product rows.
        """
        if isinstance(raw_json, str):
            try:
                raw_json = json.loads(raw_json)
            except json.JSONDecodeError as exc:
                raise ExternalServiceError("Pangolinfo", "data.json contains invalid JSON") from exc
        if not isinstance(raw_json, list):
            raise ExternalServiceError("Pangolinfo", "data.json is not an array")

        items: List[Dict[str, Any]] = []
        for item in raw_json:
            if isinstance(item, str):
                try:
                    item = json.loads(item)
                except json.JSONDecodeError as exc:
                    raise ExternalServiceError("Pangolinfo", "data.json item contains invalid JSON") from exc
            if isinstance(item, list):
                items.extend(PangolinInfoClient._extract_json_items(item))
            elif isinstance(item, dict):
                nested = item.get("data")
                if isinstance(nested, dict):
                    nested_rows = PangolinInfoClient._extract_json_items([nested])
                    if nested_rows:
                        items.extend(nested_rows)
                        continue
                for key in ("results", "products", "items"):
                    if isinstance(item.get(key), list):
                        items.extend(PangolinInfoClient._extract_json_items(item[key]))
                        break
                else:
                    items.append(item)
        return items

    async def _request(self, payload: Dict[str, Any]) -> List[Dict[str, Any]]:
        if not settings.PANGOLINFO_API_KEY:
            raise ExternalServiceError("Pangolinfo", "PANGOLINFO_API_KEY is not configured")
        url = f"{settings.PANGOLINFO_API_BASE.rstrip('/')}/scrape"
        headers = {
            "Authorization": f"Bearer {settings.PANGOLINFO_API_KEY}",
            "Content-Type": "application/json",
        }
        try:
            if self._http_client is not None:
                response = await self._http_client.post(url, headers=headers, json=payload)
            else:
                async with httpx.AsyncClient(timeout=settings.PANGOLINFO_TIMEOUT) as client:
                    response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            body = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            logger.warning(f"Pangolinfo request failed: {type(exc).__name__}")
            raise ExternalServiceError("Pangolinfo", "request failed or returned invalid JSON") from exc

        if not isinstance(body, dict):
            raise ExternalServiceError("Pangolinfo", "response body is not an object")
        if body.get("code", 0) not in (0, "0"):
            message = body.get("message") or body.get("msg") or "business error"
            raise ExternalServiceError("Pangolinfo", f"business error: {message}")
        data = body.get("data")
        if not isinstance(data, dict) or "json" not in data:
            raise ExternalServiceError("Pangolinfo", "response does not contain data.json")
        return self._extract_json_items(data["json"])

    async def product_detail(self, url: str) -> Dict[str, Any]:
        items = await self._request({
            "url": url,
            "parserName": "amzProductDetail",
            "site": "",
            "content": "",
            "format": "json",
            "bizContext": {"zipcode": settings.PANGOLINFO_ZIPCODE},
        })
        if not items:
            raise ExternalServiceError("Pangolinfo", "product detail response is empty")
        return items[0]

    async def keyword_search(self, site: str, keywords: str) -> List[Dict[str, Any]]:
        return await self._request({
            "url": "",
            "parserName": "amzKeyword",
            "site": site,
            "content": keywords,
            "format": "json",
            "bizContext": {"zipcode": settings.PANGOLINFO_ZIPCODE},
        })


class CompetitorAnalysisService:
    def __init__(
        self,
        client: Optional[PangolinInfoClient] = None,
        llm_factory: Callable[..., Any] = _default_llm_factory,
        provider_resolver: Callable[[], str] = _default_provider_resolver,
    ):
        self.client = client or PangolinInfoClient()
        self._llm_factory = llm_factory
        self._provider_resolver = provider_resolver

    @staticmethod
    def _canonical_url(site: str, asin: str) -> str:
        domain = _SITE_DOMAINS.get(site, "amazon.com")
        return f"https://www.{domain}/dp/{asin}"

    @staticmethod
    def _title_keywords(title: str, limit: int = 6) -> List[str]:
        tokens = re.findall(r"[a-z0-9]+|[\u4e00-\u9fff]{2,}", title.lower())
        keywords: List[str] = []
        for token in tokens:
            if len(token) < 3 or token in _STOP_WORDS or token.isdigit() or token in keywords:
                continue
            keywords.append(token)
            if len(keywords) == limit:
                break
        return keywords

    @staticmethod
    def _expand_products(items: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
        products: List[Dict[str, Any]] = []
        for item in items:
            nested = _first(item, "products", "items", "results")
            if isinstance(nested, list):
                products.extend(value for value in nested if isinstance(value, dict))
            else:
                products.append(item)
        return products

    @classmethod
    def _normalize_product(cls, raw: Dict[str, Any], site: str, sku: Optional[str] = None) -> Optional[Dict[str, Any]]:
        nested = raw.get("product")
        if isinstance(nested, dict):
            raw = nested
        asin = str(_first(raw, "asin", "productAsin", "product_asin") or "").strip().upper()
        if not ASIN_PATTERN.fullmatch(asin):
            return None

        star = _first(raw, "star", "ratingScore", "rating_score", "score")
        raw_rating = raw.get("rating")
        rating = _number(star)
        review_value = _first(raw, "reviewCount", "review_count", "ratingCount", "ratings")
        raw_rating_number = _number(raw_rating)
        if rating is None and raw_rating_number is not None and raw_rating_number <= 5:
            rating = raw_rating_number
        elif review_value is None and raw_rating is not None:
            # Pangolinfo's detail parser uses `star` for the score and
            # `rating` for the number of ratings.
            review_value = raw_rating

        price_value = _first(raw, "price", "currentPrice", "salePrice", "priceValue")
        price_text = str(price_value) if price_value is not None else ""
        currency = _first(raw, "currency", "currencyCode")
        if not currency:
            currency = "USD" if "$" in price_text else "EUR" if "€" in price_text else "GBP" if "£" in price_text else None

        bullets = _first(raw, "bulletPoints", "bullet_points", "featureBullets", "features") or []
        if isinstance(bullets, str):
            bullets = [bullets]
        image = _first(raw, "image", "imageUrl", "mainImage")
        if isinstance(image, list):
            image = image[0] if image else None

        if not sku:
            attributes = _first(raw, "attributes", "specifications", "productDetails")
            if isinstance(attributes, list):
                attributes = {
                    str(value.get("name") or value.get("key") or ""): value.get("value")
                    for value in attributes
                    if isinstance(value, dict)
                }
            if isinstance(attributes, dict):
                for key, value in attributes.items():
                    normalized_key = re.sub(r"[^a-z0-9]", "", str(key).lower())
                    if normalized_key in {"sku", "modelnumber", "itemmodelnumber", "manufacturerpartnumber", "manufacturernumber"}:
                        if value not in (None, ""):
                            sku = str(value).strip()
                            break

        return {
            "asin": asin,
            "sku": sku,
            "title": str(_first(raw, "title", "productTitle", "name") or "").strip(),
            "url": cls._canonical_url(site, asin),
            "brand": _first(raw, "brand", "byline"),
            "image": image,
            "price": _number(price_value),
            "currency": str(currency).upper() if currency else None,
            "rating": rating,
            "review_count": _integer(review_value),
            "bsr": _integer(_first(raw, "bsr", "bestSellerRank", "salesRank", "rank")),
            "bullet_points": [str(value).strip() for value in bullets if str(value).strip()][:10],
        }

    @classmethod
    def _similarity(cls, source: Dict[str, Any], candidate: Dict[str, Any]) -> float:
        source_tokens = set(cls._title_keywords(source["title"], limit=20))
        candidate_tokens = set(cls._title_keywords(candidate["title"], limit=20))
        union = source_tokens | candidate_tokens
        title_score = len(source_tokens & candidate_tokens) / len(union) if union else 0.0
        price_score = 0.0
        if source.get("price") and candidate.get("price"):
            price_score = max(0.0, 1 - abs(source["price"] - candidate["price"]) / max(source["price"], candidate["price"]))
        return round((title_score * 0.85 + price_score * 0.15) * 100, 2)

    @classmethod
    def _rank_candidates(cls, source: Dict[str, Any], raw_items: List[Dict[str, Any]], site: str, limit: int) -> List[Dict[str, Any]]:
        by_asin: Dict[str, Dict[str, Any]] = {}
        for raw in cls._expand_products(raw_items):
            candidate = cls._normalize_product(raw, site)
            if not candidate or candidate["asin"] == source["asin"] or candidate["asin"] in by_asin:
                continue
            candidate["similarity_score"] = cls._similarity(source, candidate)
            by_asin[candidate["asin"]] = candidate
        return sorted(
            by_asin.values(),
            key=lambda value: (-value["similarity_score"], -(value.get("review_count") or 0), value["asin"]),
        )[:limit]

    @staticmethod
    def _stats(source: Dict[str, Any], competitors: List[Dict[str, Any]]) -> tuple[Dict[str, Any], Dict[str, Dict[str, Optional[float]]]]:
        prices = [value["price"] for value in competitors if value.get("price") is not None]
        ratings = [value["rating"] for value in competitors if value.get("rating") is not None]
        reviews = [value["review_count"] for value in competitors if value.get("review_count") is not None]
        ranks = [value["bsr"] for value in competitors if value.get("bsr") is not None and value["bsr"] > 0]
        avg_price = mean(prices) if prices else None
        avg_rating = mean(ratings) if ratings else None
        avg_reviews = mean(reviews) if reviews else None
        avg_rank = mean(ranks) if ranks else None

        def pct(value, baseline):
            return _round((value - baseline) / baseline * 100) if value is not None and baseline else None

        summary = {
            "competitor_count": len(competitors),
            "average_price": _round(avg_price),
            "min_price": _round(min(prices)) if prices else None,
            "max_price": _round(max(prices)) if prices else None,
            "average_rating": _round(avg_rating),
            "total_reviews": sum(reviews),
            "best_bsr": min(ranks) if ranks else None,
        }
        dimensions = {
            "pricing": {
                "source_price": source.get("price"), "average_competitor_price": _round(avg_price),
                "min_competitor_price": summary["min_price"], "max_competitor_price": summary["max_price"],
                "source_vs_average_pct": pct(source.get("price"), avg_price),
            },
            "ratings": {
                "source_rating": source.get("rating"), "average_competitor_rating": _round(avg_rating),
                "highest_competitor_rating": max(ratings) if ratings else None,
                "source_vs_average": _round(source["rating"] - avg_rating) if source.get("rating") is not None and avg_rating is not None else None,
            },
            "reviews": {
                "source_review_count": source.get("review_count"), "average_competitor_reviews": _round(avg_reviews),
                "max_competitor_reviews": max(reviews) if reviews else None,
                "source_vs_average_pct": pct(source.get("review_count"), avg_reviews),
            },
            "ranking": {
                "source_bsr": source.get("bsr"), "best_competitor_bsr": min(ranks) if ranks else None,
                "average_competitor_bsr": _round(avg_rank),
                "source_vs_best": source["bsr"] - min(ranks) if source.get("bsr") is not None and ranks else None,
            },
            "content": {
                "source_title_length": len(source.get("title") or ""),
                "average_competitor_title_length": _round(mean([len(value.get("title") or "") for value in competitors])) if competitors else None,
                "source_bullet_count": len(source.get("bullet_points") or []),
                "average_competitor_bullet_count": _round(mean([len(value.get("bullet_points") or []) for value in competitors])) if competitors else None,
            },
        }
        return summary, dimensions

    @staticmethod
    def _fallback(dimensions: Dict[str, Dict[str, Optional[float]]], count: int) -> Dict[str, Any]:
        opportunities: List[str] = []
        risks: List[str] = []
        pricing = dimensions["pricing"]
        ratings = dimensions["ratings"]
        reviews = dimensions["reviews"]
        if pricing["source_vs_average_pct"] is not None:
            target = opportunities if pricing["source_vs_average_pct"] <= 0 else risks
            target.append(f"Source price is {abs(pricing['source_vs_average_pct']):.1f}% {'below' if pricing['source_vs_average_pct'] <= 0 else 'above'} the competitor average.")
        if ratings["source_vs_average"] is not None:
            target = opportunities if ratings["source_vs_average"] >= 0 else risks
            target.append(f"Source rating is {abs(ratings['source_vs_average']):.2f} points {'above' if ratings['source_vs_average'] >= 0 else 'below'} the competitor average.")
        if reviews["source_vs_average_pct"] is not None and reviews["source_vs_average_pct"] < 0:
            risks.append(f"Source review count is {abs(reviews['source_vs_average_pct']):.1f}% below the competitor average.")
        recommendations = [
            "Review the highest-similarity competitors before changing price or listing content.",
            "Validate missing price, rating, review, and ranking fields before making a commercial decision.",
        ]
        if count < 3:
            recommendations.insert(0, "Collect more competitor samples before making a commercial decision.")
        return {
            "executive_summary": f"Deterministic analysis completed from {count} matched competitors; no LLM narrative was used.",
            "opportunities": opportunities,
            "risks": risks,
            "recommendations": recommendations,
        }

    async def _narrative(self, source, competitors, summary, dimensions, warnings) -> tuple[Dict[str, Any], str, str]:
        provider = self._provider_resolver()
        fallback = self._fallback(dimensions, len(competitors))
        if provider == "none":
            warnings.append("LLM is not configured; deterministic fallback was used.")
            return fallback, "deterministic_fallback", provider
        prompt = (
            "Analyze only the supplied Amazon competitor facts. Do not invent values. Return JSON with "
            "executive_summary (string), opportunities (string array), risks (string array), and "
            "recommendations (priority-ordered string array, maximum 5).\n" +
            json.dumps({"source": source, "competitors": competitors, "summary": summary, "dimensions": dimensions}, ensure_ascii=False)
        )
        try:
            llm = self._llm_factory(temperature=0.2)
            response = await asyncio.get_running_loop().run_in_executor(None, lambda: llm.invoke(prompt))
            content = response.content.strip()
            fenced = re.search(r"```(?:json)?\s*([\s\S]*?)```", content)
            parsed = json.loads(fenced.group(1) if fenced else content)
            if not isinstance(parsed, dict) or not isinstance(parsed.get("executive_summary"), str):
                raise ValueError("invalid report shape")
            for key in ("opportunities", "risks", "recommendations"):
                if not isinstance(parsed.get(key), list) or not all(isinstance(value, str) for value in parsed[key]):
                    raise ValueError("invalid report shape")
                parsed[key] = [value.strip() for value in parsed[key] if value.strip()][:5]
            return parsed, "llm", provider
        except Exception as exc:
            logger.warning(f"Competitor report LLM fallback: {type(exc).__name__}")
            warnings.append(f"LLM analysis failed ({type(exc).__name__}); deterministic fallback was used.")
            return fallback, "deterministic_fallback", provider

    async def analyze(self, request: CompetitorAnalysisRequest) -> Dict[str, Any]:
        site = amazon_site_from_url(request.source_url)
        source_url = request.source_url or self._canonical_url(site, request.asin)
        raw_source = await self.client.product_detail(source_url)
        source = self._normalize_product(raw_source, site, request.sku)
        if not source:
            raise ExternalServiceError("Pangolinfo", "product detail does not contain a valid ASIN")
        if source["asin"] != request.asin:
            raise ExternalServiceError("Pangolinfo", "product detail ASIN does not match the request")
        if not source["title"]:
            raise ExternalServiceError("Pangolinfo", "product detail does not contain a title")

        keywords = self._title_keywords(source["title"])
        if not keywords:
            raise ExternalServiceError("Pangolinfo", "product title does not contain searchable keywords")
        raw_candidates = await self.client.keyword_search(site, " ".join(keywords))
        competitors = self._rank_candidates(source, raw_candidates, site, request.competitor_limit)
        warnings: List[str] = []
        if len(competitors) < request.competitor_limit:
            warnings.append(f"Only {len(competitors)} unique competitors were returned for the requested limit of {request.competitor_limit}.")
        summary, dimensions = self._stats(source, competitors)
        narrative, generated_by, provider = await self._narrative(source, competitors, summary, dimensions, warnings)
        result = {
            "source_product": source,
            "competitor_pool": competitors,
            "summary": summary,
            "dimensions": dimensions,
            **narrative,
            "metadata": {
                "source": "pangolinfo", "query_keywords": keywords,
                "generated_by": generated_by, "llm_provider": provider,
                "warnings": warnings, "competitor_limit": request.competitor_limit,
            },
        }
        return CompetitorAnalysisResult.model_validate(result).model_dump()


competitor_analysis_service = CompetitorAnalysisService()
