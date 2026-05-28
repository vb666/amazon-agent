"""
图片生成 Task
"""

from crewai import Task
from app.crew.agents.image_agent import ImageGeneratorAgent


class ImageGenerationTasks:
    """图片生成任务"""
    
    @staticmethod
    def design_main_image(product_info: str) -> Task:
        """设计主图任务"""
        return Task(
            description=f"""
为以下产品设计 Amazon 主图方案：

产品信息: {product_info}

设计要求：
1. 纯白背景 (#FFFFFF)
2. 产品占画面 85% 以上
3. 高清、专业感
4. 符合 Amazon 主图规范

输出格式：
- 设计方案描述
- 构图建议
- 色彩搭配
- 注意事项
            """,
            expected_output="详细的主图设计方案",
            agent=ImageGeneratorAgent.create()
        )
    
    @staticmethod
    def design_info_graphics(product_info: str, selling_points: list) -> Task:
        """设计信息图任务"""
        return Task(
            description=f"""
为以下产品设计卖点信息图：

产品信息: {product_info}
核心卖点: {', '.join(selling_points)}

设计要求：
1. 突出 3-5 个核心卖点
2. 使用图标和文字结合
3. 视觉层次清晰
4. 配色与品牌一致

输出格式：
- 信息图布局方案
- 每个卖点的呈现方式
- 配色建议
- 字体建议
            """,
            expected_output="信息图设计方案，包含布局和视觉规范",
            agent=ImageGeneratorAgent.create()
        )
