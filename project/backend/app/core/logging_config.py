"""
Structured logging configuration using loguru.
"""

import sys
from loguru import logger
from app.core.config import settings


def setup_logging() -> None:
    """Configure loguru with console and file sinks."""
    logger.remove()

    is_production = settings.APP_ENV == "production"

    # Console handler — colored, human-readable
    logger.add(
        sys.stderr,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level=settings.LOG_LEVEL,
        colorize=True,
        backtrace=not is_production,
        diagnose=False,  # Never enable diagnose — it exposes local variables including secrets
    )

    # File handler — JSON structured, with rotation
    logger.add(
        settings.LOG_FILE,
        level=settings.LOG_LEVEL,
        rotation=settings.LOG_ROTATION,
        retention=settings.LOG_RETENTION,
        compression="gz",
        encoding="utf-8",
        enqueue=True,
        backtrace=not is_production,
        diagnose=False,
        serialize=True,  # JSON format
    )

    logger.info("Logging initialized: level={}, file={}", settings.LOG_LEVEL, settings.LOG_FILE)
