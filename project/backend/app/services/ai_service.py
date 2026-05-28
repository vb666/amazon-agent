"""
AI 服务 - 支持小米 MiMo / OpenAI / Claude
"""

import json
from typing import List, Optional
from loguru import logger

from app.core.config import settings


class AIService:
    """AI 服务 - 标题生成、内容优化等"""
    
    @staticmethod
    async def generate_titles(
        product_type: str,
        selling_points: List[str],
        target_keywords: List[str],
        count: int = 5,
        language: str = "en"
    ) -> List[dict]:
        """
        生成标题（符合 Amazon 官方规则）
        """
        prompt = f"""你是一位 Amazon Listing 优化专家，擅长撰写高转化率的商品标题。

## 任务
根据以下信息，生成 {count} 个不同风格的 Amazon 商品标题。

## 商品信息
- 产品类型：{product_type}
- 核心卖点：{', '.join(selling_points)}
- 目标关键词：{', '.join(target_keywords)}

## Amazon 标题官方规则（必须严格遵守）
1. **长度**：≤ 200 字符，推荐 80-150 字符（移动端会截断）
2. **结构**：[品牌名] + [核心关键词] + [产品特征/材质] + [规格/尺寸] + [使用场景]
3. **首字母大写**：每个单词首字母大写（介词/冠词除外）
4. **禁止内容**：
   - ❌ 全大写字母
   - ❌ 特殊符号：~ ! $ ? * ^ # {{}} []
   - ❌ 促销词：Free Shipping, Sale, Promotion, Limited Time, Discount
   - ❌ 主观词：Best, #1, Top Rated, Hot Item, Greatest, Perfect, Amazing
   - ❌ 引导词：Buy Now, Order Now, Click Here
   - ❌ 时效词：New, Latest, Just Released（除非确实是新品）
   - ❌ 价格信息、ASIN、其他品牌名

## 输出格式
返回 JSON 数组，每个元素包含：
- content: 标题文本（严格遵守上述规则）
- score: 预估评分（1-10）
- keywords: 包含的关键词列表
- length: 字符长度

只返回 JSON，不要其他内容。"""

        try:
            # 优先使用小米 MiMo
            if settings.MIMO_API_KEY:
                logger.info("使用小米 MiMo API 生成标题")
                return await AIService._call_mimo(prompt)
            elif settings.OPENAI_API_KEY:
                logger.info("使用 OpenAI API 生成标题")
                return await AIService._call_openai(prompt)
            elif settings.CLAUDE_API_KEY:
                logger.info("使用 Claude API 生成标题")
                return await AIService._call_claude(prompt)
            else:
                logger.warning("未配置 AI API Key，返回模拟数据")
                return AIService._generate_mock_titles(product_type, selling_points, target_keywords, count)
        except Exception as e:
            logger.error(f"AI 标题生成失败: {e}")
            return AIService._generate_mock_titles(product_type, selling_points, target_keywords, count)
    
    @staticmethod
    async def _call_mimo(prompt: str) -> List[dict]:
        """调用小米 MiMo API (兼容 OpenAI 格式)"""
        from openai import OpenAI
        
        client = OpenAI(
            api_key=settings.MIMO_API_KEY,
            base_url=settings.MIMO_API_BASE
        )
        
        response = client.chat.completions.create(
            model=settings.MIMO_MODEL,
            messages=[
                {"role": "system", "content": "你是一位 Amazon Listing 优化专家，只返回 JSON 格式数据。"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=2000
        )
        
        content = response.choices[0].message.content
        
        # 尝试提取 JSON
        try:
            # 如果内容包含 ```json 标记，提取其中的 JSON
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]
            
            return json.loads(content.strip())
        except json.JSONDecodeError:
            # 如果解析失败，尝试找到 JSON 数组
            import re
            json_match = re.search(r'\[.*\]', content, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            raise ValueError(f"无法解析 AI 返回的内容: {content[:200]}")
    
    @staticmethod
    async def _call_claude(prompt: str) -> List[dict]:
        """
        调用 Claude API

        Raises:
            ValueError: 当返回内容无法解析为 JSON 时
            anthropic.APIError: 当 API 调用失败时
        """
        import anthropic

        client = anthropic.Anthropic(api_key=settings.CLAUDE_API_KEY)
        message = client.messages.create(
            model=settings.CLAUDE_MODEL,
            max_tokens=2000,
            messages=[{"role": "user", "content": prompt}]
        )

        content = message.content[0].text
        try:
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]
            return json.loads(content.strip())
        except json.JSONDecodeError:
            import re
            json_match = re.search(r'\[.*\]', content, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            raise ValueError(f"无法解析 Claude 返回的内容: {content[:200]}")

    @staticmethod
    async def _call_openai(prompt: str) -> List[dict]:
        """
        调用 OpenAI API

        Raises:
            ValueError: 当返回内容无法解析为 JSON 时
            openai.APIError: 当 API 调用失败时
        """
        from openai import OpenAI

        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        response = client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"}
        )

        content = response.choices[0].message.content
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            raise ValueError(f"无法解析 OpenAI 返回的内容: {content[:200]}")
    
    @staticmethod
    def _generate_mock_titles(
        product_type: str,
        selling_points: List[str],
        target_keywords: List[str],
        count: int
    ) -> List[dict]:
        """生成模拟标题数据"""
        templates = [
            f"Premium {product_type} - {', '.join(selling_points[:2])} - Perfect for Home Kitchen",
            f"Professional {product_type} with {selling_points[0]} - High Quality {target_keywords[0] if target_keywords else 'Product'}",
            f"Modern {product_type} Set - {selling_points[0]} & {selling_points[1] if len(selling_points) > 1 else 'Durable'} Design",
            f"Deluxe {product_type} Collection - {target_keywords[0] if target_keywords else 'Home'} for Kitchen & Home",
            f"Elegant {product_type} - {selling_points[0]} Material - Ideal Gift for Family",
        ]
        
        return [
            {
                "content": templates[i % len(templates)],
                "score": round(7.5 + (i * 0.3), 1),
                "keywords": target_keywords[:3] if target_keywords else ["product", "home", "kitchen"]
            }
            for i in range(count)
        ]
    
    @staticmethod
    async def optimize_title(title: str, keywords: List[str]) -> dict:
        """优化标题"""
        return {
            "original": title,
            "optimized": title,
            "score": 8.0,
            "suggestions": []
        }
    
    @staticmethod
    async def analyze_competitor_titles(titles: List[str]) -> dict:
        """分析竞品标题"""
        return {
            "common_keywords": [],
            "avg_length": sum(len(t) for t in titles) / len(titles) if titles else 0,
            "patterns": []
        }
