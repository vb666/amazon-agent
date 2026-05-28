"""
Amazon 跨境电商智能运营 Agent - 性能指标收集器

线程安全的内存指标收集，用于监控 API 响应时间、请求计数和错误率。
"""

import threading
import time
from collections import defaultdict
from typing import Dict, List, Optional


class MetricsCollector:
    """线程安全的内存指标收集器"""

    def __init__(self):
        self._lock = threading.Lock()
        self._total_requests: int = 0
        self._error_count: int = 0
        self._response_times: List[float] = []
        self._endpoint_stats: Dict[str, Dict] = defaultdict(lambda: {
            "count": 0,
            "error_count": 0,
            "total_time": 0.0,
            "max_time": 0.0,
            "min_time": float("inf"),
        })
        self._slow_requests: List[Dict] = []
        self._start_time: float = time.time()
        # 保留最近 1000 条响应时间用于计算百分位数
        self._max_response_times: int = 1000
        # 保留最近 50 条慢请求记录
        self._max_slow_requests: int = 50

    def record_request(
        self,
        method: str,
        path: str,
        status_code: int,
        process_time: float,
    ) -> None:
        """记录一次请求的指标"""
        with self._lock:
            self._total_requests += 1

            is_error = status_code >= 400
            if is_error:
                self._error_count += 1

            # 记录响应时间
            self._response_times.append(process_time)
            if len(self._response_times) > self._max_response_times:
                self._response_times = self._response_times[-self._max_response_times:]

            # 按端点统计
            endpoint_key = f"{method} {path}"
            stats = self._endpoint_stats[endpoint_key]
            stats["count"] += 1
            if is_error:
                stats["error_count"] += 1
            stats["total_time"] += process_time
            stats["max_time"] = max(stats["max_time"], process_time)
            stats["min_time"] = min(stats["min_time"], process_time)

    def record_slow_request(
        self,
        method: str,
        path: str,
        status_code: int,
        process_time: float,
        client_ip: str,
        user_agent: str,
    ) -> None:
        """记录慢请求详情"""
        with self._lock:
            self._slow_requests.append({
                "method": method,
                "path": path,
                "status_code": status_code,
                "process_time": round(process_time, 4),
                "client_ip": client_ip,
                "user_agent": user_agent[:200] if user_agent else "",
                "timestamp": time.time(),
            })
            if len(self._slow_requests) > self._max_slow_requests:
                self._slow_requests = self._slow_requests[-self._max_slow_requests:]

    def get_metrics(self) -> Dict:
        """获取汇总指标"""
        with self._lock:
            uptime = time.time() - self._start_time
            avg_time = (
                sum(self._response_times) / len(self._response_times)
                if self._response_times
                else 0.0
            )
            error_rate = (
                (self._error_count / self._total_requests * 100)
                if self._total_requests > 0
                else 0.0
            )

            # 计算百分位数
            p50 = p95 = p99 = 0.0
            if self._response_times:
                sorted_times = sorted(self._response_times)
                n = len(sorted_times)
                p50 = sorted_times[int(n * 0.5)]
                p95 = sorted_times[min(int(n * 0.95), n - 1)]
                p99 = sorted_times[min(int(n * 0.99), n - 1)]

            # 按端点汇总
            endpoints = {}
            for key, stats in self._endpoint_stats.items():
                endpoints[key] = {
                    "count": stats["count"],
                    "error_count": stats["error_count"],
                    "avg_time": round(stats["total_time"] / stats["count"], 4) if stats["count"] > 0 else 0,
                    "max_time": round(stats["max_time"], 4),
                    "min_time": round(stats["min_time"], 4) if stats["min_time"] != float("inf") else 0,
                    "error_rate": round(stats["error_count"] / stats["count"] * 100, 2) if stats["count"] > 0 else 0,
                }

            return {
                "uptime_seconds": round(uptime, 2),
                "total_requests": self._total_requests,
                "error_count": self._error_count,
                "error_rate": round(error_rate, 2),
                "avg_response_time": round(avg_time, 4),
                "p50_response_time": round(p50, 4),
                "p95_response_time": round(p95, 4),
                "p99_response_time": round(p99, 4),
                "slow_requests": list(reversed(self._slow_requests)),
                "endpoints": endpoints,
            }

    def reset(self) -> None:
        """重置所有指标"""
        with self._lock:
            self._total_requests = 0
            self._error_count = 0
            self._response_times.clear()
            self._endpoint_stats.clear()
            self._slow_requests.clear()
            self._start_time = time.time()


# 全局单例
metrics_collector = MetricsCollector()
