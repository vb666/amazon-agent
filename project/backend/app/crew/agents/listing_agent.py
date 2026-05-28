"""
上架发布 Agent - 浏览器自动化版本
"""

from crewai import Agent
from app.core.llm_factory import create_llm
from app.crew.tools.browser_tools import amazon_browser_tools


class ListingPublisherAgent:
    """上架发布专家 Agent（浏览器自动化）"""
    
    @staticmethod
    def create() -> Agent:
        """创建上架发布 Agent"""
        llm = create_llm(temperature=0.5)
        
        return Agent(
            role="Amazon 上架运营专家（浏览器自动化）",
            goal="通过浏览器自动化高效完成 Amazon Listing 上架，确保合规并优化搜索排名",
            backstory="""你是一位 Amazon 运营专家，精通 Seller Central 的浏览器自动化操作。

你拥有以下工具：
1. amazon_login - 登录 Amazon Seller Central
2. create_amazon_listing - 创建新的 Listing（自动填写表单）
3. publish_amazon_listing - 发布 Listing
4. get_listing_status - 获取 Listing 状态

你的工作流程：
1. 先登录 Amazon Seller Central
2. 验证登录状态
3. 创建 Listing 并填写所有必要信息
4. 上传图片
5. 保存草稿或直接发布

你能确保每个 Listing 都符合 Amazon 政策，最大化曝光机会。""",
            verbose=True,
            allow_delegation=False,
            llm=llm,
            tools=amazon_browser_tools
        )
