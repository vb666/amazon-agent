"""
Amazon 浏览器自动化 - 完整实现
"""

import time
import os
import json
from typing import Optional, Dict, List
from datetime import datetime
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from loguru import logger


class AmazonBrowserAutomation:
    """Amazon Seller Central 浏览器自动化"""
    
    # Amazon Seller Central URLs
    BASE_URL = "https://sellercentral.amazon.com"
    LOGIN_URL = "https://sellercentral.amazon.com/ap/signin"
    INVENTORY_URL = "https://sellercentral.amazon.com/inventory"
    ADD_PRODUCT_URL = "https://sellercentral.amazon.com/product/add"
    
    def __init__(
        self,
        headless: bool = False,
        user_data_dir: Optional[str] = None,
        proxy: Optional[str] = None
    ):
        """
        初始化浏览器自动化
        
        Args:
            headless: 是否无头模式
            user_data_dir: 用户数据目录（用于保持登录状态）
            proxy: 代理地址
        """
        self.headless = headless
        self.user_data_dir = user_data_dir
        self.proxy = proxy
        self.driver = None
        self.wait = None
        self.actions = None
        self.screenshot_dir = Path("screenshots")
        self.screenshot_dir.mkdir(exist_ok=True)
    
    def _init_driver(self):
        """初始化 Chrome 驱动"""
        options = Options()
        
        # 基础配置
        if self.headless:
            options.add_argument("--headless=new")
        
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--window-size=1920,1080")
        
        # User-Agent
        options.add_argument(
            "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        
        # 用户数据目录（保持登录状态）
        if self.user_data_dir:
            options.add_argument(f"--user-data-dir={self.user_data_dir}")
        
        # 代理
        if self.proxy:
            options.add_argument(f"--proxy-server={self.proxy}")
        
        # 禁用自动化检测
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)
        
        # 创建驱动
        self.driver = webdriver.Chrome(options=options)
        self.driver.implicitly_wait(10)
        self.wait = WebDriverWait(self.driver, 30)
        self.actions = ActionChains(self.driver)
        
        # 执行反检测脚本
        self.driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
            "source": """
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                })
            """
        })
        
        logger.info("浏览器驱动初始化完成")
    
    def close(self):
        """关闭浏览器"""
        if self.driver:
            self.driver.quit()
            self.driver = None
            logger.info("浏览器已关闭")
    
    def take_screenshot(self, name: str) -> str:
        """
        截图
        
        Args:
            name: 截图名称
        
        Returns:
            截图路径
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{name}_{timestamp}.png"
        filepath = self.screenshot_dir / filename
        self.driver.save_screenshot(str(filepath))
        logger.info(f"截图已保存: {filepath}")
        return str(filepath)
    
    def login(
        self,
        email: str,
        password: str,
        mfa_code: Optional[str] = None
    ) -> bool:
        """
        登录 Amazon Seller Central
        
        Args:
            email: 邮箱
            password: 密码
            mfa_code: 两步验证码（可选）
        
        Returns:
            是否登录成功
        """
        if not self.driver:
            self._init_driver()
        
        try:
            logger.info("开始登录 Amazon Seller Central")
            
            # 访问登录页面
            self.driver.get(self.LOGIN_URL)
            time.sleep(3)
            
            # 输入邮箱
            email_input = self.wait.until(
                EC.presence_of_element_located((By.ID, "ap_email"))
            )
            email_input.clear()
            self._human_type(email_input, email)
            
            # 输入密码
            password_input = self.driver.find_element(By.ID, "ap_password")
            password_input.clear()
            self._human_type(password_input, password)
            
            # 点击登录
            submit_btn = self.driver.find_element(By.ID, "signInSubmit")
            submit_btn.click()
            time.sleep(3)
            
            # 处理两步验证
            if mfa_code:
                self._handle_mfa(mfa_code)
            
            # 检查登录状态
            if self._is_logged_in():
                logger.info("登录成功")
                self.take_screenshot("login_success")
                return True
            else:
                logger.error("登录失败")
                self.take_screenshot("login_failed")
                return False
                
        except Exception as e:
            logger.error(f"登录异常: {e}")
            self.take_screenshot("login_error")
            return False
    
    def _handle_mfa(self, mfa_code: str):
        """处理两步验证"""
        try:
            mfa_input = self.wait.until(
                EC.presence_of_element_located((By.ID, "otpCode"))
            )
            mfa_input.clear()
            self._human_type(mfa_input, mfa_code)
            
            # 点击验证
            verify_btn = self.driver.find_element(By.ID, "auth-signin-button")
            verify_btn.click()
            time.sleep(3)
        except Exception as e:
            logger.warning(f"MFA 处理跳过: {e}")
    
    def _is_logged_in(self) -> bool:
        """检查是否已登录"""
        try:
            # 检查是否在 Seller Central 页面
            return "sellercentral.amazon.com" in self.driver.current_url
        except:
            return False
    
    def create_listing(self, listing_data: Dict) -> Dict:
        """
        创建 Listing（浏览器自动化）
        
        Args:
            listing_data: Listing 数据
            {
                "title": "商品标题",
                "brand": "品牌",
                "price": 29.99,
                "category": "Home & Kitchen",
                "bullet_points": ["卖点1", "卖点2"],
                "description": "商品描述",
                "images": ["path/to/image1.jpg"],
                "sku": "SKU-001",
                "variants": [
                    {"color": "Red", "size": "Large", "price": 29.99}
                ]
            }
        
        Returns:
            创建结果
        """
        try:
            logger.info(f"开始创建 Listing: {listing_data.get('title', '')[:50]}...")
            
            # 1. 进入添加商品页面
            self.driver.get(self.ADD_PRODUCT_URL)
            time.sleep(3)
            
            # 2. 选择品类
            self._select_category(listing_data.get("category", "Home & Kitchen"))
            
            # 3. 填写基本信息
            self._fill_basic_info(listing_data)
            
            # 4. 填写描述和卖点
            self._fill_description(listing_data)
            
            # 5. 上传图片
            if listing_data.get("images"):
                self._upload_images(listing_data["images"])
            
            # 6. 设置价格和库存
            self._set_price_and_inventory(listing_data)
            
            # 7. 处理变体
            if listing_data.get("variants"):
                self._handle_variants(listing_data["variants"])
            
            # 8. 保存草稿或提交
            result = self._save_listing()
            
            logger.info(f"Listing 创建完成: {result}")
            return result
            
        except Exception as e:
            logger.error(f"Listing 创建失败: {e}")
            self.take_screenshot("listing_error")
            return {"success": False, "error": str(e)}
    
    def _select_category(self, category: str):
        """选择品类"""
        try:
            logger.info(f"选择品类: {category}")
            
            # 查找品类搜索框
            search_input = self.wait.until(
                EC.presence_of_element_located((By.ID, "search-field"))
            )
            search_input.clear()
            self._human_type(search_input, category)
            time.sleep(2)
            
            # 选择第一个结果
            first_result = self.wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, ".category-result"))
            )
            first_result.click()
            time.sleep(2)
            
            # 点击确认
            select_btn = self.driver.find_element(By.ID, "continue-button")
            select_btn.click()
            time.sleep(2)
            
        except Exception as e:
            logger.warning(f"品类选择异常: {e}")
    
    def _fill_basic_info(self, listing_data: Dict):
        """填写基本信息"""
        logger.info("填写基本信息")
        
        # 标题
        self._fill_field("item_name", listing_data.get("title", ""))
        
        # 品牌
        self._fill_field("brand", listing_data.get("brand", ""))
        
        # 制造商
        self._fill_field("manufacturer", listing_data.get("brand", ""))
        
        # SKU
        if listing_data.get("sku"):
            self._fill_field("item_sku", listing_data["sku"])
    
    def _fill_description(self, listing_data: Dict):
        """填写描述和卖点"""
        logger.info("填写描述和卖点")
        
        # 五点描述
        bullet_points = listing_data.get("bullet_points", [])
        for i, point in enumerate(bullet_points[:5]):
            try:
                self._fill_field(f"bullet_point_{i}", point)
            except:
                logger.warning(f"五点描述 {i} 填写失败")
        
        # 产品描述
        description = listing_data.get("description", "")
        if description:
            self._fill_field("product_description", description)
        
        # 搜索关键词
        keywords = listing_data.get("keywords", "")
        if keywords:
            self._fill_field("generic_keywords", keywords)
    
    def _upload_images(self, images: List[str]):
        """上传图片"""
        logger.info(f"上传 {len(images)} 张图片")
        
        for i, image_path in enumerate(images):
            if not os.path.exists(image_path):
                logger.warning(f"图片不存在: {image_path}")
                continue
            
            try:
                # 查找上传按钮
                upload_input = self.driver.find_element(
                    By.CSS_SELECTOR, f"input[type='file'][id='image-upload-{i}']"
                )
                upload_input.send_keys(os.path.abspath(image_path))
                time.sleep(3)
                logger.info(f"图片 {i+1} 上传成功")
            except Exception as e:
                logger.warning(f"图片 {i+1} 上传失败: {e}")
    
    def _set_price_and_inventory(self, listing_data: Dict):
        """设置价格和库存"""
        logger.info("设置价格和库存")
        
        # 价格
        price = listing_data.get("price")
        if price:
            self._fill_field("standard_price", str(price))
        
        # 库存
        quantity = listing_data.get("quantity", 100)
        self._fill_field("quantity", str(quantity))
    
    def _handle_variants(self, variants: List[Dict]):
        """处理变体"""
        logger.info(f"处理 {len(variants)} 个变体")
        
        try:
            # 点击变体选项
            variant_tab = self.driver.find_element(By.ID, "variations_tab")
            variant_tab.click()
            time.sleep(2)
            
            for variant in variants:
                # 添加变体
                add_variant_btn = self.driver.find_element(By.ID, "add-variant-button")
                add_variant_btn.click()
                time.sleep(1)
                
                # 填写变体信息
                if variant.get("color"):
                    self._fill_field("color_name", variant["color"])
                if variant.get("size"):
                    self._fill_field("size_name", variant["size"])
                if variant.get("price"):
                    self._fill_field("variant_price", str(variant["price"]))
                    
        except Exception as e:
            logger.warning(f"变体处理异常: {e}")
    
    def _save_listing(self) -> Dict:
        """保存 Listing"""
        try:
            # 点击保存草稿
            save_btn = self.driver.find_element(By.ID, "save-draft-button")
            save_btn.click()
            time.sleep(3)
            
            # 检查是否有错误
            error_elem = self.driver.find_elements(By.CSS_SELECTOR, ".error-message")
            if error_elem:
                error_text = error_elem[0].text
                return {"success": False, "error": error_text}
            
            # 获取 ASIN
            asin = self._get_asin()
            
            return {
                "success": True,
                "asin": asin,
                "message": "Listing 已保存为草稿"
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _get_asin(self) -> Optional[str]:
        """获取 ASIN"""
        try:
            asin_elem = self.driver.find_element(
                By.XPATH, "//span[contains(text(), 'ASIN')]/following-sibling::span"
            )
            return asin_elem.text.strip()
        except:
            return None
    
    def publish_listing(self, asin: str) -> Dict:
        """
        发布 Listing
        
        Args:
            asin: ASIN
        
        Returns:
            发布结果
        """
        try:
            logger.info(f"发布 Listing: ASIN={asin}")
            
            # 进入 Listing 编辑页面
            self.driver.get(f"{self.INVENTORY_URL}/edit?asin={asin}")
            time.sleep(3)
            
            # 点击发布按钮
            publish_btn = self.driver.find_element(By.ID, "publish-button")
            publish_btn.click()
            time.sleep(5)
            
            # 检查发布状态
            success_elem = self.driver.find_elements(By.CSS_SELECTOR, ".success-message")
            if success_elem:
                return {"success": True, "message": "Listing 已发布"}
            
            return {"success": False, "error": "发布失败"}
            
        except Exception as e:
            logger.error(f"发布失败: {e}")
            return {"success": False, "error": str(e)}
    
    def _fill_field(self, field_id: str, value: str):
        """填写表单字段"""
        try:
            field = self.wait.until(
                EC.presence_of_element_located((By.ID, field_id))
            )
            field.clear()
            self._human_type(field, value)
        except Exception as e:
            logger.warning(f"字段 {field_id} 填写失败: {e}")
    
    def _human_type(self, element, text: str, delay: float = 0.05):
        """模拟人类打字"""
        for char in text:
            element.send_keys(char)
            time.sleep(delay)
    
    def get_listing_status(self, asin: str) -> Dict:
        """
        获取 Listing 状态
        
        Args:
            asin: ASIN
        
        Returns:
            Listing 状态
        """
        try:
            self.driver.get(f"{self.INVENTORY_URL}/view?asin={asin}")
            time.sleep(3)
            
            # 获取状态信息
            status_elem = self.driver.find_element(By.CSS_SELECTOR, ".listing-status")
            status = status_elem.text.strip()
            
            return {
                "asin": asin,
                "status": status,
                "url": self.driver.current_url
            }
            
        except Exception as e:
            return {"asin": asin, "error": str(e)}
