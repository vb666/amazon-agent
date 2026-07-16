"""Schemas and input validation for competitor analysis."""

import re
from typing import Dict, List, Optional
from urllib.parse import parse_qs, urlsplit

from pydantic import BaseModel, Field, field_validator, model_validator


ASIN_PATTERN = re.compile(r"^[A-Z0-9]{10}$")
AMAZON_SITES = {
    "amazon.com": "amz_us",
    "amazon.ca": "amz_ca",
    "amazon.co.uk": "amz_uk",
    "amazon.de": "amz_de",
    "amazon.fr": "amz_fr",
    "amazon.it": "amz_it",
    "amazon.es": "amz_es",
    "amazon.co.jp": "amz_jp",
}
_ASIN_PATH_PATTERNS = (
    re.compile(r"/(?:dp|product-reviews)/([A-Z0-9]{10})(?:[/?]|$)", re.IGNORECASE),
    re.compile(r"/gp/(?:product|aw/d)/([A-Z0-9]{10})(?:[/?]|$)", re.IGNORECASE),
)


def _amazon_root_domain(hostname: str) -> Optional[str]:
    hostname = hostname.lower().rstrip(".")
    for domain in AMAZON_SITES:
        if hostname == domain or hostname in {f"www.{domain}", f"smile.{domain}", f"m.{domain}"}:
            return domain
    return None


def extract_asin_from_amazon_url(url: str) -> str:
    """Validate an Amazon product URL and return its normalized ASIN."""
    try:
        parsed = urlsplit(url)
    except ValueError as exc:
        raise ValueError("source_url is not a valid URL") from exc

    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("source_url must be an HTTP(S) Amazon URL")
    if parsed.username or parsed.password or parsed.port:
        raise ValueError("source_url must not contain credentials or a custom port")
    if not _amazon_root_domain(parsed.hostname):
        raise ValueError("source_url must use a supported Amazon domain")

    for pattern in _ASIN_PATH_PATTERNS:
        match = pattern.search(parsed.path)
        if match:
            return match.group(1).upper()

    query_asin = parse_qs(parsed.query).get("asin", [""])[0].strip().upper()
    if ASIN_PATTERN.fullmatch(query_asin):
        return query_asin
    raise ValueError("source_url must contain a valid Amazon ASIN")


def amazon_site_from_url(url: Optional[str]) -> str:
    if not url:
        return "amz_us"
    domain = _amazon_root_domain(urlsplit(url).hostname or "")
    if not domain:
        raise ValueError("source_url must use a supported Amazon domain")
    return AMAZON_SITES[domain]


class CompetitorAnalysisRequest(BaseModel):
    source_url: Optional[str] = Field(None, max_length=1000)
    asin: Optional[str] = Field(None, min_length=10, max_length=10)
    sku: Optional[str] = Field(None, max_length=100)
    competitor_limit: int = Field(5, ge=3, le=10)

    @field_validator("source_url", "sku", mode="before")
    @classmethod
    def strip_optional_text(cls, value):
        if value is None:
            return None
        value = str(value).strip()
        return value or None

    @field_validator("asin", mode="before")
    @classmethod
    def validate_asin(cls, value):
        if value is None:
            return None
        value = str(value).strip().upper()
        if not ASIN_PATTERN.fullmatch(value):
            raise ValueError("asin must be exactly 10 letters or digits")
        return value

    @model_validator(mode="after")
    def validate_source(self):
        if not self.source_url and not self.asin:
            raise ValueError("source_url or asin is required")
        if self.source_url:
            url_asin = extract_asin_from_amazon_url(self.source_url)
            if self.asin and self.asin != url_asin:
                raise ValueError("source_url and asin refer to different products")
            self.asin = url_asin
        return self


class ProductSnapshot(BaseModel):
    asin: str
    sku: Optional[str] = None
    title: str
    url: str
    brand: Optional[str] = None
    image: Optional[str] = None
    price: Optional[float] = None
    currency: Optional[str] = None
    rating: Optional[float] = None
    review_count: Optional[int] = None
    bsr: Optional[int] = None
    bullet_points: List[str] = Field(default_factory=list)
    similarity_score: Optional[float] = None


class CompetitorSummary(BaseModel):
    competitor_count: int
    average_price: Optional[float] = None
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    average_rating: Optional[float] = None
    total_reviews: int = 0
    best_bsr: Optional[int] = None


class AnalysisMetadata(BaseModel):
    source: str = "pangolinfo"
    query_keywords: List[str]
    generated_by: str
    llm_provider: str
    warnings: List[str] = Field(default_factory=list)
    competitor_limit: int


class CompetitorAnalysisResult(BaseModel):
    source_product: ProductSnapshot
    competitor_pool: List[ProductSnapshot]
    summary: CompetitorSummary
    dimensions: Dict[str, Dict[str, Optional[float]]]
    executive_summary: str
    opportunities: List[str]
    risks: List[str]
    recommendations: List[str]
    metadata: AnalysisMetadata
