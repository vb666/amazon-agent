"""
CrewAI 服务 - 集成 CrewAI 到 FastAPI
"""

from typing import Dict, Any
from loguru import logger

from app.core.config import settings


class CrewService:
    """CrewAI 服务"""
    
    def __init__(self):
        self._crew = None
    
    @property
    def crew(self):
        """延迟初始化 Crew"""
        if self._crew is None:
            from app.crew.crews.amazon_crew import AmazonOperationsCrew
            self._crew = AmazonOperationsCrew()
        return self._crew
    
    def _check_api_key(self) -> bool:
        """检查是否配置了 API Key"""
        return bool(settings.DEEPSEEK_API_KEY or settings.MIMO_API_KEY or settings.OPENAI_API_KEY or settings.CLAUDE_API_KEY)
    
    async def research_product(
        self,
        category: str,
        keywords: str
    ) -> Dict[str, Any]:
        """
        执行选品调研
        """
        if not self._check_api_key():
            return {"success": False, "error": "请先配置 AI API Key (OPENAI_API_KEY 或 CLAUDE_API_KEY)"}
        
        try:
            logger.info(f"开始选品调研: category={category}")
            result = self.crew.run_product_research(category, keywords)
            return {"success": True, "result": result}
        except Exception as e:
            logger.error(f"选品调研失败: {e}")
            return {"success": False, "error": str(e)}
    
    async def optimize_titles(
        self,
        product_info: str,
        keywords: str
    ) -> Dict[str, Any]:
        """
        执行标题优化
        """
        if not self._check_api_key():
            return {"success": False, "error": "请先配置 AI API Key"}
        
        try:
            logger.info(f"开始标题优化: product_info={product_info[:50]}...")
            result = self.crew.run_title_optimization(product_info, keywords)
            return {"success": True, "result": result}
        except Exception as e:
            logger.error(f"标题优化失败: {e}")
            return {"success": False, "error": str(e)}
    
    async def design_images(
        self,
        product_info: str,
        selling_points: list
    ) -> Dict[str, Any]:
        """
        执行图片设计
        """
        if not self._check_api_key():
            return {"success": False, "error": "请先配置 AI API Key"}
        
        try:
            logger.info(f"开始图片设计: product_info={product_info[:50]}...")
            result = self.crew.run_image_design(product_info, selling_points)
            return {"success": True, "result": result}
        except Exception as e:
            logger.error(f"图片设计失败: {e}")
            return {"success": False, "error": str(e)}
    
    async def run_full_process(
        self,
        category: str,
        keywords: str,
        product_info: str,
        selling_points: list
    ) -> Dict[str, Any]:
        """
        执行完整的选品到上架流程
        """
        if not self._check_api_key():
            return {"success": False, "error": "请先配置 AI API Key"}
        
        try:
            logger.info(f"开始完整流程: category={category}")
            result = self.crew.run_full_listing_process(
                category, keywords, product_info, selling_points
            )
            return {"success": True, "result": result}
        except Exception as e:
            logger.error(f"完整流程失败: {e}")
            return {"success": False, "error": str(e)}


# 全局服务实例（延迟初始化）
crew_service = CrewService()
