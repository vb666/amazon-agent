"""
流水线模型 - 多Agent自动流水线
"""

from sqlalchemy import JSON, BigInteger, Column, ForeignKey, Integer, String, Text, TIMESTAMP
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base
from app.models.types import BIGINT_PK


class Pipeline(Base):
    """流水线主表"""

    __tablename__ = "pipelines"

    id = Column(BIGINT_PK, primary_key=True, autoincrement=True)
    product_id = Column(BigInteger, ForeignKey("products.id"), nullable=True, comment="关联商品ID")
    input_type = Column(String(20), nullable=False, comment="输入类型：keyword/url")
    input_value = Column(String(500), nullable=False, comment="输入值：关键词或1688 URL")
    store_id = Column(BigInteger, ForeignKey("stores.id"), nullable=True, comment="目标店铺ID")
    status = Column(String(20), default="pending", comment="状态：pending/running/paused/completed/failed/cancelled")
    current_stage = Column(String(20), comment="当前阶段：research/title/image/validate/publish")
    context = Column(JSON().with_variant(JSONB, "postgresql"), default={}, comment="阶段间共享数据")
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    completed_at = Column(TIMESTAMP, comment="完成时间")

    # 关联关系
    stages = relationship("PipelineStage", back_populates="pipeline", cascade="all, delete-orphan", order_by="PipelineStage.id")

    def __repr__(self):
        return f"<Pipeline(id={self.id}, status='{self.status}', stage='{self.current_stage}')>"


class PipelineStage(Base):
    """流水线阶段表"""

    __tablename__ = "pipeline_stages"

    id = Column(BIGINT_PK, primary_key=True, autoincrement=True)
    pipeline_id = Column(BigInteger, ForeignKey("pipelines.id"), nullable=False, comment="所属流水线")
    stage_name = Column(String(20), nullable=False, comment="阶段名称：research/title/image/validate/publish")
    status = Column(String(20), default="pending", comment="状态：pending/running/completed/failed/skipped/waiting_approval")
    input_data = Column(JSON().with_variant(JSONB, "postgresql"), default={}, comment="输入数据")
    output_data = Column(JSON().with_variant(JSONB, "postgresql"), default={}, comment="输出数据")
    error_message = Column(Text, comment="错误信息")
    started_at = Column(TIMESTAMP, comment="开始时间")
    completed_at = Column(TIMESTAMP, comment="完成时间")
    retry_count = Column(Integer, default=0, comment="重试次数")

    # 关联关系
    pipeline = relationship("Pipeline", back_populates="stages")

    def __repr__(self):
        return f"<PipelineStage(id={self.id}, stage='{self.stage_name}', status='{self.status}')>"
