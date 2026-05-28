"""
WebSocket 实时通信端点

提供双向实时通信，支持：
- pipeline_update: 流水线状态更新
- alert: 监控告警通知
- notification: 通用通知消息
"""

import json
import asyncio
from typing import Dict, Set, Optional
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from jose import JWTError, jwt
from loguru import logger

from app.core.config import settings

router = APIRouter()


class ConnectionManager:
    """WebSocket 连接管理器 - 管理多客户端连接和消息路由"""

    def __init__(self):
        # user_id -> set of websocket connections
        self._connections: Dict[str, Set[WebSocket]] = {}
        # websocket -> user_id mapping for quick lookup
        self._ws_to_user: Dict[WebSocket, str] = {}
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket, user_id: str):
        """接受并注册新的 WebSocket 连接"""
        await websocket.accept()
        async with self._lock:
            if user_id not in self._connections:
                self._connections[user_id] = set()
            self._connections[user_id].add(websocket)
            self._ws_to_user[websocket] = user_id
        logger.info(f"WebSocket 已连接: user={user_id}, 总连接数={self.total_connections}")

    async def disconnect(self, websocket: WebSocket):
        """移除断开的 WebSocket 连接"""
        async with self._lock:
            user_id = self._ws_to_user.pop(websocket, None)
            if user_id and user_id in self._connections:
                self._connections[user_id].discard(websocket)
                if not self._connections[user_id]:
                    del self._connections[user_id]
        logger.info(f"WebSocket 已断开: user={user_id}, 总连接数={self.total_connections}")

    async def send_to_user(self, user_id: str, message: dict):
        """向指定用户的所有连接发送消息"""
        async with self._lock:
            connections = self._connections.get(user_id, set()).copy()

        disconnected = []
        for ws in connections:
            try:
                await ws.send_json(message)
            except Exception:
                disconnected.append(ws)

        # Clean up disconnected sockets
        for ws in disconnected:
            await self.disconnect(ws)

    async def broadcast(self, message: dict):
        """向所有已连接用户广播消息"""
        async with self._lock:
            all_connections = [
                ws for conns in self._connections.values() for ws in conns
            ]

        disconnected = []
        for ws in all_connections:
            try:
                await ws.send_json(message)
            except Exception:
                disconnected.append(ws)

        for ws in disconnected:
            await self.disconnect(ws)

    async def send_to_users(self, user_ids: list, message: dict):
        """向多个用户发送消息"""
        for user_id in user_ids:
            await self.send_to_user(user_id, message)

    @property
    def total_connections(self) -> int:
        return sum(len(conns) for conns in self._connections.values())

    @property
    def connected_users(self) -> int:
        return len(self._connections)

    def is_user_connected(self, user_id: str) -> bool:
        return user_id in self._connections and len(self._connections[user_id]) > 0


# Global connection manager instance
manager = ConnectionManager()


def _verify_ws_token(token: str) -> Optional[str]:
    """验证 WebSocket 连接的 token，返回 user_id 或 None"""
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        user_id = payload.get("sub")
        return user_id
    except JWTError:
        return None


@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    token: str = Query(default=""),
):
    """
    WebSocket 主端点

    通过 query param `token` 进行认证。
    客户端发送 JSON 消息格式：
    {
        "type": "subscribe",       # 消息类型
        "channel": "pipeline_update",  # 订阅频道 (pipeline_update | alert | notification)
        "data": { ... }            # 可选数据
    }

    服务端推送消息格式：
    {
        "type": "pipeline_update", # 消息类型
        "data": { ... },           # 消息数据
        "timestamp": "..."         # 时间戳
    }
    """
    # Authenticate
    if not token:
        await websocket.close(code=4001, reason="缺少认证 token")
        return

    user_id = _verify_ws_token(token)
    if not user_id:
        await websocket.close(code=4001, reason="无效的认证 token")
        return

    # Accept and register connection
    await manager.connect(websocket, user_id)

    # Send welcome message
    await websocket.send_json({
        "type": "connected",
        "data": {"message": "WebSocket 连接已建立", "user_id": user_id},
        "timestamp": _now_iso(),
    })

    try:
        while True:
            # Receive and process client messages
            raw = await websocket.receive_text()
            try:
                msg = json.loads(raw)
                await _handle_client_message(websocket, user_id, msg)
            except json.JSONDecodeError:
                await websocket.send_json({
                    "type": "error",
                    "data": {"message": "无效的 JSON 格式"},
                    "timestamp": _now_iso(),
                })
    except WebSocketDisconnect:
        await manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket 异常: {e}")
        await manager.disconnect(websocket)


async def _handle_client_message(websocket: WebSocket, user_id: str, msg: dict):
    """处理客户端发来的消息"""
    msg_type = msg.get("type", "")

    if msg_type == "ping":
        await websocket.send_json({"type": "pong", "timestamp": _now_iso()})

    elif msg_type == "subscribe":
        channel = msg.get("channel", "")
        logger.debug(f"用户 {user_id} 订阅频道: {channel}")
        await websocket.send_json({
            "type": "subscribed",
            "data": {"channel": channel},
            "timestamp": _now_iso(),
        })

    elif msg_type == "unsubscribe":
        channel = msg.get("channel", "")
        logger.debug(f"用户 {user_id} 取消订阅频道: {channel}")
        await websocket.send_json({
            "type": "unsubscribed",
            "data": {"channel": channel},
            "timestamp": _now_iso(),
        })

    else:
        await websocket.send_json({
            "type": "error",
            "data": {"message": f"未知消息类型: {msg_type}"},
            "timestamp": _now_iso(),
        })


def _now_iso() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat()


# ---- Helper functions for other modules to push messages ----

async def push_pipeline_update(user_id: str, data: dict):
    """推送流水线更新到指定用户"""
    await manager.send_to_user(user_id, {
        "type": "pipeline_update",
        "data": data,
        "timestamp": _now_iso(),
    })


async def push_alert(user_id: str, data: dict):
    """推送告警通知到指定用户"""
    await manager.send_to_user(user_id, {
        "type": "alert",
        "data": data,
        "timestamp": _now_iso(),
    })


async def push_notification(user_id: str, data: dict):
    """推送通用通知到指定用户"""
    await manager.send_to_user(user_id, {
        "type": "notification",
        "data": data,
        "timestamp": _now_iso(),
    })


async def broadcast_message(msg_type: str, data: dict):
    """向所有用户广播消息"""
    await manager.broadcast({
        "type": msg_type,
        "data": data,
        "timestamp": _now_iso(),
    })
