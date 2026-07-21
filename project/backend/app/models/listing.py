"""
上架记录模型
"""

from sqlalchemy import Column, BigInteger, String, Text, TIMESTAMP, ForeignKey, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base
from app.models.types import BIGINT_PK


class Listing(Base):
    """上架任务表"""
    
    __tablename__ = "listings"
    
    id = Column(BIGINT_PK, primary_key=True, autoincrement=True)
    sku_id = Column(BigInteger, ForeignKey("skus.id"), nullable=False, comment="所属SKU")
    title_id = Column(BigInteger, ForeignKey("titles.id"), comment="使用的标题")
    status = Column(String(20), default="draft", comment="状态：draft/pending_review/approved/publishing/published/failed")
    review_note = Column(Text, comment="审核备注")
    reviewer_id = Column(BigInteger, comment="审核人ID")
    reviewed_at = Column(TIMESTAMP, comment="审核时间")
    amazon_asin = Column(String(20), comment="Amazon ASIN")
    amazon_url = Column(String(500), comment="Amazon 链接")
    published_at = Column(TIMESTAMP, comment="上架时间")
    error_message = Column(Text, comment="错误信息")
    retry_count = Column(BigInteger, default=0, comment="重试次数")
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    # 关联关系
    sku = relationship("SKU", back_populates="listings")
    title = relationship("Title", back_populates="listings")
    
    def __repr__(self):
        return f"<Listing(id={self.id}, status='{self.status}')>"

    # 查询优化索引
    __table_args__ = (
        Index("ix_listings_status", "status"),
        Index("ix_listings_sku_id", "sku_id"),
        Index("ix_listings_created_at", "created_at"),
    )
