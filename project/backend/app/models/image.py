"""
图片模型
"""

from sqlalchemy import Column, BigInteger, String, Integer, TIMESTAMP, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base
from app.models.types import BIGINT_PK


class Image(Base):
    """商品图片表"""
    
    __tablename__ = "images"
    
    id = Column(BIGINT_PK, primary_key=True, autoincrement=True)
    sku_id = Column(BigInteger, ForeignKey("skus.id"), nullable=False, comment="所属SKU")
    type = Column(String(20), nullable=False, comment="图片类型：main/scene/info/size/a_plus")
    url = Column(String(500), nullable=False, comment="图片URL")
    template_id = Column(String(50), comment="使用的模板ID")
    sort_order = Column(Integer, default=0, comment="排序顺序")
    width = Column(Integer, comment="宽度")
    height = Column(Integer, comment="高度")
    file_size = Column(Integer, comment="文件大小（字节）")
    status = Column(String(20), default="active", comment="状态：active/inactive")
    created_at = Column(TIMESTAMP, server_default=func.now())
    
    # 关联关系
    sku = relationship("SKU", back_populates="images")
    
    def __repr__(self):
        return f"<Image(id={self.id}, type='{self.type}')>"
