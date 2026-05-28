"""
监控 Schema
"""

from typing import List, Optional
from pydantic import BaseModel, Field
from datetime import datetime


class MonitorSummary(BaseModel):
    """监控摘要"""
    total_skus: int = Field(0, description="总SKU数")
    low_stock: int = Field(0, description="低库存数")
    price_alerts: int = Field(0, description="价格告警数")
    negative_reviews: int = Field(0, description="差评数")


class RecentActivity(BaseModel):
    """最近活动"""
    id: int
    type: str
    description: str
    created_at: datetime


class InventoryTrendItem(BaseModel):
    """库存趋势项"""
    date: str
    total_stock: int
    fba_stock: int


class CategoryDistribution(BaseModel):
    """类目分布"""
    category: str
    count: int


class ListingStatusDistribution(BaseModel):
    """上架状态分布"""
    status: str
    count: int


class MonitorDashboard(BaseModel):
    """监控看板数据"""
    summary: MonitorSummary
    recent_activity: List[RecentActivity] = Field(default_factory=list, description="最近活动")
    inventory_trend: List[InventoryTrendItem] = Field(default_factory=list, description="库存趋势")
    category_distribution: List[CategoryDistribution] = Field(default_factory=list, description="类目分布")
    listing_status_distribution: List[ListingStatusDistribution] = Field(default_factory=list, description="上架状态分布")
    price_comparison: Optional[List[dict]] = Field(None, description="价格对比")
    review_summary: Optional[dict] = Field(None, description="评价汇总")


class DashboardSummary(BaseModel):
    """Dashboard 汇总数据"""
    total_products: int = Field(0, description="总商品数")
    total_skus: int = Field(0, description="总SKU数")
    active_listings: int = Field(0, description="活跃上架数")
    pending_reviews: int = Field(0, description="待审核数")
    total_keywords: int = Field(0, description="关键词总数")
    total_images: int = Field(0, description="图片总数")
    active_pipelines: int = Field(0, description="进行中的流水线数")
    low_stock_skus: int = Field(0, description="低库存SKU数")
    price_alerts: int = Field(0, description="价格告警数")
    negative_reviews: int = Field(0, description="差评数")


class MonitorAlert(BaseModel):
    """监控告警"""
    id: int
    sku_id: int
    type: str
    value: Optional[dict]
    is_alerted: bool
    alerted_at: Optional[datetime]
    status: str = "active"
    acknowledged_at: Optional[datetime] = None
    dismissed_at: Optional[datetime] = None
    escalated_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class MonitorSettingRequest(BaseModel):
    """监控设置请求"""
    sku_id: int = Field(..., description="SKU ID")
    inventory_threshold: Optional[int] = Field(None, description="库存告警阈值")
    price_change_threshold: Optional[float] = Field(None, description="价格变动阈值（%）")
    review_alert_rating: Optional[int] = Field(None, description="评价告警星级")
