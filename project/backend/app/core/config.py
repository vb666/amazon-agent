"""
Amazon 跨境电商智能运营 Agent - 应用配置
"""

import os
from pydantic_settings import BaseSettings
from pydantic import model_validator
from typing import Optional, List

# 计算 .env 文件路径（相对于当前文件）
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ENV_FILE = os.path.join(BASE_DIR, ".env")


class Settings(BaseSettings):
    """应用配置"""

    # 应用基础配置
    APP_NAME: str = "Amazon Agent"
    APP_ENV: str = "development"
    APP_DEBUG: bool = True
    APP_PORT: int = 2001  # 与 main.py 和 README 保持一致
    SECRET_KEY: str = ""

    # CORS 配置
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]
    CORS_ALLOW_METHODS: List[str] = ["GET", "POST", "PUT", "DELETE", "OPTIONS"]
    CORS_ALLOW_HEADERS: List[str] = ["Authorization", "Content-Type", "X-Requested-With"]
    CORS_MAX_AGE: int = 600  # 预检请求缓存时间（秒）

    # 请求限制
    REQUEST_MAX_BODY_SIZE: int = 10 * 1024 * 1024  # 10MB
    RATE_LIMIT_PER_MINUTE: int = 100

    # 速率限制 - 基于角色
    RATE_LIMIT_ADMIN_PER_MINUTE: int = 200
    RATE_LIMIT_OPERATOR_PER_MINUTE: int = 100
    RATE_LIMIT_VIEWER_PER_MINUTE: int = 50
    RATE_LIMIT_UNAUTH_PER_MINUTE: int = 20

    # 速率限制 - 基于端点
    RATE_LIMIT_LOGIN_PER_MINUTE: int = 5
    RATE_LIMIT_EXPORT_PER_MINUTE: int = 10
    RATE_LIMIT_CRAWL_PER_MINUTE: int = 5
    RATE_LIMIT_AI_PER_MINUTE: int = 10

    # 数据库类型：postgresql 或 sqlite
    DATABASE_TYPE: str = "postgresql"
    SQLITE_DATABASE_PATH: Optional[str] = None
    
    # 数据库配置
    DATABASE_HOST: str = "localhost"
    DATABASE_PORT: int = 5432
    DATABASE_NAME: str = "amazon_agent"
    DATABASE_USER: str = "postgres"
    DATABASE_PASSWORD: str = "your-password"
    
    @property
    def DATABASE_URL(self) -> str:
        return f"postgresql+asyncpg://{self.DATABASE_USER}:{self.DATABASE_PASSWORD}@{self.DATABASE_HOST}:{self.DATABASE_PORT}/{self.DATABASE_NAME}"
    
    @property
    def DATABASE_URL_SYNC(self) -> str:
        if self.DATABASE_TYPE == "sqlite":
            sqlite_path = self.SQLITE_DATABASE_PATH or os.path.join(
                BASE_DIR,
                "data",
                "amazon_agent.db",
            )
            normalized_path = os.path.abspath(os.path.expanduser(sqlite_path)).replace("\\", "/")
            return f"sqlite:///{normalized_path}"
        return f"postgresql://{self.DATABASE_USER}:{self.DATABASE_PASSWORD}@{self.DATABASE_HOST}:{self.DATABASE_PORT}/{self.DATABASE_NAME}"
    
    # Redis 配置
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str = ""
    REDIS_DB: int = 0
    
    @property
    def REDIS_URL(self) -> str:
        if self.REDIS_PASSWORD:
            return f"redis://:{self.REDIS_PASSWORD}@{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"

    # Celery 配置
    CELERY_TASK_ALWAYS_EAGER: bool = False  # True = 同步执行任务（开发调试用）
    EMBEDDED_WORKER: bool = False  # True = 在 FastAPI 进程内启动 Celery worker 线程

    @property
    def CELERY_BROKER_URL(self) -> str:
        return self.REDIS_URL

    @property
    def CELERY_RESULT_BACKEND(self) -> str:
        return self.REDIS_URL
    
    # JWT 配置
    JWT_SECRET: str = ""
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 1440
    
    # AI 服务配置 - 小米 MiMo
    DEEPSEEK_API_KEY: Optional[str] = None
    DEEPSEEK_API_BASE: str = "https://api.deepseek.com"
    DEEPSEEK_MODEL: str = "deepseek-v4-flash"

    MIMO_API_KEY: Optional[str] = None
    MIMO_API_BASE: str = "https://platform.xiaomimimo.com/v1"
    MIMO_MODEL: str = "mimo-1"
    
    # 图片生成 - 火山引擎
    VOLCENGINE_API_KEY: Optional[str] = None
    VOLCENGINE_API_BASE: str = "https://ark.cn-beijing.volces.com/api/v3"
    VOLCENGINE_IMAGE_MODEL: str = "doubao-seedream-5-0-260128"
    VOLCENGINE_LITE_MODEL: str = "doubao-seed-2-0-lite-260428"
    GENERATED_IMAGES_DIR: str = os.path.join(BASE_DIR, "generated_images")
    
    # 备用 AI 配置
    CLAUDE_API_KEY: Optional[str] = None
    CLAUDE_MODEL: str = "claude-3-5-sonnet-20241022"
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = "gpt-4"
    
    # MinIO 配置
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET: str = "amazon-agent"
    MINIO_USE_SSL: bool = False
    
    # 采集配置
    CRAWLER_TIMEOUT: int = 30
    CRAWLER_MAX_RETRIES: int = 3

    # Pangolinfo Amazon Scrape API
    # The value is a server-side Bearer token; it is never sent to the frontend.
    PANGOLINFO_API_KEY: Optional[str] = None
    PANGOLINFO_API_BASE: str = "https://scrapeapi.pangolinfo.com/api/v1"
    PANGOLINFO_TIMEOUT: int = 90
    PANGOLINFO_ZIPCODE: str = "10041"
    
    # RPA 配置
    RPA_HEADLESS: bool = False
    RPA_IMPLICIT_WAIT: int = 10
    
    # 日志配置
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "logs/amazon_agent.log"
    LOG_ROTATION: str = "10 MB"
    LOG_RETENTION: str = "7 days"
    LOG_FORMAT: str = (
        "{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | "
        "{name}:{function}:{line} | {message}"
    )

    # 监控配置
    MONITOR_INVENTORY_THRESHOLD: int = 50
    MONITOR_PRICE_CHANGE_THRESHOLD: int = 10
    MONITOR_REVIEW_ALERT_RATING: int = 3
    
    @model_validator(mode='after')
    def validate_secrets(self):
        """安全校验：生产环境强制要求配置密钥，开发环境自动生成临时密钥"""
        import secrets
        if self.APP_ENV == 'production':
            if not self.SECRET_KEY or len(self.SECRET_KEY) < 32:
                raise ValueError("生产环境必须配置 SECRET_KEY（至少32字符）")
            if not self.JWT_SECRET or len(self.JWT_SECRET) < 32:
                raise ValueError("生产环境必须配置 JWT_SECRET（至少32字符）")
        else:
            if not self.SECRET_KEY:
                self.SECRET_KEY = secrets.token_urlsafe(48)
            if not self.JWT_SECRET:
                self.JWT_SECRET = secrets.token_urlsafe(48)
        return self
    
    class Config:
        env_file = ENV_FILE
        case_sensitive = True


# 创建全局配置实例
settings = Settings()
