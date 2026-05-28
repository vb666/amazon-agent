"""
Amazon 跨境电商智能运营 Agent - Celery 配置
"""

import socket
from celery import Celery
from app.core.config import settings


def _check_redis_available(host: str, port: int, timeout: float = 2.0) -> bool:
    """检查 Redis 是否可达"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        sock.connect((host, port))
        sock.close()
        return True
    except (socket.timeout, ConnectionRefusedError, OSError):
        return False


def _get_broker_url() -> str:
    """根据配置和 Redis 可用性决定 broker URL"""
    if settings.CELERY_TASK_ALWAYS_EAGER:
        # eager 模式不需要真实 broker
        return "memory://"
    if _check_redis_available(settings.REDIS_HOST, settings.REDIS_PORT):
        return settings.CELERY_BROKER_URL
    # Redis 不可用时回退到内存 broker
    return "memory://"


def _get_result_backend() -> str:
    """根据配置和 Redis 可用性决定 result backend"""
    if settings.CELERY_TASK_ALWAYS_EAGER:
        return "cache+memory://"
    if _check_redis_available(settings.REDIS_HOST, settings.REDIS_PORT):
        return settings.CELERY_RESULT_BACKEND
    return "cache+memory://"


# 创建 Celery 实例
celery_app = Celery(
    "amazon_agent",
    include=[
        "app.tasks.crawl_tasks",
        "app.tasks.ai_tasks",
        "app.tasks.image_tasks",
        "app.tasks.listing_tasks",
    ]
)

# Celery 配置
celery_app.conf.update(
    # Broker 和 result backend（自动探测 Redis）
    broker_url=_get_broker_url(),
    result_backend=_get_result_backend(),

    # 序列化配置
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",

    # 时区配置
    timezone="UTC",
    enable_utc=True,

    # 任务配置
    task_track_started=True,
    task_time_limit=600,
    task_soft_time_limit=300,
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=100,

    # 禁用任务路由（简化配置）
    task_create_missing_queues=True,

    # 开发模式：同步执行任务（无需 worker）
    task_always_eager=settings.CELERY_TASK_ALWAYS_EAGER,
    task_eager_propagates=True,
)
