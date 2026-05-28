"""
Amazon 采集器 - Playwright 版本（更强反检测）
"""

import asyncio
import time
from typing import Dict, List
from loguru import logger


class AmazonPlaywrightCrawler:
    """基于 Playwright 的 Amazon 采集器"""

    def __init__(self, proxy: str = "http://127.0.0.1:7897"):
        self.proxy = proxy
        self.browser = None
        self.context = None
        self.page = None

    async def _init_browser(self):
        """初始化浏览器"""
        from playwright.async_api import async_playwright

        self._pw = await async_playwright().start()
        self.browser = await self._pw.chromium.launch(
            headless=True,
            proxy={"server": self.proxy}
        )
        self.context = await self.browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            locale="en-US",
        )
        self.page = await self.context.new_page()

        # 反检测脚本
        await self.page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
            window.navigator.chrome = {runtime: {}};
            Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']});
        """)

    async def _close_browser(self):
        """关闭浏览器"""
        if self.browser:
            await self.browser.close()
        if self._pw:
            await self._pw.stop()

    async def _dismiss_popup(self):
        """关闭弹窗"""
        try:
            # 方式1: 点击关闭按钮
            for selector in ['[data-action="a-popover-close"]', '.a-button-close', '#a-popover-1-close']:
                try:
                    btn = self.page.locator(selector).first
                    if await btn.is_visible(timeout=1000):
                        await btn.click()
                        await self.page.wait_for_timeout(500)
                        return
                except:
                    pass

            # 方式2: 按 ESC
            await self.page.keyboard.press("Escape")
            await self.page.wait_for_timeout(500)

            # 方式3: 点击弹窗外部区域
            await self.page.mouse.click(100, 100)
            await self.page.wait_for_timeout(500)
        except:
            pass

    async def search_products(self, keywords: str, max_results: int = 5) -> List[Dict]:
        """
        搜索 Amazon 商品

        Args:
            keywords: 搜索关键词
            max_results: 最大返回数量

        Returns:
            商品列表
        """
        if not self.browser:
            await self._init_browser()

        import urllib.parse
        import os

        # 重试机制
        for attempt in range(3):
            try:
                search_url = f"https://www.amazon.com/s?k={urllib.parse.quote(keywords)}"
                logger.info(f"搜索 (尝试 {attempt+1}): {keywords}")

                await self.page.goto(search_url, wait_until="domcontentloaded", timeout=20000)

                # 等待内容加载
                for _ in range(5):
                    await self.page.wait_for_timeout(2000)
                    content = await self.page.content()
                    if "data-asin" in content:
                        break

                # 检查是否被限流
                title = await self.page.title()
                if "Sorry" in title or "Something went wrong" in title:
                    logger.warning(f"被限流，等待后重试 (尝试 {attempt+1})")
                    await self.page.wait_for_timeout(5000 * (attempt + 1))
                    continue

                # 关闭弹窗
                await self._dismiss_popup()
                await self._dismiss_popup()

                # 提取商品信息
                js_path = os.path.join(os.path.dirname(__file__), "extract_products.js")
                with open(js_path, "r", encoding="utf-8") as f:
                    js_code = f.read()
                products = await self.page.evaluate(js_code)

                logger.info(f"找到 {len(products)} 个商品")
                return products[:max_results]

            except Exception as e:
                logger.error(f"搜索失败: {e}")
                if attempt < 2:
                    await self.page.wait_for_timeout(5000 * (attempt + 1))
                    continue

        return []

    async def get_product_detail(self, asin: str) -> Dict:
        """
        获取商品详情

        Args:
            asin: Amazon ASIN

        Returns:
            商品详情
        """
        if not self.browser:
            await self._init_browser()

        try:
            url = f"https://www.amazon.com/dp/{asin}"
            logger.info(f"采集详情: {asin}")

            await self.page.goto(url, wait_until="domcontentloaded", timeout=20000)
            await self.page.wait_for_timeout(3000)
            await self._dismiss_popup()

            detail = await self.page.evaluate("""() => {
                const title = document.querySelector('#productTitle')?.textContent?.trim() || '';
                const priceEl = document.querySelector('.a-price .a-offscreen');
                const price = priceEl ? parseFloat(priceEl.textContent.replace('$', '').replace(',', '')) : 0;
                const rating = parseFloat(document.querySelector('#acrPopover')?.getAttribute('title')?.split(' ')[0] || '0');
                const reviewCount = parseInt(document.querySelector('#acrCustomerReviewCount')?.textContent?.replace(/[,]/g, '') || '0');
                const brand = document.querySelector('#bylineInfo')?.textContent?.trim() || '';

                // BSR
                let bsr = 0;
                const bsrEl = document.querySelector('#SalesRank, #detailBulletsWrapper_feature_div');
                if (bsrEl) {
                    const match = bsrEl.textContent.match(/#([\\d,]+)/);
                    if (match) bsr = parseInt(match[1].replace(/,/g, ''));
                }

                // 图片
                const images = [];
                document.querySelectorAll('#altImages img').forEach(img => {
                    const src = img.src;
                    if (src && !src.includes('play-icon')) images.push(src);
                });

                // 五点描述
                const bulletPoints = [];
                document.querySelectorAll('#feature-bullets li span').forEach(el => {
                    const text = el.textContent.trim();
                    if (text && !text.startsWith('›') && text.length > 10) {
                        bulletPoints.push(text);
                    }
                });

                return {
                    asin: arguments[0] || '',
                    title, price, rating, review_count: reviewCount,
                    brand, bsr, images: images.slice(0, 5),
                    bullet_points: bulletPoints.slice(0, 5),
                };
            }""")

            detail["asin"] = asin
            logger.info(f"采集成功: {detail['title'][:50]}...")
            return detail

        except Exception as e:
            logger.error(f"采集失败: {asin} - {e}")
            return {"asin": asin, "error": str(e)}


# 同步包装器，供 CrewAI 工具调用
def search_amazon_products_sync(keywords: str, max_results: int = 5, proxy: str = "http://127.0.0.1:7897") -> List[Dict]:
    """同步搜索"""
    crawler = AmazonPlaywrightCrawler(proxy=proxy)
    loop = asyncio.new_event_loop()
    try:
        result = loop.run_until_complete(crawler.search_products(keywords, max_results))
        return result
    finally:
        loop.run_until_complete(crawler._close_browser())
        loop.close()


def get_amazon_product_sync(asin: str) -> Dict:
    """同步获取详情"""
    crawler = AmazonPlaywrightCrawler()
    loop = asyncio.new_event_loop()
    try:
        result = loop.run_until_complete(crawler.get_product_detail(asin))
        return result
    finally:
        loop.run_until_complete(crawler._close_browser())
        loop.close()
