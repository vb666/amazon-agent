"""
阿里巴巴采集器 - 带反检测配置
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


class AlibabaCrawler:
    """阿里巴巴/1688 采集器 - 带反检测"""

    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    ]

    def __init__(self, headless: bool = True):
        self.headless = headless
        self.driver = None

    def _init_driver(self):
        """初始化浏览器驱动 - 带反检测"""
        options = Options()

        if self.headless:
            options.add_argument("--headless=new")

        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--window-size=1920,1080")
        # 代理配置
        options.add_argument("--proxy-server=http://127.0.0.1:7897")

        options.add_argument(f"--user-agent={random.choice(self.USER_AGENTS)}")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)

        # 禁用图片加载
        prefs = {"profile.managed_default_content_settings.images": 2}
        options.add_experimental_option("prefs", prefs)

        self.driver = webdriver.Chrome(options=options)

        # 反检测
        self.driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
            "source": """
                Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                window.navigator.chrome = {runtime: {}};
                Object.defineProperty(navigator, 'languages', {get: () => ['zh-CN', 'zh', 'en']});
            """
        })

        self.driver.implicitly_wait(10)

    def _random_delay(self, min_sec=1, max_sec=3):
        """随机延迟"""
        time.sleep(random.uniform(min_sec, max_sec))
    
    def close(self):
        """关闭浏览器"""
        if self.driver:
            self.driver.quit()
            self.driver = None
    
    def crawl_product(self, url: str) -> Dict:
        """
        采集单个商品
        
        Args:
            url: 商品URL
        
        Returns:
            商品数据字典
        """
        if not self.driver:
            self._init_driver()
        
        try:
            logger.info(f"开始采集: {url}")
            self.driver.get(url)
            time.sleep(2)
            
            # 解析页面
            soup = BeautifulSoup(self.driver.page_source, "html.parser")
            
            # 提取商品信息
            product = {
                "url": url,
                "title": self._extract_title(soup),
                "price": self._extract_price(soup),
                "images": self._extract_images(soup),
                "specs": self._extract_specs(soup),
                "description": self._extract_description(soup),
                "supplier": self._extract_supplier(soup)
            }
            
            logger.info(f"采集成功: {product['title']}")
            return product
            
        except Exception as e:
            logger.error(f"采集失败: {url}, 错误: {e}")
            return {"url": url, "error": str(e)}
    
    def crawl_products(self, urls: List[str]) -> List[Dict]:
        """
        批量采集商品
        
        Args:
            urls: 商品URL列表
        
        Returns:
            商品数据列表
        """
        results = []
        for url in urls:
            result = self.crawl_product(url)
            results.append(result)
            time.sleep(1)  # 避免请求过快
        return results
    
    def _extract_title(self, soup: BeautifulSoup) -> str:
        """提取标题"""
        try:
            title_elem = soup.select_one("h1.title")
            return title_elem.text.strip() if title_elem else ""
        except:
            return ""
    
    def _extract_price(self, soup: BeautifulSoup) -> Dict:
        """提取价格"""
        try:
            price_elem = soup.select_one(".price")
            if price_elem:
                price_text = price_elem.text.strip()
                # 解析价格区间
                return {"text": price_text, "min": 0, "max": 0, "unit": "CNY"}
            return {"text": "", "min": 0, "max": 0, "unit": "CNY"}
        except:
            return {"text": "", "min": 0, "max": 0, "unit": "CNY"}
    
    def _extract_images(self, soup: BeautifulSoup) -> List[str]:
        """提取图片"""
        try:
            images = []
            img_elems = soup.select(".detail-gallery img")
            for img in img_elems[:5]:  # 最多5张
                src = img.get("src") or img.get("data-src")
                if src:
                    images.append(src)
            return images
        except:
            return []
    
    def _extract_specs(self, soup: BeautifulSoup) -> Dict:
        """提取规格参数"""
        try:
            specs = {}
            spec_elems = soup.select(".detail-attributes li")
            for spec in spec_elems:
                text = spec.text.strip()
                if ":" in text or "：" in text:
                    key, value = text.split(":" if ":" in text else "：", 1)
                    specs[key.strip()] = value.strip()
            return specs
        except:
            return {}
    
    def _extract_description(self, soup: BeautifulSoup) -> str:
        """提取描述"""
        try:
            desc_elem = soup.select_one(".detail-desc")
            return desc_elem.text.strip() if desc_elem else ""
        except:
            return ""
    
    def _extract_supplier(self, soup: BeautifulSoup) -> Dict:
        """提取供应商信息"""
        try:
            supplier = {}
            name_elem = soup.select_one(".company-name")
            if name_elem:
                supplier["name"] = name_elem.text.strip()
            return supplier
        except:
            return {}
