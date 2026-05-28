"""
1688 采集器 - Playwright 版本
"""

import asyncio
import random
from pathlib import Path
from typing import Dict, List
from loguru import logger


class AlibabaPlaywrightCrawler:
    """基于 Playwright 的 1688 采集器"""

    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    ]

    def __init__(self, proxy: str = "http://127.0.0.1:7897"):
        self.proxy = proxy
        self.browser = None
        self.context = None
        self.page = None

    async def _init_browser(self):
        """初始化浏览器（加载已保存的 Cookie，不使用代理）"""
        from playwright.async_api import async_playwright

        self._pw = await async_playwright().start()
        # 1688 是中国网站，不需要代理
        self.browser = await self._pw.chromium.launch(
            headless=True,
        )
        self.context = await self.browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent=random.choice(self.USER_AGENTS),
            locale="zh-CN",
        )

        # 加载已保存的 Cookie
        import json
        cookie_file = Path("f:/ai-demo/agent/utils/crawlers/cookies_1688.json")
        if cookie_file.exists():
            try:
                with open(cookie_file, "r", encoding="utf-8") as f:
                    cookies = json.load(f)
                await self.context.add_cookies(cookies)
                logger.info(f"已加载 {len(cookies)} 个 Cookie")
            except Exception as e:
                logger.warning(f"加载 Cookie 失败: {e}")

        self.page = await self.context.new_page()

        await self.page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
        """)

    async def _close_browser(self):
        """关闭浏览器"""
        if self.browser:
            await self.browser.close()
        if self._pw:
            await self._pw.stop()

    async def search_products(self, keywords: str, max_results: int = 5) -> List[Dict]:
        """
        搜索 1688 商品

        Args:
            keywords: 搜索关键词
            max_results: 最大返回数量

        Returns:
            商品列表
        """
        if not self.browser:
            await self._init_browser()

        import urllib.parse

        for attempt in range(3):
            try:
                search_url = f"https://s.1688.com/selloffer/offer_search.htm?keywords={urllib.parse.quote(keywords)}"
                logger.info(f"1688 搜索 (尝试 {attempt+1}): {keywords}")

                await self.page.goto(search_url, wait_until="domcontentloaded", timeout=20000)

                # 等待内容加载
                for _ in range(5):
                    await self.page.wait_for_timeout(2000)
                    content = await self.page.content()
                    if "offer" in content.lower() or "sm-offer" in content.lower():
                        break

                # 检查是否被拦截
                title = await self.page.title()
                if "验证" in title or "滑动" in title:
                    logger.warning(f"1688 被拦截，等待重试")
                    await self.page.wait_for_timeout(5000 * (attempt + 1))
                    continue

                # 提取商品信息
                products = await self.page.evaluate("""() => {
                    const results = [];
                    // 1688 搜索结果选择器
                    const selectors = [
                        '.sm-offer-item',
                        '.offer-list-row .item',
                        '[data-offer]',
                        '.app-offer-card',
                    ];

                    let items = [];
                    for (const sel of selectors) {
                        items = document.querySelectorAll(sel);
                        if (items.length > 0) break;
                    }

                    items.forEach(el => {
                        try {
                            const titleEl = el.querySelector('.title, .offer-title, h4, h3');
                            const priceEl = el.querySelector('.price, .sm-offer-priceNum, .offer-price');
                            const imgEl = el.querySelector('img');

                            const title = titleEl ? titleEl.textContent.trim() : '';
                            const price = priceEl ? priceEl.textContent.trim() : '';
                            const img = imgEl ? imgEl.src : '';

                            if (title && title.length > 5) {
                                results.push({
                                    title: title.substring(0, 200),
                                    price: price,
                                    image: img,
                                });
                            }
                        } catch(e) {}
                    });

                    return results.slice(0, 5);
                }""")

                logger.info(f"1688 找到 {len(products)} 个商品")
                return products[:max_results]

            except Exception as e:
                logger.error(f"1688 搜索失败: {e}")
                if attempt < 2:
                    await self.page.wait_for_timeout(5000 * (attempt + 1))
                    continue

        return []

    async def get_product_detail(self, url: str) -> Dict:
        """获取 1688 商品详情"""
        if not self.browser:
            await self._init_browser()

        try:
            await self.page.goto(url, wait_until="domcontentloaded", timeout=20000)
            await self.page.wait_for_timeout(3000)

            detail = await self.page.evaluate("""() => {
                const title = document.querySelector('.title-text, h1')?.textContent?.trim() || '';
                const price = document.querySelector('.price-text, .sm-offer-priceNum')?.textContent?.trim() || '';
                const supplier = document.querySelector('.company-name, .shop-name')?.textContent?.trim() || '';

                const images = [];
                document.querySelectorAll('.detail-gallery img, .tab-pane img').forEach(img => {
                    if (img.src) images.push(img.src);
                });

                return {
                    title,
                    price,
                    supplier,
                    images: images.slice(0, 5),
                };
            }""")

            return detail

        except Exception as e:
            logger.error(f"1688 详情获取失败: {e}")
            return {"error": str(e)}


# 同步包装器
def search_1688_products_sync(keywords: str, max_results: int = 5, proxy: str = "http://127.0.0.1:7897") -> List[Dict]:
    """同步搜索 1688"""
    crawler = AlibabaPlaywrightCrawler(proxy=proxy)
    loop = asyncio.new_event_loop()
    try:
        result = loop.run_until_complete(crawler.search_products(keywords, max_results))
        return result
    finally:
        loop.run_until_complete(crawler._close_browser())
        loop.close()
