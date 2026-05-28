"""
操作日志审计模型
"""

from sqlalchemy import Column, BigInteger, String, TIMESTAMP, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func

from app.core.database import Base


class OperationLog(Base):
    """操作日志表 - 记录用户操作用于审计"""

    __tablename__ = "operation_logs"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(String(50), nullable=False, comment="用户ID")
    action = Column(String(50), nullable=False, comment="操作类型：CREATE/UPDATE/DELETE/LOGIN/LOGOUT")
    resource_type = Column(String(100), nullable=False, comment="资源类型（请求路径）")
    resource_id = Column(String(100), nullable=True, comment="资源ID")
    details = Column(JSONB, nullable=True, comment="操作详情（JSON格式）")
    ip_address = Column(String(50), nullable=True, comment="客户端IP")
    user_agent = Column(String(500), nullable=True, comment="浏览器User-Agent")
    created_at = Column(TIMESTAMP, server_default=func.now(), nullable=False, comment="操作时间")

    # 复合索引，加速常用查询
    __table_args__ = (
        Index("ix_operation_logs_user_id", "user_id"),
        Index("ix_operation_logs_action", "action"),
        Index("ix_operation_logs_created_at", "created_at"),
        Index("ix_operation_logs_user_action", "user_id", "action"),
    )

    def __repr__(self):
        return f"<OperationLog(id={self.id}, user='{self.user_id}', action='{self.action}')>"
