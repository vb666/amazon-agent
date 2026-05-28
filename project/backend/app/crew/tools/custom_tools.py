"""
CrewAI 自定义工具 - 接入真实数据源
"""

import json
import time
from typing import Optional
from crewai.tools import tool
from loguru import logger


@tool("search_amazon_competitors")
def search_amazon_competitors(category: str, keywords: str) -> str:
    """
    从 Amazon 搜索并分析竞品数据（真实爬取，Playwright + 代理）

    Args:
        category: 品类名称
        keywords: 搜索关键词

    Returns:
        竞品分析结果（标题、价格、评分、BSR、评价数）
    """
    try:
        from utils.crawlers.amazon_playwright import search_amazon_products_sync

        competitors = search_amazon_products_sync(keywords, max_results=5)

        if not competitors:
            return f"未找到关键词 '{keywords}' 的竞品数据，请尝试其他关键词。"

        # 格式化结果
        result = f"竞品分析结果 - 关键词: {keywords}\n\nTop {len(competitors)} 竞品:\n"
        for i, c in enumerate(competitors):
            result += f"\n{i+1}. {c.get('title', 'N/A')[:80]}\n"
            result += f"   价格: ${c.get('price', 0)}, 评分: {c.get('rating', 0)}, "
            result += f"评价数: {c.get('review_count', 0)}\n"

        # 市场分析
        prices = [c.get('price', 0) for c in competitors if c.get('price', 0) > 0]
        ratings = [c.get('rating', 0) for c in competitors if c.get('rating', 0) > 0]
        if prices:
            result += f"\n市场分析:\n"
            result += f"- 平均价格: ${sum(prices)/len(prices):.2f}\n"
            result += f"- 价格范围: ${min(prices):.2f} - ${max(prices):.2f}\n"
            if ratings:
                result += f"- 平均评分: {sum(ratings)/len(ratings):.1f}\n"
            result += f"- 竞品数量: {len(competitors)}\n"

        return result

    except Exception as e:
        logger.error(f"Amazon crawl failed: {e}")
        return f"Amazon 数据采集失败: {str(e)}。请检查网络连接或稍后重试。"


@tool("analyze_keyword_volume")
def analyze_keyword_volume(keywords: str) -> str:
    """
    分析关键词搜索量和竞争度（基于 AI 分析）

    Args:
        keywords: 关键词列表（逗号分隔）

    Returns:
        关键词分析结果（搜索量、竞争度、建议）
    """
    try:
        from app.core.llm_factory import create_llm

        llm = create_llm(temperature=0.3)

        prompt = f"""你是 Amazon SEO 专家。请分析以下关键词的搜索量和竞争度。

关键词: {keywords}

对每个关键词，提供：
1. 预估月搜索量（基于你的知识）
2. 竞争度（low/medium/high）
3. 建议（是否值得使用）

返回 JSON 格式：
{{
    "keywords": [
        {{
            "keyword": "关键词",
            "search_volume": "预估搜索量",
            "competition": "low/medium/high",
            "suggestion": "使用建议"
        }}
    ],
    "overall_suggestion": "整体建议"
}}"""

        response = llm.invoke(prompt)
        content = response.content

        # 提取 JSON
        if "```" in content:
            import re
            match = re.search(r'```(?:json)?\s*([\s\S]*?)```', content)
            if match:
                content = match.group(1).strip()

        data = json.loads(content)

        result = f"关键词分析结果:\n\n"
        for kw in data.get("keywords", []):
            result += f"- {kw['keyword']}: 搜索量 {kw['search_volume']}, 竞争度 {kw['competition']}\n"
            result += f"  建议: {kw['suggestion']}\n\n"

        result += f"整体建议: {data.get('overall_suggestion', '')}"

        return result

    except Exception as e:
        logger.error(f"Keyword analysis failed: {e}")
        # 回退到基础分析
        keyword_list = [k.strip() for k in keywords.split(",")]
        result = "关键词分析（基础模式）:\n\n"
        for kw in keyword_list:
            result += f"- {kw}: 建议在标题前80字符中使用\n"
        result += "\n建议: 优先使用长尾关键词，转化率更高"
        return result


@tool("get_supplier_info")
def get_supplier_info(product_type: str) -> str:
    """
    从 1688 搜索供应商信息（真实爬取）

    Args:
        product_type: 产品类型/关键词

    Returns:
        供应商列表（价格、起订量、所在地）
    """
    try:
        from utils.crawlers.alibaba_crawler import AlibabaCrawler
        import urllib.parse

        crawler = AlibabaCrawler(headless=True)

        # 构造 1688 搜索 URL
        search_url = f"https://s.1688.com/selloffer/offer_search.htm?keywords={urllib.parse.quote(product_type)}"
        product = crawler.crawl_product(search_url)
        crawler.close()

        if "error" in product:
            return f"1688 搜索失败: {product['error']}"

        result = f"供应商信息 - {product_type}\n\n"
        result += f"商品: {product.get('title', 'N/A')}\n"
        result += f"价格: {product.get('price', {}).get('text', 'N/A')}\n"
        result += f"供应商: {product.get('supplier', {}).get('name', 'N/A')}\n"

        if product.get('images'):
            result += f"图片数: {len(product['images'])}\n"

        if product.get('specs'):
            result += f"\n规格参数:\n"
            for k, v in product['specs'].items():
                result += f"  - {k}: {v}\n"

        result += f"\n来源: {search_url}"

        return result

    except Exception as e:
        logger.error(f"1688 crawl failed: {e}")
        return f"1688 数据采集失败: {str(e)}。请检查网络连接或稍后重试。"


@tool("check_compliance")
def check_compliance(title: str) -> str:
    """
    检查 Amazon 标题合规性（使用真实校验器）

    Args:
        title: 标题文本

    Returns:
        合规检查结果（评分、问题列表）
    """
    try:
        from app.validators.listing_validator import listing_validator

        result = listing_validator.validate_title(title)

        output = f"合规检查结果:\n\n"
        output += f"评分: {result.get('score', 0)}/100\n"
        output += f"是否合规: {'是' if result.get('is_valid') else '否'}\n\n"

        issues = result.get('issues', [])
        if issues:
            output += f"发现 {len(issues)} 个问题:\n"
            for issue in issues:
                severity = issue.get('severity', 'INFO')
                message = issue.get('message', '')
                if severity == 'CRITICAL':
                    output += f"  [严重] {message}\n"
                elif severity == 'WARNING':
                    output += f"  [警告] {message}\n"
                else:
                    output += f"  [提示] {message}\n"
        else:
            output += "✅ 标题完全合规，无任何问题。\n"

        return output

    except Exception as e:
        logger.error(f"Compliance check failed: {e}")
        # 回退到基础检查
        warnings = []
        forbidden_words = ["best", "#1", "top rated", "guaranteed", "free shipping"]
        for word in forbidden_words:
            if word.lower() in title.lower():
                warnings.append(f"[严重] 包含违禁词: '{word}'")

        if len(title) > 200:
            warnings.append(f"[严重] 标题过长: {len(title)} 字符 (限制 200)")

        if not warnings:
            return "合规检查结果:\n\n✅ 标题合规，无违规内容"

        return f"合规检查结果:\n\n" + "\n".join(warnings)


@tool("search_web")
def search_web(query: str) -> str:
    """
    搜索网页获取最新信息

    Args:
        query: 搜索查询

    Returns:
        搜索结果摘要
    """
    try:
        from utils.crawlers.amazon_crawler import AmazonCrawler
        import urllib.parse

        # 使用 Amazon 搜索作为信息来源
        crawler = AmazonCrawler(headless=True)
        search_url = f"https://www.amazon.com/s?k={urllib.parse.quote(query)}"
        crawler.driver.get(search_url)
        time.sleep(3)

        from bs4 import BeautifulSoup
        soup = BeautifulSoup(crawler.driver.page_source, "html.parser")

        # 提取搜索结果标题
        results = []
        for item in soup.select('[data-asin]')[:5]:
            title_elem = item.select_one('h2 a span')
            if title_elem:
                results.append(title_elem.text.strip())

        crawler.close()

        if results:
            return f"搜索结果 - '{query}':\n\n" + "\n".join(f"- {r}" for r in results)
        else:
            return f"未找到 '{query}' 的相关结果。"

    except Exception as e:
        logger.error(f"Web search failed: {e}")
        return f"搜索失败: {str(e)}。请检查网络连接。"
