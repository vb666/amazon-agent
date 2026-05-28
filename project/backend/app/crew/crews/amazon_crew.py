"""
Amazon 运营 Crew - 多 Agent 协作编排
"""

from crewai import Crew, Process

from app.crew.agents.product_agent import ProductResearchAgent
from app.crew.agents.title_agent import TitleOptimizerAgent
from app.crew.agents.image_agent import ImageGeneratorAgent
from app.crew.agents.listing_agent import ListingPublisherAgent

from app.crew.tasks.product_tasks import ProductResearchTasks
from app.crew.tasks.title_tasks import TitleOptimizationTasks
from app.crew.tasks.image_tasks import ImageGenerationTasks
from app.crew.tasks.listing_tasks import ListingPublishTasks


class AmazonOperationsCrew:
    """Amazon 运营 Crew - 编排多个 Agent 协作完成选品到上架全流程"""
    
    def __init__(self):
        # 初始化 Agents
        self.product_agent = ProductResearchAgent.create()
        self.title_agent = TitleOptimizerAgent.create()
        self.image_agent = ImageGeneratorAgent.create()
        self.listing_agent = ListingPublisherAgent.create()
    
    def run_product_research(self, category: str, keywords: str) -> str:
        """
        执行选品调研流程
        
        Args:
            category: 品类
            keywords: 关键词
        
        Returns:
            调研结果
        """
        # 创建任务
        tasks = ProductResearchTasks()
        
        market_task = tasks.analyze_market(category, keywords)
        product_task = tasks.evaluate_product(category)
        
        # 创建 Crew
        crew = Crew(
            agents=[self.product_agent],
            tasks=[market_task, product_task],
            process=Process.sequential,
            verbose=True
        )
        
        # 执行
        result = crew.kickoff()
        return result
    
    def run_title_optimization(self, product_info: str, keywords: str) -> str:
        """
        执行标题优化流程
        
        Args:
            product_info: 产品信息
            keywords: 目标关键词
        
        Returns:
            优化结果
        """
        tasks = TitleOptimizationTasks()
        
        generate_task = tasks.generate_titles(product_info, keywords)
        
        crew = Crew(
            agents=[self.title_agent],
            tasks=[generate_task],
            process=Process.sequential,
            verbose=True
        )
        
        result = crew.kickoff()
        return result
    
    def run_image_design(self, product_info: str, selling_points: list) -> str:
        """
        执行图片设计流程
        
        Args:
            product_info: 产品信息
            selling_points: 核心卖点
        
        Returns:
            设计方案
        """
        tasks = ImageGenerationTasks()
        
        main_image_task = tasks.design_main_image(product_info)
        info_graphic_task = tasks.design_info_graphics(product_info, selling_points)
        
        crew = Crew(
            agents=[self.image_agent],
            tasks=[main_image_task, info_graphic_task],
            process=Process.sequential,
            verbose=True
        )
        
        result = crew.kickoff()
        return result
    
    def run_full_listing_process(
        self,
        category: str,
        keywords: str,
        product_info: str,
        selling_points: list
    ) -> dict:
        """
        执行完整的选品到上架流程
        
        Args:
            category: 品类
            keywords: 关键词
            product_info: 产品信息
            selling_points: 核心卖点
        
        Returns:
            完整流程结果
        """
        # 1. 选品调研
        research_result = self.run_product_research(category, keywords)
        
        # 2. 标题优化
        title_result = self.run_title_optimization(product_info, keywords)
        
        # 3. 图片设计
        image_result = self.run_image_design(product_info, selling_points)
        
        # 4. 上架准备
        listing_tasks = ListingPublishTasks()
        prepare_task = listing_tasks.prepare_listing(
            product_info, title_result, image_result
        )
        
        crew = Crew(
            agents=[self.listing_agent],
            tasks=[prepare_task],
            process=Process.sequential,
            verbose=True
        )
        
        listing_result = crew.kickoff()
        
        return {
            "research": research_result,
            "titles": title_result,
            "images": image_result,
            "listing": listing_result
        }
    
    def run_parallel_tasks(self, tasks_config: list) -> list:
        """
        并行执行多个独立任务
        
        Args:
            tasks_config: 任务配置列表
        
        Returns:
            任务结果列表
        """
        # TODO: 实现并行任务执行
        results = []
        for config in tasks_config:
            if config["type"] == "research":
                result = self.run_product_research(
                    config["category"],
                    config["keywords"]
                )
            elif config["type"] == "title":
                result = self.run_title_optimization(
                    config["product_info"],
                    config["keywords"]
                )
            elif config["type"] == "image":
                result = self.run_image_design(
                    config["product_info"],
                    config["selling_points"]
                )
            else:
                result = "Unknown task type"
            
            results.append(result)
        
        return results
