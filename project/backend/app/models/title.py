"""
标题模型
"""

from sqlalchemy import JSON, BigInteger, Boolean, Column, ForeignKey, Integer, Numeric, String, TIMESTAMP
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base
from app.models.types import BIGINT_PK


class Title(Base):
    """标题版本表"""
    
    __tablename__ = "titles"
    
    id = Column(BIGINT_PK, primary_key=True, autoincrement=True)
    product_id = Column(BigInteger, ForeignKey("products.id"), nullable=False, comment="所属商品")
    content = Column(String(500), nullable=False, comment="标题内容")
    language = Column(String(10), default="en", comment="语言：en/de/fr/ja")
    version = Column(Integer, default=1, comment="版本号")
    score = Column(Numeric(3, 1), comment="AI评分（1-10）")
    keywords = Column(JSON().with_variant(JSONB, "postgresql"), comment="包含的关键词数组")
    source = Column(String(20), comment="生成来源：claude/gpt4/manual")
    is_used = Column(Boolean, default=False, comment="是否已选用")
    created_at = Column(TIMESTAMP, server_default=func.now())
    
    # 关联关系
    product = relationship("Product", back_populates="titles")
    listings = relationship("Listing", back_populates="title")
    
    def __repr__(self):
        return f"<Title(id={self.id}, score={self.score}, is_used={self.is_used})>"
