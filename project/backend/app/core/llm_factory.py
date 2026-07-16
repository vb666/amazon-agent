"""Create the configured OpenAI-compatible chat model."""

from langchain_openai import ChatOpenAI

from app.core.config import settings


def create_llm(temperature: float = 0.7) -> ChatOpenAI:
    """Create an LLM using the configured provider priority."""
    if settings.DEEPSEEK_API_KEY:
        return ChatOpenAI(
            model=settings.DEEPSEEK_MODEL,
            api_key=settings.DEEPSEEK_API_KEY,
            base_url=settings.DEEPSEEK_API_BASE,
            temperature=temperature,
        )

    if settings.MIMO_API_KEY:
        return ChatOpenAI(
            model=settings.MIMO_MODEL,
            api_key=settings.MIMO_API_KEY,
            base_url=settings.MIMO_API_BASE,
            temperature=temperature,
        )

    if settings.OPENAI_API_KEY:
        return ChatOpenAI(
            model=settings.OPENAI_MODEL,
            api_key=settings.OPENAI_API_KEY,
            temperature=temperature,
        )

    if settings.CLAUDE_API_KEY:
        return ChatOpenAI(
            model=settings.CLAUDE_MODEL,
            api_key=settings.CLAUDE_API_KEY,
            base_url="https://api.anthropic.com/v1",
            temperature=temperature,
        )

    raise ValueError("未配置 AI API Key，请在 .env 中设置 DEEPSEEK_API_KEY")


def get_ai_provider() -> str:
    """Return the provider selected by the current configuration."""
    if settings.DEEPSEEK_API_KEY:
        return "deepseek"
    if settings.MIMO_API_KEY:
        return "mimo"
    if settings.OPENAI_API_KEY:
        return "openai"
    if settings.CLAUDE_API_KEY:
        return "claude"
    return "none"
