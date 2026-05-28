"""
Amazon RPA 自动化
"""

import time
from typing import Optional, Dict, List
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from loguru import logger


class AmazonRPA:
    """Amazon Seller Central RPA 自动化"""
    
    def __init__(self, headless: bool = False):
        self.headless = headless
        self.driver = None
        self.wait = None
    
    def _init_driver(self):
        """初始化浏览器驱动"""
        options = webdriver.ChromeOptions()
        if self.headless:
            options.add_argument("--headless")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
        
        self.driver = webdriver.Chrome(options=options)
        self.driver.implicitly_wait(10)
        self.wait = WebDriverWait(self.driver, 20)
    
    def close(self):
        """关闭浏览器"""
        if self.driver:
            self.driver.quit()
            self.driver = None
    
    def login(self, email: str, password: str) -> bool:
        """
        登录 Amazon Seller Central
        
        Args:
            email: 邮箱
            password: 密码
        
        Returns:
            是否登录成功
        """
        if not self.driver:
            self._init_driver()
        
        try:
            logger.info("开始登录 Amazon Seller Central")
            self.driver.get("https://sellercentral.amazon.com")
            time.sleep(2)
            
            # 输入邮箱
            email_input = self.wait.until(
                EC.presence_of_element_located((By.NAME, "email"))
            )
            email_input.clear()
            email_input.send_keys(email)
            
            # 输入密码
            password_input = self.driver.find_element(By.NAME, "password")
            password_input.clear()
            password_input.send_keys(password)
            
            # 点击登录
            submit_btn = self.driver.find_element(By.ID, "signInSubmit")
            submit_btn.click()
            
            time.sleep(3)
            
            # 检查是否登录成功
            if "sellercentral.amazon.com" in self.driver.current_url:
                logger.info("登录成功")
                return True
            else:
                logger.error("登录失败")
                return False
                
        except Exception as e:
            logger.error(f"登录异常: {e}")
            return False
    
    def create_listing(self, listing_data: Dict) -> Dict:
        """
        创建 Listing
        
        Args:
            listing_data: Listing 数据
        
        Returns:
            创建结果
        """
        try:
            logger.info(f"开始创建 Listing: {listing_data.get('title', '')[:50]}...")
            
            # 进入添加商品页面
            self.driver.get("https://sellercentral.amazon.com/inventory/ref=xx_inv_dnav_xx")
            time.sleep(2)
            
            # 点击"添加商品"
            add_btn = self.wait.until(
                EC.element_to_be_clickable((By.LINK_TEXT, "Add a Product"))
            )
            add_btn.click()
            time.sleep(2)
            
            # 选择品类（简化处理）
            # TODO: 实际品类选择逻辑
            
            # 填写基本信息
            self._fill_basic_info(listing_data)
            
            # 填写变体信息
            if listing_data.get("variants"):
                self._fill_variants(listing_data["variants"])
            
            # 上传图片
            if listing_data.get("images"):
                self._upload_images(listing_data["images"])
            
            # 填写描述
            self._fill_description(listing_data)
            
            # 提交
            save_btn = self.driver.find_element(By.ID, "save-button")
            save_btn.click()
            time.sleep(3)
            
            # 获取 ASIN
            asin = self._get_asin()
            
            logger.info(f"Listing 创建成功: ASIN={asin}")
            return {"success": True, "asin": asin}
            
        except Exception as e:
            logger.error(f"Listing 创建失败: {e}")
            return {"success": False, "error": str(e)}
    
    def _fill_basic_info(self, listing_data: Dict):
        """填写基本信息"""
        # 标题
        title_input = self.driver.find_element(By.ID, "item_name")
        title_input.clear()
        title_input.send_keys(listing_data.get("title", ""))
        
        # 品牌
        brand_input = self.driver.find_element(By.ID, "brand")
        brand_input.clear()
        brand_input.send_keys(listing_data.get("brand", ""))
        
        # 价格
        price_input = self.driver.find_element(By.ID, "standard_price")
        price_input.clear()
        price_input.send_keys(str(listing_data.get("price", "")))
    
    def _fill_variants(self, variants: List[Dict]):
        """填写变体信息"""
        # TODO: 实现变体填写逻辑
        pass
    
    def _upload_images(self, images: List[str]):
        """上传图片"""
        # TODO: 实现图片上传逻辑
        pass
    
    def _fill_description(self, listing_data: Dict):
        """填写描述"""
        # 五点描述
        bullet_points = listing_data.get("bullet_points", [])
        for i, point in enumerate(bullet_points[:5]):
            try:
                bp_input = self.driver.find_element(By.ID, f"bullet_point_{i}")
                bp_input.clear()
                bp_input.send_keys(point)
            except:
                pass
        
        # 产品描述
        desc_input = self.driver.find_element(By.ID, "product_description")
        desc_input.clear()
        desc_input.send_keys(listing_data.get("description", ""))
    
    def _get_asin(self) -> Optional[str]:
        """获取 ASIN"""
        try:
            asin_elem = self.driver.find_element(By.XPATH, "//span[contains(text(), 'ASIN')]/following-sibling::span")
            return asin_elem.text.strip()
        except:
            return None
    
    def upload_images(self, asin: str, images: List[str]) -> bool:
        """
        上传商品图片
        
        Args:
            asin: ASIN
            images: 图片路径列表
        
        Returns:
            是否成功
        """
        try:
            logger.info(f"上传图片: ASIN={asin}")
            
            # 进入图片管理页面
            self.driver.get(f"https://sellercentral.amazon.com/product-image/upload/{asin}")
            time.sleep(2)
            
            for i, image_path in enumerate(images):
                # 上传图片
                upload_input = self.driver.find_element(By.ID, f"image-upload-{i}")
                upload_input.send_keys(image_path)
                time.sleep(2)
            
            logger.info("图片上传完成")
            return True
            
        except Exception as e:
            logger.error(f"图片上传失败: {e}")
            return False
