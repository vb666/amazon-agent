"""
上架发布 Task
"""

from crewai import Task
from app.crew.agents.listing_agent import ListingPublisherAgent


class ListingPublishTasks:
    """上架发布任务"""
    
    @staticmethod
    def prepare_listing(product_data: str, title: str, images: str) -> Task:
        """准备上架任务"""
        return Task(
            description=f"""
准备 Amazon Listing 上架：

产品数据: {product_data}
标题: {title}
图片: {images}

任务：
1. 验证所有必填字段
2. 检查图片是否符合规范
3. 确认品类选择正确
4. 设置合理的定价
5. 准备变体信息（如有）

输出格式：
- 上架清单
- 待确认事项
- 风险提示
            """,
            expected_output="完整的上架准备清单",
            agent=ListingPublisherAgent.create()
        )
    
    @staticmethod
    def check_listing_health(asin: str) -> Task:
        """Listing 健康检查任务"""
        return Task(
            description=f"""
检查 ASIN {asin} 的 Listing 健康状态：

检查项目：
1. 标题是否被亚马逊修改
2. 图片是否正常显示
3. 是否有合规警告
4. BSR 排名变化
5. 评价情况

输出格式：
- 健康评分 (0-100)
- 问题列表
- 优化建议
            """,
            expected_output="Listing 健康报告",
            agent=ListingPublisherAgent.create()
        )
