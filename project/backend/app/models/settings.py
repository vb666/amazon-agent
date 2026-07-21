"""
系统设置模型
"""

from sqlalchemy import Column, String, Text, TIMESTAMP
from sqlalchemy.sql import func

from app.core.database import Base
from app.models.types import BIGINT_PK


class SystemSettings(Base):
    """系统设置表"""

    __tablename__ = "system_settings"

    id = Column(BIGINT_PK, primary_key=True, autoincrement=True)
    category = Column(String(50), nullable=False, unique=True, comment="设置类别：ai/proxy/notify/monitor")
    data = Column(Text, comment="JSON 格式的设置数据")
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<SystemSettings(category='{self.category}')>"
