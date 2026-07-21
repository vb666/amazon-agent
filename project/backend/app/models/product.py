"""
商品模型
"""

from sqlalchemy import JSON, BigInteger, Column, ForeignKey, Index, String, Text, TIMESTAMP
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base
from app.models.types import BIGINT_PK


class Product(Base):
    """商品主表"""
    
    __tablename__ = "products"
    
    id = Column(BIGINT_PK, primary_key=True, autoincrement=True)
    store_id = Column(BigInteger, ForeignKey("stores.id"), comment="所属店铺")
    spu = Column(String(50), unique=True, comment="标准产品单元ID")
    title_cn = Column(String(500), comment="中文标题")
    title_en = Column(String(500), comment="英文标题")
    category = Column(String(200), comment="主类目")
    sub_category = Column(String(200), comment="子类目")
    brand = Column(String(100), comment="品牌")
    description = Column(Text, comment="商品描述")
    selling_points = Column(JSON().with_variant(JSONB, "postgresql"), comment="核心卖点数组")
    source_url = Column(String(500), comment="来源URL")
    source_platform = Column(String(20), comment="来源平台：1688/alibaba/manual")
    status = Column(String(20), default="draft", comment="状态：draft/processing/ready/published")
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    # 关联关系
    store = relationship("Store", backref="products")
    skus = relationship("SKU", back_populates="product", cascade="all, delete-orphan")
    titles = relationship("Title", back_populates="product", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Product(id={self.id}, spu='{self.spu}', title='{self.title_cn}')>"

    # 查询优化索引
    __table_args__ = (
        Index("ix_products_status", "status"),
        Index("ix_products_category", "category"),
        Index("ix_products_created_at", "created_at"),
    )
