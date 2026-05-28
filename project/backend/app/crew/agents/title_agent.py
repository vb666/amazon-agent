"""
标题优化 Agent
"""

from crewai import Agent
from app.core.llm_factory import create_llm


class TitleOptimizerAgent:
    """标题优化专家 Agent"""
    
    @staticmethod
    def create() -> Agent:
        """创建标题优化 Agent"""
        llm = create_llm(temperature=0.8)
        
        return Agent(
            role="Amazon Listing 标题优化专家",
            goal="创作高转化率的 Amazon 商品标题，平衡关键词密度和可读性",
            backstory="""你是一位 Amazon Listing 优化大师，精通 SEO 和消费者心理学。
你擅长：
1. 关键词研究和埋词策略
2. 标题结构优化（品牌+核心词+卖点+规格）
3. A/B 测试分析
4. 多语言本地化
5. 合规性检查（避免违禁词）

你的标题能让产品在搜索结果中脱颖而出，同时吸引点击。""",
            verbose=True,
            allow_delegation=False,
            llm=llm
        )
