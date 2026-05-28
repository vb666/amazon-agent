"""
LLM 工厂函数 - 支持小米 MiMo / OpenAI / Claude
"""

from langchain_openai import ChatOpenAI
from app.core.config import settings


def create_llm(temperature: float = 0.7) -> ChatOpenAI:
    """
    创建 LLM 实例
    
    优先级: MiMo > OpenAI > Claude
    """
    # 优先使用小米 MiMo
    if settings.MIMO_API_KEY:
        return ChatOpenAI(
            model=settings.MIMO_MODEL,
            api_key=settings.MIMO_API_KEY,
            base_url=settings.MIMO_API_BASE,
            temperature=temperature
        )
    
    # 备用 OpenAI
    if settings.OPENAI_API_KEY:
        return ChatOpenAI(
            model=settings.OPENAI_MODEL,
            api_key=settings.OPENAI_API_KEY,
            temperature=temperature
        )
    
    # 备用 Claude (通过 OpenAI 兼容接口)
    if settings.CLAUDE_API_KEY:
        return ChatOpenAI(
            model=settings.CLAUDE_MODEL,
            api_key=settings.CLAUDE_API_KEY,
            base_url="https://api.anthropic.com/v1",
            temperature=temperature
        )
    
    raise ValueError("未配置 AI API Key，请在 .env 文件中配置 MIMO_API_KEY")


def get_ai_provider() -> str:
    """获取当前使用的 AI 提供商"""
    if settings.MIMO_API_KEY:
        return "mimo"
    elif settings.OPENAI_API_KEY:
        return "openai"
    elif settings.CLAUDE_API_KEY:
        return "claude"
    return "none"
