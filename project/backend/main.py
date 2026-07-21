"""
Amazon 跨境电商智能运营 Agent - FastAPI 主入口
"""

from contextlib import asynccontextmanager
from collections import defaultdict
from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import IntegrityError
from loguru import logger
import time
import traceback
import threading
import uuid
import re
import json

from app.core.config import settings
from app.core.logging_config import setup_logging

# Initialize structured logging before anything else
setup_logging()
from app.core.database import init_db, engine as db_engine
from app.core.exceptions import AppException
from app.core.metrics import metrics_collector
from app.api import api_router
from app.api.v1.endpoints.websocket import router as ws_router, manager as ws_manager
from app.services.audit_service import log_operation, start_audit_worker, stop_audit_worker
from app.core.security import decode_access_token, get_current_user, require_role


def _start_embedded_worker():
    """在后台线程中启动 Celery worker（开发模式）"""
    try:
        from app.core.celery_app import celery_app
        worker = celery_app.Worker(
            concurrency=1,
            pool="solo",
            loglevel="info",
        )
        thread = threading.Thread(target=worker.start, daemon=True, name="celery-worker")
        thread.start()
        logger.info("✅ Celery embedded worker 已启动（后台线程）")
        return thread
    except Exception as e:
        logger.error(f"❌ Celery embedded worker 启动失败: {e}")
        return None


# 应用生命周期
@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info(f"🚀 {settings.APP_NAME} 启动中...")

    # 初始化数据库
    try:
        await init_db()
        logger.info("✅ 数据库初始化完成")
    except Exception as e:
        logger.error(f"❌ 数据库初始化失败: {e}")

    # 可选：在进程内启动 Celery worker（开发模式）
    if settings.EMBEDDED_WORKER:
        _start_embedded_worker()

    # 启动审计日志后台写入任务
    start_audit_worker()

    # 将 WebSocket 连接管理器挂载到 app.state
    app.state.ws_manager = ws_manager
    logger.info("✅ WebSocket 连接管理器已初始化")

    logger.info(f"✅ {settings.APP_NAME} 已启动")

    yield

    # 停止审计日志后台写入任务
    stop_audit_worker()
    logger.info(f"👋 {settings.APP_NAME} 已关闭")


# OpenAPI 标签元数据
tags_metadata = [
    {
        "name": "系统",
        "description": "健康检查、系统状态等基础接口",
    },
    {
        "name": "认证",
        "description": "用户登录、令牌刷新、身份验证",
    },
    {
        "name": "用户管理",
        "description": "用户增删改查、角色分配（仅管理员）",
    },
    {
        "name": "店铺管理",
        "description": "Amazon 店铺配置与连接测试",
    },
    {
        "name": "商品管理",
        "description": "商品 CRUD、1688 数据采集、CSV 导出",
    },
    {
        "name": "标题管理",
        "description": "AI 标题生成、标题编辑与选用",
    },
    {
        "name": "图片管理",
        "description": "AI 图片生成、图片模板管理、批量生成",
    },
    {
        "name": "AI图片生成",
        "description": "基于火山引擎的 AI 商品图片生成（主图/场景图/信息图）",
    },
    {
        "name": "上架管理",
        "description": "Listing 创建、审核、发布全流程管理",
    },
    {
        "name": "监控管理",
        "description": "库存/价格/Review/BSR 实时监控与告警",
    },
    {
        "name": "数据看板",
        "description": "跨模块数据汇总：商品统计、库存趋势、类目分布等",
    },
    {
        "name": "智能流水线",
        "description": "多阶段自动化流水线：选品→标题→图片→上架，含 SSE 实时事件",
    },
    {
        "name": "CrewAI Agent",
        "description": "多 Agent 协作：选品调研、标题优化、图片设计",
    },
    {
        "name": "浏览器自动化",
        "description": "Selenium 驱动的 Amazon Seller Central 浏览器自动化操作",
    },
    {
        "name": "RPA自动化",
        "description": "RPA 脚本自动登录、创建 Listing、上传图片",
    },
    {
        "name": "数据采集",
        "description": "1688 商品采集、Amazon 竞品数据采集",
    },
    {
        "name": "合规校验",
        "description": "Listing 标题/五点/搜索词合规性校验",
    },
    {
        "name": "1688登录",
        "description": "1688 平台 Chrome 登录与 Cookie 管理",
    },
    {
        "name": "系统设置",
        "description": "系统参数配置、AI 服务连接测试",
    },
    {
        "name": "操作日志审计",
        "description": "操作日志查询、审计追踪",
    },
    {
        "name": "静态文件",
        "description": "生成图片等静态资源访问",
    },
    {
        "name": "WebSocket",
        "description": "WebSocket 实时通信接口",
    },
]

# 创建 FastAPI 应用
app = FastAPI(
    title="Amazon 跨境电商智能运营 Agent",
    description="""
## 一站式跨境电商运营解决方案 API

覆盖从选品采集到上架运营的完整链路：

- **选品采集** - 1688/阿里国际站商品采集 + Amazon 竞品分析
- **标题工坊** - AI 生成高转化率标题，自动植入关键词
- **图片工坊** - 模板化 + AI 生成主图、场景图、信息图
- **智能上架** - 多阶段流水线，支持人工审核
- **运营监控** - 库存/价格/Review/BSR 实时告警

### 认证方式

所有 API（除登录外）需在请求头携带 Bearer Token：

```
Authorization: Bearer <access_token>
```

### 通用响应格式

```json
{
    "code": 200,
    "message": "success",
    "data": { ... }
}
```
""",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_tags=tags_metadata,
    lifespan=lifespan,
)

# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=settings.CORS_ALLOW_METHODS,
    allow_headers=settings.CORS_ALLOW_HEADERS,
    max_age=settings.CORS_MAX_AGE,
)

# GZip 压缩中间件（压缩 > 500 字节的响应）
app.add_middleware(GZipMiddleware, minimum_size=500)


# 请求 ID 中间件 — 为每个请求生成唯一 ID 并绑定到日志上下文
@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
    # Bind request_id to loguru context for all logs during this request
    with logger.contextualize(request_id=request_id):
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response


# 请求处理时间中间件 + 性能指标收集
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time

    # 添加 X-Process-Time 响应头
    response.headers["X-Process-Time"] = f"{process_time:.4f}"

    # 添加 X-Content-Length 响应头（用于性能监控）
    if hasattr(response, "body") and response.body:
        response.headers["X-Content-Length"] = str(len(response.body))

    # 跳过静态资源和文档路径的指标收集
    path = request.url.path
    skip_paths = ("/docs", "/redoc", "/openapi.json", "/favicon.ico")
    if any(path.startswith(p) for p in skip_paths):
        return response

    # 记录请求指标
    metrics_collector.record_request(
        method=request.method,
        path=path,
        status_code=response.status_code,
        process_time=process_time,
    )

    # 记录慢请求（> 1 秒）
    if process_time > 1.0:
        client_ip = request.client.host if request.client else "unknown"
        user_agent = request.headers.get("user-agent", "")
        metrics_collector.record_slow_request(
            method=request.method,
            path=path,
            status_code=response.status_code,
            process_time=process_time,
            client_ip=client_ip,
            user_agent=user_agent,
        )
        logger.warning(
            f"慢请求: {request.method} {path} - {process_time:.3f}s - "
            f"状态码: {response.status_code} - IP: {client_ip}"
        )

    return response


# 请求体大小限制中间件
@app.middleware("http")
async def limit_request_body_size(request: Request, call_next):
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > settings.REQUEST_MAX_BODY_SIZE:
        return JSONResponse(
            status_code=413,
            content={
                "code": 413,
                "message": "请求体过大",
                "data": None
            }
        )
    return await call_next(request)


# 请求速率限制中间件（Redis 优先，内存兜底）
_rate_limit_storage: dict = defaultdict(list)  # 内存兜底存储
_redis_client = None
_redis_checked = False


async def _get_redis_client():
    """懒加载 Redis 客户端，仅初始化一次"""
    global _redis_client, _redis_checked
    if _redis_checked:
        return _redis_client
    _redis_checked = True
    try:
        import redis.asyncio as aioredis
        _redis_client = aioredis.from_url(settings.REDIS_URL, socket_connect_timeout=2)
        await _redis_client.ping()
        logger.info("✅ 速率限制使用 Redis 存储")
        return _redis_client
    except Exception:
        _redis_client = None
        logger.info("ℹ️ Redis 不可用，速率限制使用内存存储")
        return None


# 端点限流规则：路径前缀 -> (配置字段名, 默认值)
_ENDPOINT_RULES = [
    ("/api/v1/auth/login", "RATE_LIMIT_LOGIN_PER_MINUTE", 5),
    ("/api/v1/auth/refresh", "RATE_LIMIT_LOGIN_PER_MINUTE", 5),
    ("/export", "RATE_LIMIT_EXPORT_PER_MINUTE", 10),
    ("/crawl", "RATE_LIMIT_CRAWL_PER_MINUTE", 5),
    ("/1688", "RATE_LIMIT_CRAWL_PER_MINUTE", 5),
    ("/ai/generate", "RATE_LIMIT_AI_PER_MINUTE", 10),
    ("/title/generate", "RATE_LIMIT_AI_PER_MINUTE", 10),
    ("/image/generate", "RATE_LIMIT_AI_PER_MINUTE", 10),
    ("/image/batch", "RATE_LIMIT_AI_PER_MINUTE", 10),
]


def _get_endpoint_limit(path: str):
    """根据路径匹配端点限流规则，返回 (limit, prefix) 或 None"""
    for prefix, attr, default in _ENDPOINT_RULES:
        if path.startswith(prefix):
            return getattr(settings, attr, default), prefix
    return None


def _get_role_limit(role: str | None) -> int:
    """根据角色返回对应的速率限制"""
    if role == "admin":
        return settings.RATE_LIMIT_ADMIN_PER_MINUTE
    elif role == "operator":
        return settings.RATE_LIMIT_OPERATOR_PER_MINUTE
    elif role == "viewer":
        return settings.RATE_LIMIT_VIEWER_PER_MINUTE
    return settings.RATE_LIMIT_UNAUTH_PER_MINUTE


async def _check_rate_limit_redis(redis, key: str, limit: int, window: int = 60):
    """Redis 滑动窗口计数器，返回 (allowed, current_count, reset_ts)"""
    now = time.time()
    window_start = now - window
    pipe = redis.pipeline()
    pipe.zremrangebyscore(key, 0, window_start)
    pipe.zadd(key, {str(now): now})
    pipe.zcard(key)
    pipe.expire(key, window)
    results = await pipe.execute()
    count = results[2]
    reset_ts = int(now + window)
    return count <= limit, count, reset_ts


def _check_rate_limit_memory(key: str, limit: int, window: int = 60):
    """内存滑动窗口计数器，返回 (allowed, current_count, reset_ts)"""
    now = time.time()
    _rate_limit_storage[key] = [t for t in _rate_limit_storage[key] if now - t < window]
    count = len(_rate_limit_storage[key])
    allowed = count < limit
    if allowed:
        _rate_limit_storage[key].append(now)
    oldest = _rate_limit_storage[key][0] if _rate_limit_storage[key] else now
    reset_ts = int(oldest + window)
    return allowed, count + (1 if allowed else 0), reset_ts


async def _do_rate_check(key: str, limit: int):
    """统一的限流检查入口，优先 Redis，兜底内存"""
    redis = await _get_redis_client()
    if redis:
        try:
            return await _check_rate_limit_redis(redis, key, limit)
        except Exception:
            pass
    return _check_rate_limit_memory(key, limit)


def _rate_limit_response(limit: int, retry_after: int, scope: str):
    """构造 429 响应，包含 retry-after 头和详情"""
    return JSONResponse(
        status_code=429,
        content={
            "code": 429,
            "message": "请求过于频繁，请稍后再试",
            "data": {
                "limit": limit,
                "scope": scope,
                "retry_after": retry_after,
            }
        },
        headers={
            "Retry-After": str(retry_after),
            "X-RateLimit-Limit": str(limit),
            "X-RateLimit-Remaining": "0",
            "X-RateLimit-Reset": str(int(time.time()) + retry_after),
        },
    )


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    if settings.APP_ENV == "test":
        return await call_next(request)

    path = request.url.path
    client_ip = request.client.host if request.client else "unknown"

    # 跳过不需要限流的路径
    skip_paths = ("/docs", "/redoc", "/openapi.json", "/favicon.ico", "/health", "/ws")
    if any(path.startswith(p) for p in skip_paths):
        return await call_next(request)

    # 提取用户信息（从 JWT token）
    user_id = None
    role = None
    auth_header = request.headers.get("authorization", "")
    if auth_header.startswith("Bearer "):
        try:
            payload = decode_access_token(auth_header[7:])
            user_id = payload.get("sub")
            role = payload.get("role")
        except Exception:
            pass

    # 确定用户标识和角色限制
    user_key = f"user:{user_id}" if user_id else f"ip:{client_ip}"
    role_limit = _get_role_limit(role)

    # 检查端点级别限流（先检查更严格的端点规则）
    endpoint_match = _get_endpoint_limit(path)
    if endpoint_match:
        endpoint_limit, endpoint_prefix = endpoint_match
        endpoint_key = f"endpoint:{endpoint_prefix}:{user_key}"
        allowed, count, reset_ts = await _do_rate_check(endpoint_key, endpoint_limit)
        if not allowed:
            retry_after = max(1, reset_ts - int(time.time()))
            return _rate_limit_response(endpoint_limit, retry_after, endpoint_prefix)

    # 检查用户级别限流
    user_rl_key = f"ratelimit:{user_key}"
    allowed, count, reset_ts = await _do_rate_check(user_rl_key, role_limit)
    if not allowed:
        retry_after = max(1, reset_ts - int(time.time()))
        return _rate_limit_response(role_limit, retry_after, "global")

    # 通过限流 — 处理请求
    response = await call_next(request)

    # 添加限流响应头
    remaining = max(0, role_limit - count)
    response.headers["X-RateLimit-Limit"] = str(role_limit)
    response.headers["X-RateLimit-Remaining"] = str(remaining)
    response.headers["X-RateLimit-Reset"] = str(reset_ts)

    return response


# 审计日志中间件 - 记录 POST/PUT/DELETE 请求
@app.middleware("http")
async def audit_log_middleware(request: Request, call_next):
    """记录写操作的审计日志（非阻塞，异步写入队列）"""
    response = await call_next(request)

    # 仅记录写操作
    if request.method not in ("POST", "PUT", "DELETE"):
        return response

    # 跳过健康检查和文档路径
    path = request.url.path
    if path in ("/health", "/docs", "/redoc", "/openapi.json"):
        return response

    # 提取用户ID（从 JWT token）
    user_id = "anonymous"
    auth_header = request.headers.get("authorization", "")
    if auth_header.startswith("Bearer "):
        try:
            token = auth_header[7:]
            payload = decode_access_token(token)
            user_id = payload.get("sub", "unknown")
        except Exception:
            pass

    # 提取客户端信息
    client_ip = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("user-agent", "")

    # 构造操作详情摘要
    details = {"method": request.method, "path": path}
    # 尝试读取请求体摘要（不阻塞）
    try:
        body = await request.body()
        if body and len(body) < 2048:
            import json
            try:
                body_json = json.loads(body)
                # 仅保留顶层 key，不记录完整敏感数据
                if isinstance(body_json, dict):
                    details["body_keys"] = list(body_json.keys())
            except (json.JSONDecodeError, UnicodeDecodeError):
                details["body_size"] = len(body)
    except Exception:
        pass

    # 映射 HTTP 方法到操作类型
    action_map = {"POST": "CREATE", "PUT": "UPDATE", "DELETE": "DELETE"}
    action = action_map.get(request.method, request.method)

    # 异步写入队列（不阻塞响应）
    await log_operation(
        user_id=user_id,
        action=action,
        resource_type=path,
        details=details,
        ip_address=client_ip,
        user_agent=user_agent,
    )

    return response


# 安全响应头中间件
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["X-Permitted-Cross-Domain-Policies"] = "none"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    # Only add HSTS in production (HTTPS)
    if not settings.APP_DEBUG:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


# 字符串清理函数
def _sanitize_string(value: str) -> str:
    """清理字符串中的潜在 XSS 内容"""
    if not isinstance(value, str):
        return value
    # 移除 HTML 标签
    value = re.sub(r"<[^>]+>", "", value)
    # 移除 javascript: 协议
    value = re.sub(r"javascript\s*:", "", value, flags=re.IGNORECASE)
    # 移除 on* 事件处理器属性
    value = re.sub(r"\bon\w+\s*=", "", value, flags=re.IGNORECASE)
    return value


def _sanitize_dict(obj: dict) -> dict:
    """递归清理字典中的字符串值"""
    sanitized = {}
    for key, value in obj.items():
        if isinstance(value, str):
            sanitized[key] = _sanitize_string(value)
        elif isinstance(value, dict):
            sanitized[key] = _sanitize_dict(value)
        elif isinstance(value, list):
            sanitized[key] = _sanitize_list(value)
        else:
            sanitized[key] = value
    return sanitized


def _sanitize_list(obj: list) -> list:
    """递归清理列表中的字符串值"""
    sanitized = []
    for item in obj:
        if isinstance(item, str):
            sanitized.append(_sanitize_string(item))
        elif isinstance(item, dict):
            sanitized.append(_sanitize_dict(item))
        elif isinstance(item, list):
            sanitized.append(_sanitize_list(item))
        else:
            sanitized.append(item)
    return sanitized


# 请求字符串清理中间件（XSS 防护）
@app.middleware("http")
async def sanitize_request_strings(request: Request, call_next):
    """清理请求体中的字符串，防止 XSS 攻击"""
    # 仅处理有请求体的方法
    if request.method in ("POST", "PUT", "PATCH"):
        # 跳过文件上传和非 JSON 请求
        content_type = request.headers.get("content-type", "")
        if "application/json" in content_type:
            try:
                body = await request.body()
                if body:
                    body_json = json.loads(body)
                    if isinstance(body_json, dict):
                        sanitized_body = _sanitize_dict(body_json)
                        # 重新编码请求体
                        sanitized_bytes = json.dumps(sanitized_body, ensure_ascii=False).encode("utf-8")
                        # 替换请求体（通过设置 _body 属性）
                        request._body = sanitized_bytes
            except (json.JSONDecodeError, UnicodeDecodeError, Exception):
                # 解析失败则跳过清理，让后续验证处理
                pass

    return await call_next(request)


# 自定义异常处理
@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException):
    """处理自定义业务异常"""
    logger.warning(f"业务异常: {exc.message}")
    content = {
        "code": exc.code,
        "message": exc.message,
        "data": None
    }
    if hasattr(exc, "errors") and exc.errors:
        content["errors"] = exc.errors
    return JSONResponse(status_code=exc.status_code, content=content)


# HTTPException 处理
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """处理 HTTP 异常"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "code": exc.status_code,
            "message": str(exc.detail),
            "data": None
        }
    )


# 数据库完整性错误处理
@app.exception_handler(IntegrityError)
async def integrity_error_handler(request: Request, exc: IntegrityError):
    """处理数据库完整性约束错误"""
    logger.error(f"数据库完整性错误: {exc}")
    message = "数据已存在或违反约束"
    if "UNIQUE" in str(exc.orig):
        message = "数据已存在，不能重复添加"
    elif "FOREIGN KEY" in str(exc.orig):
        message = "关联数据不存在"
    return JSONResponse(
        status_code=409,
        content={
            "code": 409,
            "message": message,
            "data": None
        }
    )


# 请求验证错误处理
@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    """处理请求参数验证错误"""
    errors = []
    for error in exc.errors():
        loc = error.get("loc", [])
        field = ".".join(str(l) for l in loc if l != "body")
        msg = error.get("msg", "验证失败")
        errors.append({"field": field, "message": msg})
    logger.warning(f"参数验证失败: {errors}")
    return JSONResponse(
        status_code=422,
        content={
            "code": 422,
            "message": "请求参数有误",
            "data": None,
            "errors": errors
        }
    )


# 全局异常处理
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """处理未知异常 - 记录完整堆栈，返回安全消息"""
    error_id = str(int(time.time() * 1000))
    logger.error(f"[{error_id}] 全局异常: {type(exc).__name__}: {exc}")
    if settings.APP_DEBUG:
        logger.debug(f"[{error_id}] 堆栈:\n{traceback.format_exc()}")
    return JSONResponse(
        status_code=500,
        content={
            "code": 500,
            "message": "服务器内部错误，请稍后重试",
            "error_id": error_id,
            "data": None
        }
    )


# 注册路由
app.include_router(api_router)
app.include_router(ws_router, tags=["WebSocket"])


# 健康检查（增强版）
@app.get(
    "/health",
    tags=["系统"],
    summary="健康检查",
    description="检查服务运行状态，包含数据库/Redis/磁盘空间等组件检查",
)
async def health_check():
    """增强版健康检查 - 包含组件级诊断"""
    import os
    components = {}
    overall_status = "healthy"

    # 1. 数据库连接检查
    try:
        from sqlalchemy import text
        async with db_engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        components["database"] = {"status": "healthy", "type": settings.DATABASE_TYPE}
    except Exception:
        components["database"] = {"status": "unhealthy"}
        overall_status = "unhealthy"

    # 2. Redis 连接检查（如果配置了）
    try:
        import redis.asyncio as aioredis
        redis_client = aioredis.from_url(settings.REDIS_URL, socket_connect_timeout=2)
        await redis_client.ping()
        await redis_client.aclose()
        components["redis"] = {"status": "healthy"}
    except Exception:
        components["redis"] = {"status": "unavailable"}

    # 3. 磁盘空间检查
    try:
        usage = os.statvfs("/") if hasattr(os, "statvfs") else None
        if usage:
            total_gb = (usage.f_blocks * usage.f_frsize) / (1024 ** 3)
            free_gb = (usage.f_bavail * usage.f_frsize) / (1024 ** 3)
            used_pct = round((1 - free_gb / total_gb) * 100, 1) if total_gb > 0 else 0
            disk_status = "healthy" if used_pct < 90 else ("warning" if used_pct < 95 else "unhealthy")
            components["disk"] = {
                "status": disk_status,
                "total_gb": round(total_gb, 2),
                "free_gb": round(free_gb, 2),
                "used_percent": used_pct,
            }
            if disk_status == "unhealthy":
                overall_status = "unhealthy"
            elif disk_status == "warning" and overall_status == "healthy":
                overall_status = "degraded"
        else:
            # Windows: 使用 shutil
            import shutil
            total, used, free = shutil.disk_usage("/")
            used_pct = round(used / total * 100, 1)
            disk_status = "healthy" if used_pct < 90 else ("warning" if used_pct < 95 else "unhealthy")
            components["disk"] = {
                "status": disk_status,
                "total_gb": round(total / (1024 ** 3), 2),
                "free_gb": round(free / (1024 ** 3), 2),
                "used_percent": used_pct,
            }
            if disk_status == "unhealthy":
                overall_status = "unhealthy"
            elif disk_status == "warning" and overall_status == "healthy":
                overall_status = "degraded"
    except Exception:
        components["disk"] = {"status": "unknown"}

    return {
        "status": overall_status,
        "app": settings.APP_NAME,
        "version": "1.0.0",
        "components": components,
    }


# 性能指标端点
@app.get(
    "/api/v1/metrics",
    tags=["系统"],
    summary="性能指标",
    description="返回 API 请求统计：请求计数、平均响应时间、错误率、慢请求记录等（仅管理员）",
)
async def get_metrics(
    _user=Depends(require_role("admin")),
):
    """返回性能指标（仅管理员可用）"""
    return metrics_collector.get_metrics()


# 根路径
@app.get(
    "/",
    tags=["系统"],
    summary="根路径",
    description="返回欢迎信息和文档入口链接",
)
async def root():
    """根路径"""
    return {
        "message": f"欢迎使用 {settings.APP_NAME}",
        "docs": "/docs",
        "version": "1.0.0"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=2001,
        reload=settings.APP_DEBUG
    )
