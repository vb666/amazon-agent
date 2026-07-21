"""
SKU 模型
"""

from sqlalchemy import Column, BigInteger, String, Integer, Numeric, TIMESTAMP, ForeignKey, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base
from app.models.types import BIGINT_PK


class SKU(Base):
    """商品 SKU 变体表"""
    
    __tablename__ = "skus"
    
    id = Column(BIGINT_PK, primary_key=True, autoincrement=True)
    product_id = Column(BigInteger, ForeignKey("products.id"), nullable=False, comment="所属商品")
    sku = Column(String(50), unique=True, nullable=False, comment="SKU编码")
    color = Column(String(50), comment="颜色")
    size = Column(String(50), comment="尺寸")
    material = Column(String(50), comment="材质")
    style = Column(String(50), comment="风格")
    price = Column(Numeric(10, 2), comment="售价（美元）")
    cost = Column(Numeric(10, 2), comment="成本（人民币）")
    shipping_cost = Column(Numeric(10, 2), comment="运费")
    profit_margin = Column(Numeric(5, 2), comment="利润率")
    stock = Column(Integer, default=0, comment="库存数量")
    fba_stock = Column(Integer, default=0, comment="FBA库存")
    upc = Column(String(20), comment="UPC码")
    ean = Column(String(20), comment="EAN码")
    weight = Column(Numeric(10, 3), comment="重量（kg）")
    length = Column(Numeric(10, 2), comment="长（cm）")
    width = Column(Numeric(10, 2), comment="宽（cm）")
    height = Column(Numeric(10, 2), comment="高（cm）")
    status = Column(String(20), default="active", comment="状态：active/inactive")
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    # 关联关系
    product = relationship("Product", back_populates="skus")
    images = relationship("Image", back_populates="sku", cascade="all, delete-orphan")
    listings = relationship("Listing", back_populates="sku", cascade="all, delete-orphan")
    monitors = relationship("Monitor", back_populates="sku", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<SKU(id={self.id}, sku='{self.sku}')>"

    # 查询优化索引
    __table_args__ = (
        Index("ix_skus_product_id", "product_id"),
        Index("ix_skus_stock", "stock"),
    )
