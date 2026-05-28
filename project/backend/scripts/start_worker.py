"""
Celery Worker 启动脚本

用法:
    python scripts/start_worker.py
    python scripts/start_worker.py --concurrency 4
    python scripts/start_worker.py --loglevel debug

功能:
    1. 检查 Redis 是否可用
    2. Redis 可用 -> 启动 Celery worker（Redis broker）
    3. Redis 不可用 -> 回退到内存 broker（同进程模式）
"""

import os
import sys
import socket
import argparse

# 将 backend 目录加入 sys.path
BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BACKEND_DIR)


def check_redis(host: str, port: int, timeout: float = 2.0) -> bool:
    """检查 Redis 是否可达"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        sock.connect((host, port))
        sock.close()
        return True
    except (socket.timeout, ConnectionRefusedError, OSError) as e:
        print(f"[WARN] Redis 连接失败 ({host}:{port}): {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description="启动 Celery Worker")
    parser.add_argument("--concurrency", type=int, default=2, help="Worker 并发数 (默认 2)")
    parser.add_argument("--loglevel", default="info", help="日志级别 (默认 info)")
    parser.add_argument("--queues", default=None, help="监听的队列，逗号分隔")
    parser.add_argument("--hostname", default=None, help="Worker 主机名")
    args = parser.parse_args()

    from app.core.config import settings

    print(f"=== Celery Worker 启动 ===")
    print(f"APP_ENV: {settings.APP_ENV}")
    print(f"Redis: {settings.REDIS_HOST}:{settings.REDIS_PORT}")

    redis_ok = check_redis(settings.REDIS_HOST, settings.REDIS_PORT)

    if redis_ok:
        print("[OK] Redis 可用，使用 Redis broker")
        broker = settings.REDIS_URL
        backend = settings.REDIS_URL
    else:
        print("[FALLBACK] Redis 不可用，使用内存 broker（仅限同进程任务）")
        broker = "memory://"
        backend = "cache+memory://"

    # 更新 Celery 配置
    from app.core.celery_app import celery_app
    celery_app.conf.broker_url = broker
    celery_app.conf.result_backend = backend

    # 构建 worker 参数
    worker_kwargs = {
        "concurrency": args.concurrency,
        "loglevel": args.loglevel,
        "pool": "solo" if sys.platform == "win32" else "prefork",
    }

    if args.queues:
        worker_kwargs["queues"] = args.queues
    if args.hostname:
        worker_kwargs["hostname"] = args.hostname

    print(f"Broker: {broker}")
    print(f"Concurrency: {args.concurrency}")
    print(f"Pool: {worker_kwargs['pool']}")
    print(f"Log level: {args.loglevel}")
    print("========================")

    # 启动 worker
    celery_app.worker_main(
        argv=[
            "worker",
            f"--concurrency={args.concurrency}",
            f"--loglevel={args.loglevel}",
            f"--pool={worker_kwargs['pool']}",
        ] + ([f"--queues={args.queues}"] if args.queues else [])
          + ([f"--hostname={args.hostname}"] if args.hostname else [])
    )


if __name__ == "__main__":
    main()
