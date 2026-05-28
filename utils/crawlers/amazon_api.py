"""
Amazon SP-API 数据获取（官方接口）

使用 Amazon Selling Partner API 获取真实数据，无需爬虫。
需要在 .env 中配置：
  AMAZON_SP_API_CLIENT_ID
  AMAZON_SP_API_CLIENT_SECRET
  AMAZON_SP_API_REFRESH_TOKEN
"""

import httpx
from typing import Dict, List, Optional
from loguru import logger
from app.core.config import settings


class AmazonAPI:
    """Amazon SP-API 客户端"""

    BASE_URL = "https://sellingpartnerapi-na.amazon.com"

    def __init__(self):
        self.access_token = None
        self.client_id = getattr(settings, 'AMAZON_SP_API_CLIENT_ID', None)
        self.client_secret = getattr(settings, 'AMAZON_SP_API_CLIENT_SECRET', None)
        self.refresh_token = getattr(settings, 'AMAZON_SP_API_REFRESH_TOKEN', None)

    async def _get_access_token(self) -> str:
        """获取访问令牌"""
        if self.access_token:
            return self.access_token

        if not self.refresh_token:
            raise ValueError("未配置 Amazon SP_API_REFRESH_TOKEN")

        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://api.amazon.com/auth/o2/token",
                data={
                    "grant_type": "refresh_token",
                    "refresh_token": self.refresh_token,
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                }
            )
            response.raise_for_status()
            data = response.json()
            self.access_token = data["access_token"]
            return self.access_token

    async def search_products(self, keywords: str, marketplace: str = "ATVPDKIKX0DER") -> List[Dict]:
        """
        搜索商品（通过 Catalog Items API）

        Args:
            keywords: 搜索关键词
            marketplace: 市场 ID（美国站默认）

        Returns:
            商品列表
        """
        try:
            token = await self._get_access_token()

            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.BASE_URL}/catalog/2022-04-01/items",
                    headers={"x-amz-access-token": token},
                    params={
                        "keywords": keywords,
                        "marketplaceIds": marketplace,
                        "includedData": "summaries,attributes,salesRanks",
                        "pageSize": 10,
                    }
                )
                response.raise_for_status()
                data = response.json()

                products = []
                for item in data.get("items", []):
                    summary = item.get("summaries", [{}])[0]
                    products.append({
                        "asin": item.get("asin"),
                        "title": summary.get("item_name", ""),
                        "brand": summary.get("brand", ""),
                        "category": summary.get("productType", ""),
                        "marketplace": marketplace,
                    })

                return products

        except Exception as e:
            logger.error(f"Amazon API search failed: {e}")
            return []

    async def get_product_details(self, asin: str, marketplace: str = "ATVPDKIKX0DER") -> Dict:
        """
        获取商品详情

        Args:
            asin: Amazon ASIN
            marketplace: 市场 ID

        Returns:
            商品详情
        """
        try:
            token = await self._get_access_token()

            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.BASE_URL}/catalog/2022-04-01/items/{asin}",
                    headers={"x-amz-access-token": token},
                    params={
                        "marketplaceIds": marketplace,
                        "includedData": "summaries,attributes,salesRanks,images",
                    }
                )
                response.raise_for_status()
                data = response.json()

                summary = data.get("summaries", [{}])[0]
                attributes = data.get("attributes", {})
                sales_ranks = data.get("salesRanks", {})

                return {
                    "asin": asin,
                    "title": summary.get("item_name", ""),
                    "brand": summary.get("brand", ""),
                    "category": summary.get("productType", ""),
                    "attributes": attributes,
                    "sales_ranks": sales_ranks,
                }

        except Exception as e:
            logger.error(f"Amazon API get details failed: {e}")
            return {"asin": asin, "error": str(e)}

    async def get_pricing(self, asin: str, marketplace: str = "ATVPDKIKX0DER") -> Dict:
        """
        获取商品价格（通过 Pricing API）

        Args:
            asin: Amazon ASIN
            marketplace: 市场 ID

        Returns:
            价格信息
        """
        try:
            token = await self._get_access_token()

            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.BASE_URL}/products/pricing/v0/items/{asin}/offers",
                    headers={"x-amz-access-token": token},
                    params={
                        "MarketplaceId": marketplace,
                        "ItemCondition": "New",
                    }
                )
                response.raise_for_status()
                data = response.json()

                offers = data.get("payload", {}).get("Offers", [])
                if offers:
                    price = offers[0].get("BuyingPrice", {})
                    return {
                        "asin": asin,
                        "price": price.get("Amount", 0),
                        "currency": price.get("CurrencyCode", "USD"),
                        "condition": "New",
                    }

                return {"asin": asin, "price": 0, "currency": "USD"}

        except Exception as e:
            logger.error(f"Amazon API pricing failed: {e}")
            return {"asin": asin, "error": str(e)}


# 全局实例
amazon_api = AmazonAPI()
