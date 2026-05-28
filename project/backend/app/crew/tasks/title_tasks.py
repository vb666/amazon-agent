"""
标题优化 Task
"""

from crewai import Task
from app.crew.agents.title_agent import TitleOptimizerAgent
from app.crew.tools.custom_tools import analyze_keyword_volume, check_compliance


class TitleOptimizationTasks:
    """标题优化任务"""
    
    @staticmethod
    def generate_titles(product_info: str, keywords: str, count: int = 5) -> Task:
        """生成标题任务"""
        return Task(
            description=f"""
为以下产品生成 {count} 个优化的 Amazon 标题：

产品信息: {product_info}
目标关键词: {keywords}

要求：
1. 标题长度 150-200 字符
2. 核心关键词前置
3. 包含品牌、核心卖点、规格
4. 符合 Amazon 标题规范
5. 避免违禁词

输出格式（JSON数组）：
[
  {{"content": "标题内容", "score": 8.5, "keywords": ["关键词1", "关键词2"]}},
  ...
]
            """,
            expected_output="5 个优化标题，每个包含评分和包含的关键词",
            agent=TitleOptimizerAgent.create(),
            tools=[analyze_keyword_volume, check_compliance]
        )
    
    @staticmethod
    def optimize_existing_title(title: str, target_keywords: str) -> Task:
        """优化现有标题任务"""
        return Task(
            description=f"""
优化以下 Amazon 标题：

原标题: {title}
目标关键词: {target_keywords}

优化方向：
1. 提升关键词密度
2. 改善可读性
3. 增加转化吸引力
4. 确保合规性

输出格式：
- 优化后标题
- 修改说明
- 预估评分提升
            """,
            expected_output="优化后的标题，附带修改说明和评分",
            agent=TitleOptimizerAgent.create(),
            tools=[check_compliance]
        )
