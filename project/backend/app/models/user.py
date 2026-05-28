"""
用户模型
"""

from sqlalchemy import Column, BigInteger, String, Boolean, TIMESTAMP, Enum
from sqlalchemy.sql import func

from app.core.database import Base


class User(Base):
    """用户表"""

    __tablename__ = "users"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False, comment="用户名")
    password_hash = Column(String(255), nullable=False, comment="密码哈希")
    email = Column(String(100), unique=True, nullable=True, comment="邮箱")
    role = Column(
        Enum("admin", "operator", "viewer", name="user_role"),
        nullable=False,
        default="viewer",
        comment="角色：admin/operator/viewer",
    )
    is_active = Column(Boolean, default=True, comment="是否启用")
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<User(id={self.id}, username='{self.username}', role='{self.role}')>"
