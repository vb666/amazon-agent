"""
选品调研 Task
"""

from crewai import Task
from app.crew.agents.product_agent import ProductResearchAgent
from app.crew.tools.custom_tools import (
    search_amazon_competitors,
    analyze_keyword_volume,
    get_supplier_info
)


class ProductResearchTasks:
    """选品调研任务"""
    
    @staticmethod
    def analyze_market(category: str, keywords: str) -> Task:
        """市场分析任务"""
        return Task(
            description=f"""
分析 {category} 品类的市场机会：

1. 使用搜索工具获取竞品数据
2. 分析关键词搜索量和竞争度
3. 评估市场容量和增长趋势
4. 识别差异化机会

目标关键词: {keywords}

输出格式：
- 市场概况
- 竞品分析
- 机会点
- 风险提示
            """,
            expected_output="详细的市场分析报告，包含数据支撑和可操作建议",
            agent=ProductResearchAgent.create(),
            tools=[search_amazon_competitors, analyze_keyword_volume]
        )
    
    @staticmethod
    def evaluate_product(product_type: str) -> Task:
        """产品评估任务"""
        return Task(
            description=f"""
评估 {product_type} 的选品潜力：

1. 获取供应商信息和成本
2. 计算利润率和 ROI
3. 评估竞争难度
4. 给出选品建议

输出格式：
- 成本分析
- 利润预估
- 竞争评估
- 最终建议（推荐/观望/放弃）
            """,
            expected_output="产品评估报告，包含明确的选品建议",
            agent=ProductResearchAgent.create(),
            tools=[get_supplier_info, search_amazon_competitors]
        )
