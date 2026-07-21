"""
店铺模型
"""

from sqlalchemy import Column, String, Text, TIMESTAMP
from sqlalchemy.sql import func

from app.core.database import Base
from app.models.types import BIGINT_PK


class Store(Base):
    """Amazon 店铺配置表"""
    
    __tablename__ = "stores"
    
    id = Column(BIGINT_PK, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False, comment="店铺名称")
    marketplace = Column(String(20), nullable=False, default="US", comment="站点：US/UK/DE/JP")
    seller_id = Column(String(50), nullable=False, comment="Amazon Seller ID")
    api_key = Column(Text, comment="API Key")
    api_secret = Column(Text, comment="API Secret")
    refresh_token = Column(Text, comment="Refresh Token")
    status = Column(String(20), default="active", comment="状态：active/inactive/suspended")
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    def __repr__(self):
        return f"<Store(id={self.id}, name='{self.name}', marketplace='{self.marketplace}')>"
