"""
图片模板模型
"""

from sqlalchemy import JSON, Boolean, Column, String, TIMESTAMP
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func

from app.core.database import Base


class ImageTemplate(Base):
    """图片模板表"""
    
    __tablename__ = "image_templates"
    
    id = Column(String(50), primary_key=True, comment="模板ID")
    name = Column(String(100), nullable=False, comment="模板名称")
    type = Column(String(20), nullable=False, comment="类型：main/scene/info/size/a_plus")
    category = Column(String(50), comment="品类")
    config = Column(JSON().with_variant(JSONB, "postgresql"), nullable=False, comment="模板配置")
    preview_url = Column(String(500), comment="预览图URL")
    is_builtin = Column(Boolean, default=True, comment="是否内置模板")
    created_at = Column(TIMESTAMP, server_default=func.now())
    
    def __repr__(self):
        return f"<ImageTemplate(id='{self.id}', name='{self.name}')>"
