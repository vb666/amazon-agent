"""
选品调研 Agent
"""

from crewai import Agent
from app.core.llm_factory import create_llm


class ProductResearchAgent:
    """选品调研专家 Agent"""
    
    @staticmethod
    def create() -> Agent:
        """创建选品调研 Agent"""
        llm = create_llm(temperature=0.7)
        
        return Agent(
            role="Amazon 选品调研专家",
            goal="分析市场趋势、竞品数据和供应商信息，为家居厨房品类找到最具潜力的选品机会",
            backstory="""你是一位经验丰富的 Amazon 选品专家，专注于家居厨房品类。
你擅长：
1. 分析 BSR 排名和销量趋势
2. 评估市场容量和竞争程度
3. 识别差异化机会
4. 计算利润率和 ROI
5. 筛选优质供应商

你的目标是帮助卖家找到高利润、低竞争的蓝海产品。""",
            verbose=True,
            allow_delegation=False,
            llm=llm
        )
