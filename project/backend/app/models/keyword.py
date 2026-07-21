"""
关键词模型
"""

from sqlalchemy import Column, String, Integer, Numeric, TIMESTAMP, Index
from sqlalchemy.sql import func

from app.core.database import Base
from app.models.types import BIGINT_PK


class Keyword(Base):
    """关键词库"""
    
    __tablename__ = "keywords"
    
    id = Column(BIGINT_PK, primary_key=True, autoincrement=True)
    word = Column(String(200), nullable=False, comment="关键词")
    search_volume = Column(Integer, comment="月搜索量")
    competition = Column(String(20), comment="竞争度：low/medium/high")
    cpc = Column(Numeric(10, 2), comment="CPC出价")
    category = Column(String(100), comment="品类")
    source = Column(String(20), comment="数据来源")
    created_at = Column(TIMESTAMP, server_default=func.now())
    
    def __repr__(self):
        return f"<Keyword(id={self.id}, word='{self.word}')>"

    # 查询优化索引
    __table_args__ = (
        Index("ix_keywords_category", "category"),
        Index("ix_keywords_search_volume", "search_volume"),
    )
