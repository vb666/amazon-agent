"""
Amazon 采集器 - 带反检测配置
"""

import time
import random
from typing import List, Dict, Optional
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup
from loguru import logger


class AmazonCrawler:
    """Amazon 采集器 - 带反检测"""

    # 真实 User-Agent 列表
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    ]

    def __init__(self, headless: bool = False):
        self.headless = headless
        self.driver = None

    def _init_driver(self):
        """初始化浏览器驱动 - 带反检测"""
        options = Options()

        if self.headless:
            options.add_argument("--headless=new")

        # 基础配置
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--window-size=1920,1080")

        # 代理配置
        options.add_argument("--proxy-server=http://127.0.0.1:7897")

        # 反检测配置
        options.add_argument(f"--user-agent={random.choice(self.USER_AGENTS)}")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)

        # 禁用图片加载（加速）
        prefs = {"profile.managed_default_content_settings.images": 2}
        options.add_experimental_option("prefs", prefs)

        self.driver = webdriver.Chrome(options=options)

        # 反检测: 修改 navigator.webdriver
        self.driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
            "source": """
                Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                window.navigator.chrome = {runtime: {}};
                Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']});
                Object.defineProperty(navigator, 'platform', {get: () => 'Win32'});
            """
        })

        self.driver.implicitly_wait(10)

    def _random_delay(self, min_sec=1, max_sec=3):
        """随机延迟，模拟人类行为"""
        time.sleep(random.uniform(min_sec, max_sec))
    
    def close(self):
        """关闭浏览器"""
        if self.driver:
            self.driver.quit()
            self.driver = None
    
    def crawl_product(self, asin: str) -> Dict:
        """
        采集单个商品

        Args:
            asin: Amazon ASIN

        Returns:
            商品数据字典
        """
        if not self.driver:
            self._init_driver()

        url = f"https://www.amazon.com/dp/{asin}"

        try:
            logger.info(f"开始采集: ASIN={asin}")
            self.driver.get(url)
            self._random_delay(2, 4)

            # 检查是否被拦截
            page_source = self.driver.page_source
            if 'captcha' in page_source.lower() or 'robot' in page_source.lower():
                logger.warning(f"被拦截: ASIN={asin}")
                return {"asin": asin, "error": "Blocked by Amazon (captcha/robot check)"}

            # 解析页面
            soup = BeautifulSoup(page_source, "html.parser")
            
            # 提取商品信息
            product = {
                "asin": asin,
                "url": url,
                "title": self._extract_title(soup),
                "price": self._extract_price(soup),
                "rating": self._extract_rating(soup),
                "review_count": self._extract_review_count(soup),
                "bsr": self._extract_bsr(soup),
                "images": self._extract_images(soup),
                "bullet_points": self._extract_bullet_points(soup),
                "brand": self._extract_brand(soup)
            }
            
            logger.info(f"采集成功: {product['title'][:50]}...")
            return product
            
        except Exception as e:
            logger.error(f"采集失败: ASIN={asin}, 错误: {e}")
            return {"asin": asin, "error": str(e)}
    
    def crawl_competitors(self, asin_list: List[str]) -> List[Dict]:
        """
        批量采集竞品
        
        Args:
            asin_list: ASIN列表
        
        Returns:
            商品数据列表
        """
        results = []
        for asin in asin_list:
            result = self.crawl_product(asin)
            results.append(result)
            time.sleep(2)  # 避免被封
        return results
    
    def _extract_title(self, soup: BeautifulSoup) -> str:
        """提取标题"""
        try:
            title_elem = soup.select_one("#productTitle")
            return title_elem.text.strip() if title_elem else ""
        except:
            return ""
    
    def _extract_price(self, soup: BeautifulSoup) -> float:
        """提取价格"""
        try:
            price_elem = soup.select_one(".a-price .a-offscreen")
            if price_elem:
                price_text = price_elem.text.strip()
                return float(price_text.replace("$", "").replace(",", ""))
            return 0.0
        except:
            return 0.0
    
    def _extract_rating(self, soup: BeautifulSoup) -> float:
        """提取评分"""
        try:
            rating_elem = soup.select_one("#acrPopover")
            if rating_elem:
                rating_text = rating_elem.get("title", "")
                return float(rating_text.split()[0])
            return 0.0
        except:
            return 0.0
    
    def _extract_review_count(self, soup: BeautifulSoup) -> int:
        """提取评价数"""
        try:
            review_elem = soup.select_one("#acrCustomerReviewCount")
            if review_elem:
                review_text = review_elem.text.strip()
                return int(review_text.replace(",", "").split()[0])
            return 0
        except:
            return 0
    
    def _extract_bsr(self, soup: BeautifulSoup) -> int:
        """提取 BSR 排名"""
        try:
            bsr_elem = soup.select_one("#SalesRank, #detailBulletsWrapper_feature_div")
            if bsr_elem:
                bsr_text = bsr_elem.text
                # 解析 BSR
                import re
                match = re.search(r"#([\d,]+)", bsr_text)
                if match:
                    return int(match.group(1).replace(",", ""))
            return 0
        except:
            return 0
    
    def _extract_images(self, soup: BeautifulSoup) -> List[str]:
        """提取图片"""
        try:
            images = []
            img_elems = soup.select("#altImages img")
            for img in img_elems[:5]:
                src = img.get("src")
                if src:
                    images.append(src)
            return images
        except:
            return []
    
    def _extract_bullet_points(self, soup: BeautifulSoup) -> List[str]:
        """提取五点描述"""
        try:
            points = []
            point_elems = soup.select("#feature-bullets li span")
            for point in point_elems[:5]:
                text = point.text.strip()
                if text and not text.startswith("›"):
                    points.append(text)
            return points
        except:
            return []
    
    def _extract_brand(self, soup: BeautifulSoup) -> str:
        """提取品牌"""
        try:
            brand_elem = soup.select_one("#bylineInfo")
            return brand_elem.text.strip() if brand_elem else ""
        except:
            return ""
