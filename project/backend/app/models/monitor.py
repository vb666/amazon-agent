"""
监控记录模型
"""

from sqlalchemy import JSON, BigInteger, Boolean, Column, ForeignKey, Index, String, TIMESTAMP
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base
from app.models.types import BIGINT_PK


class Monitor(Base):
    """监控数据表"""

    __tablename__ = "monitors"

    id = Column(BIGINT_PK, primary_key=True, autoincrement=True)
    sku_id = Column(BigInteger, ForeignKey("skus.id"), nullable=False, comment="所属SKU")
    type = Column(String(20), nullable=False, comment="监控类型：inventory/price/review/bsr")
    value = Column(JSON().with_variant(JSONB, "postgresql"), comment="监控值")
    threshold = Column(JSON().with_variant(JSONB, "postgresql"), comment="告警阈值")
    is_alerted = Column(Boolean, default=False, comment="是否已告警")
    alerted_at = Column(TIMESTAMP, comment="告警时间")
    status = Column(String(20), default="active", comment="告警状态：active/acknowledged/dismissed/escalated")
    acknowledged_at = Column(TIMESTAMP, comment="确认时间")
    dismissed_at = Column(TIMESTAMP, comment="忽略时间")
    escalated_at = Column(TIMESTAMP, comment="升级时间")
    created_at = Column(TIMESTAMP, server_default=func.now())

    # 关联关系
    sku = relationship("SKU", back_populates="monitors")

    def __repr__(self):
        return f"<Monitor(id={self.id}, type='{self.type}')>"

    # 查询优化索引
    __table_args__ = (
        Index("ix_monitors_type", "type"),
        Index("ix_monitors_is_alerted", "is_alerted"),
        Index("ix_monitors_sku_id", "sku_id"),
        Index("ix_monitors_created_at", "created_at"),
        Index("ix_monitors_type_alerted", "type", "is_alerted"),
    )
