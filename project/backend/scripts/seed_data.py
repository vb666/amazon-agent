"""
Amazon 跨境电商智能运营 Agent - 种子数据脚本
==============================================
使用方法: cd project/backend && python scripts/seed_data.py
功能: 向数据库填充真实感的演示数据
"""

import sys
import os
import asyncio
import random
from datetime import datetime, timedelta
from decimal import Decimal

# 将 backend 目录加入 Python 路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select, func, text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

# 导入应用配置和模型
from app.core.config import settings
from app.models.store import Store
from app.models.product import Product
from app.models.sku import SKU
from app.models.title import Title
from app.models.listing import Listing
from app.models.monitor import Monitor
from app.models.keyword import Keyword


# ============================================================
# 辅助函数
# ============================================================

def progress(step: str, msg: str):
    """打印进度信息"""
    print(f"  [{step}] {msg}")


def random_date(days_ago: int = 90) -> datetime:
    """生成过去 N 天内的随机日期"""
    delta = timedelta(days=random.randint(1, days_ago), hours=random.randint(0, 23))
    return datetime.now() - delta


def random_asin() -> str:
    """生成随机 ASIN (B0 + 8位字母数字)"""
    chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    return "B0" + "".join(random.choices(chars, k=8))


def random_upc() -> str:
    """生成随机 12 位 UPC"""
    return "".join([str(random.randint(0, 9)) for _ in range(12)])


def random_ean() -> str:
    """生成随机 13 位 EAN"""
    return "".join([str(random.randint(0, 9)) for _ in range(13)])


# ============================================================
# 种子数据定义
# ============================================================

STORES_DATA = [
    {
        "name": "BrightHome US",
        "marketplace": "US",
        "seller_id": "A3EXAMPLE001US",
        "api_key": "AKIAIOSFODNN7EXAMPLE",
        "api_secret": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
        "refresh_token": "Atzr|IwEBIExampleTokenUS",
        "status": "active",
    },
    {
        "name": "BrightHome UK",
        "marketplace": "UK",
        "seller_id": "A3EXAMPLE002UK",
        "api_key": "EXAMPLE_API_KEY_UK_002",
        "api_secret": "EXAMPLE_API_SECRET_UK_002",
        "refresh_token": "EXAMPLE_REFRESH_TOKEN_UK_002",
        "status": "active",
    },
    {
        "name": "BrightHome DE",
        "marketplace": "DE",
        "seller_id": "A3EXAMPLE003DE",
        "api_key": "EXAMPLE_API_KEY_DE_003",
        "api_secret": "EXAMPLE_API_SECRET_DE_003",
        "refresh_token": "EXAMPLE_REFRESH_TOKEN_DE_003",
        "status": "active",
    },
]

# 10 个产品: 家居厨房类目
PRODUCTS_DATA = [
    {
        "spu": "BH-HK-001",
        "title_cn": "304不锈钢真空保温杯 500ml 便携水杯",
        "title_en": "304 Stainless Steel Vacuum Insulated Water Bottle 500ml BPA Free Leak Proof Travel Mug for Hot & Cold Drinks",
        "category": "家居厨房",
        "sub_category": "水杯/水壶",
        "brand": "BrightHome",
        "description": "采用304不锈钢内胆，真空隔热技术，保温12小时/保冷24小时。防漏锁扣设计，食品级硅胶密封圈。",
        "selling_points": ["304不锈钢内胆", "真空隔热12小时", "防漏锁扣设计", "BPA Free", "500ml大容量"],
        "source_platform": "1688",
        "store_idx": 0,  # US store
        "skus": [
            {"color": "经典黑", "size": "500ml", "price": 24.99, "cost": 45.00, "shipping": 5.50, "weight": 0.350, "stock": 500, "fba": 200},
            {"color": "玫瑰金", "size": "500ml", "price": 26.99, "cost": 48.00, "shipping": 5.50, "weight": 0.350, "stock": 300, "fba": 150},
            {"color": "薄荷绿", "size": "350ml", "price": 22.99, "cost": 38.00, "shipping": 4.80, "weight": 0.280, "stock": 200, "fba": 80},
        ],
    },
    {
        "spu": "BH-HK-002",
        "title_cn": "可折叠硅胶厨房沥水篮 耐高温洗菜盆",
        "title_en": "Collapsible Silicone Kitchen Colander Strainer BPA Free Heat Resistant Folding Drainer for Pasta Vegetables Fruits",
        "category": "家居厨房",
        "sub_category": "厨房收纳/沥水",
        "brand": "BrightHome",
        "description": "食品级硅胶材质，耐高温230°C。可折叠设计，节省空间。多孔沥水设计，排水快速。",
        "selling_points": ["食品级硅胶", "耐高温230°C", "可折叠节省空间", "多孔快速沥水", "易清洗"],
        "source_platform": "1688",
        "store_idx": 0,
        "skus": [
            {"color": "绿色", "size": "大号", "price": 16.99, "cost": 22.00, "shipping": 4.20, "weight": 0.420, "stock": 800, "fba": 350},
            {"color": "灰色", "size": "大号", "price": 16.99, "cost": 22.00, "shipping": 4.20, "weight": 0.420, "stock": 600, "fba": 280},
            {"color": "粉色", "size": "小号", "price": 13.99, "cost": 18.00, "shipping": 3.50, "weight": 0.300, "stock": 400, "fba": 120},
        ],
    },
    {
        "spu": "BH-HK-003",
        "title_cn": "天然竹制砧板套装 三件套 抗菌防霉切菜板",
        "title_en": "Natural Bamboo Cutting Board Set of 3 with Juice Groove Antibacterial Chopping Board for Kitchen Meat Vegetables",
        "category": "家居厨房",
        "sub_category": "刀具/砧板",
        "brand": "BrightHome",
        "description": "天然竹材，抗菌防霉。三种尺寸满足不同需求，带汁水槽设计，防滑脚垫。",
        "selling_points": ["天然竹材抗菌防霉", "三种尺寸套装", "带汁水槽防溢出", "防滑脚垫", "易保养"],
        "source_platform": "1688",
        "store_idx": 0,
        "skus": [
            {"color": "原木色", "size": "三件套", "price": 29.99, "cost": 52.00, "shipping": 8.00, "weight": 1.800, "stock": 350, "fba": 150},
            {"color": "碳化色", "size": "三件套", "price": 32.99, "cost": 58.00, "shipping": 8.00, "weight": 1.850, "stock": 200, "fba": 100},
        ],
    },
    {
        "spu": "BH-HK-004",
        "title_cn": "不锈钢旋转调料架 厨房台面收纳架",
        "title_en": "Stainless Steel Rotating Spice Rack Organizer 360 Degree Lazy Susan Kitchen Countertop Condiment Storage Holder",
        "category": "家居厨房",
        "sub_category": "厨房收纳",
        "brand": "BrightHome",
        "description": "304不锈钢材质，360度旋转设计，多层收纳。适合各种瓶装调料，稳固不摇晃。",
        "selling_points": ["304不锈钢不生锈", "360度旋转取用方便", "多层大容量收纳", "稳固防滑底座", "免安装"],
        "source_platform": "alibaba",
        "store_idx": 1,  # UK store
        "skus": [
            {"color": "银色", "size": "双层", "price": 28.99, "cost": 42.00, "shipping": 7.50, "weight": 1.200, "stock": 250, "fba": 100},
            {"color": "黑色", "size": "双层", "price": 28.99, "cost": 42.00, "shipping": 7.50, "weight": 1.200, "stock": 180, "fba": 80},
            {"color": "银色", "size": "三层", "price": 38.99, "cost": 60.00, "shipping": 9.00, "weight": 1.800, "stock": 150, "fba": 60},
        ],
    },
    {
        "spu": "BH-HK-005",
        "title_cn": "食品级硅胶烘焙模具套装 12连马芬蛋糕模",
        "title_en": "Food Grade Silicone Baking Mold Set 12 Cup Muffin Pan Non-Stick Cupcake Tray BPA Free Oven Dishwasher Safe",
        "category": "家居厨房",
        "sub_category": "烘焙工具",
        "brand": "BrightHome",
        "description": "食品级铂金硅胶，耐温-40°C~230°C。不粘涂层易脱模，可进洗碗机。赠送食谱册。",
        "selling_points": ["食品级铂金硅胶", "耐温-40°C至230°C", "不粘易脱模", "可进洗碗机", "赠送食谱"],
        "source_platform": "1688",
        "store_idx": 0,
        "skus": [
            {"color": "红色", "size": "12连", "price": 14.99, "cost": 18.00, "shipping": 3.80, "weight": 0.380, "stock": 1000, "fba": 450},
            {"color": "蓝色", "size": "12连", "price": 14.99, "cost": 18.00, "shipping": 3.80, "weight": 0.380, "stock": 800, "fba": 350},
            {"color": "粉色", "size": "6连", "price": 9.99, "cost": 12.00, "shipping": 2.80, "weight": 0.220, "stock": 600, "fba": 250},
        ],
    },
    {
        "spu": "BH-HK-006",
        "title_cn": "高精度厨房电子秤 食物称量秤 烘焙秤",
        "title_en": "Digital Kitchen Food Scale High Precision 0.1g to 5kg Stainless Steel Electronic Cooking Baking Scale with LCD Display",
        "category": "家居厨房",
        "sub_category": "厨房小电器",
        "brand": "BrightHome",
        "description": "高精度传感器，精度0.1g。不锈钢秤面易清洁，大屏LCD显示，自动关机省电。",
        "selling_points": ["精度0.1g高灵敏", "量程5kg满足需求", "不锈钢秤面易清洁", "大屏LCD清晰可读", "自动关机省电"],
        "source_platform": "1688",
        "store_idx": 1,
        "skus": [
            {"color": "银色", "size": "标准版", "price": 18.99, "cost": 28.00, "shipping": 4.50, "weight": 0.450, "stock": 400, "fba": 180},
            {"color": "黑色", "size": "标准版", "price": 18.99, "cost": 28.00, "shipping": 4.50, "weight": 0.450, "stock": 350, "fba": 160},
            {"color": "白色", "size": "带碗版", "price": 24.99, "cost": 38.00, "shipping": 5.80, "weight": 0.680, "stock": 200, "fba": 90},
        ],
    },
    {
        "spu": "BH-HK-007",
        "title_cn": "不锈钢调料罐套装 磁吸盖 密封防潮",
        "title_en": "Stainless Steel Spice Jar Set 8 Pack with Magnetic Lid Airtight Seasoning Storage Containers with Labels Spoon",
        "category": "家居厨房",
        "sub_category": "调料收纳",
        "brand": "BrightHome",
        "description": "304不锈钢罐体，磁吸翻盖设计，硅胶密封圈防潮。附送标签贴纸和小勺。",
        "selling_points": ["304不锈钢耐用", "磁吸翻盖方便", "硅胶密封防潮", "附送标签和小勺", "8罐套装"],
        "source_platform": "alibaba",
        "store_idx": 2,  # DE store
        "skus": [
            {"color": "银色", "size": "8罐套装", "price": 32.99, "cost": 48.00, "shipping": 6.50, "weight": 0.950, "stock": 300, "fba": 120},
            {"color": "黑色", "size": "8罐套装", "price": 34.99, "cost": 50.00, "shipping": 6.50, "weight": 0.950, "stock": 250, "fba": 100},
        ],
    },
    {
        "spu": "BH-HK-008",
        "title_cn": "硅胶厨具套装 12件 耐高温不伤锅",
        "title_en": "Silicone Cooking Utensils Set 12 Piece Heat Resistant Non-Stick Kitchen Spatula Turner Tongs Whisk BPA Free with Holder",
        "category": "家居厨房",
        "sub_category": "厨具/炊具",
        "brand": "BrightHome",
        "description": "食品级硅胶头+尼龙芯，耐高温230°C。不伤不粘锅涂层，木纹手柄防烫。含收纳架。",
        "selling_points": ["食品级硅胶安全", "耐高温230°C", "不伤不粘锅涂层", "木纹手柄防烫", "12件含收纳架"],
        "source_platform": "1688",
        "store_idx": 0,
        "skus": [
            {"color": "米白色", "size": "12件套", "price": 29.99, "cost": 42.00, "shipping": 6.00, "weight": 1.100, "stock": 500, "fba": 220},
            {"color": "灰色", "size": "12件套", "price": 29.99, "cost": 42.00, "shipping": 6.00, "weight": 1.100, "stock": 400, "fba": 180},
        ],
    },
    {
        "spu": "BH-HK-009",
        "title_cn": "带盖折叠收纳箱 大容量衣物整理箱",
        "title_en": "Foldable Storage Box with Lid Large Capacity Fabric Closet Organizer Bin Container for Clothes Toys Blanket",
        "category": "家居厨房",
        "sub_category": "收纳整理",
        "brand": "BrightHome",
        "description": "优质无纺布+硬纸板支撑，可折叠设计。透明视窗方便查找，双拉链开合。",
        "selling_points": ["优质无纺布材质", "可折叠节省空间", "透明视窗方便查找", "双拉链大开口", "大容量收纳"],
        "source_platform": "1688",
        "store_idx": 2,
        "skus": [
            {"color": "灰色", "size": "大号(3件套)", "price": 22.99, "cost": 32.00, "shipping": 5.50, "weight": 0.900, "stock": 600, "fba": 280},
            {"color": "米色", "size": "大号(3件套)", "price": 22.99, "cost": 32.00, "shipping": 5.50, "weight": 0.900, "stock": 500, "fba": 240},
            {"color": "蓝色", "size": "中号(3件套)", "price": 18.99, "cost": 26.00, "shipping": 4.50, "weight": 0.650, "stock": 400, "fba": 180},
        ],
    },
    {
        "spu": "BH-HK-010",
        "title_cn": "不锈钢保温饭盒 三层便当盒 上班族带饭",
        "title_en": "Stainless Steel Insulated Lunch Box 3-Tier Bento Box Food Container with Bag Leak Proof for Adults Kids School Office",
        "category": "家居厨房",
        "sub_category": "饭盒/便当盒",
        "brand": "BrightHome",
        "description": "304不锈钢三层设计，真空隔热保温。配备便携袋，密封防漏。适合上班族和学生。",
        "selling_points": ["304不锈钢安全", "三层分格不串味", "真空隔热保温", "配备便携袋", "密封防漏设计"],
        "source_platform": "alibaba",
        "store_idx": 1,
        "skus": [
            {"color": "粉色", "size": "三层标准", "price": 35.99, "cost": 55.00, "shipping": 7.00, "weight": 0.850, "stock": 250, "fba": 100},
            {"color": "蓝色", "size": "三层标准", "price": 35.99, "cost": 55.00, "shipping": 7.00, "weight": 0.850, "stock": 200, "fba": 80},
            {"color": "绿色", "size": "两层迷你", "price": 28.99, "cost": 42.00, "shipping": 5.80, "weight": 0.650, "stock": 180, "fba": 70},
        ],
    },
]

# 多版本标题数据 (每个产品 2-3 个标题版本)
TITLES_DATA = {
    "BH-HK-001": [
        {"content": "304 Stainless Steel Vacuum Insulated Water Bottle 500ml BPA Free Leak Proof Travel Mug for Hot & Cold Drinks", "language": "en", "score": 8.5, "source": "claude", "is_used": True},
        {"content": "Premium Stainless Steel Thermos Flask 500ml - Keeps Drinks Hot 12h Cold 24h - BPA Free Sports Water Bottle", "language": "en", "score": 7.8, "source": "gpt4", "is_used": False},
        {"content": "Vacuum Insulated Stainless Steel Water Bottle 500ml - Double Wall Leak Proof Travel Coffee Mug for Gym Office", "language": "en", "score": 8.2, "source": "claude", "is_used": False},
    ],
    "BH-HK-002": [
        {"content": "Collapsible Silicone Kitchen Colander Strainer BPA Free Heat Resistant Folding Drainer for Pasta Vegetables Fruits", "language": "en", "score": 8.8, "source": "claude", "is_used": True},
        {"content": "Foldable Silicone Colander - BPA Free Heat Resistant Kitchen Strainer for Pasta, Vegetables - Space Saving Design", "language": "en", "score": 7.5, "source": "gpt4", "is_used": False},
    ],
    "BH-HK-003": [
        {"content": "Natural Bamboo Cutting Board Set of 3 with Juice Groove Antibacterial Chopping Board for Kitchen Meat Vegetables", "language": "en", "score": 9.0, "source": "claude", "is_used": True},
        {"content": "Bamboo Cutting Board Set - 3 Piece Wooden Chopping Board with Juice Groove - Antibacterial Kitchen Cutting Boards", "language": "en", "score": 8.1, "source": "manual", "is_used": False},
    ],
    "BH-HK-004": [
        {"content": "Stainless Steel Rotating Spice Rack Organizer 360 Degree Lazy Susan Kitchen Countertop Condiment Storage Holder", "language": "en", "score": 8.3, "source": "claude", "is_used": True},
        {"content": "360 Rotating Spice Rack - Stainless Steel Kitchen Countertop Organizer for Spices Jars Condiments Storage", "language": "en", "score": 7.9, "source": "gpt4", "is_used": False},
    ],
    "BH-HK-005": [
        {"content": "Food Grade Silicone Baking Mold Set 12 Cup Muffin Pan Non-Stick Cupcake Tray BPA Free Oven Dishwasher Safe", "language": "en", "score": 8.7, "source": "claude", "is_used": True},
        {"content": "Silicone Muffin Pan 12 Cup - BPA Free Non-Stick Baking Tray for Cupcakes Brownies - Oven & Dishwasher Safe", "language": "en", "score": 8.0, "source": "gpt4", "is_used": False},
    ],
    "BH-HK-006": [
        {"content": "Digital Kitchen Food Scale High Precision 0.1g to 5kg Stainless Steel Electronic Cooking Baking Scale with LCD Display", "language": "en", "score": 8.6, "source": "claude", "is_used": True},
        {"content": "Kitchen Digital Scale 5kg/0.1g - Stainless Steel Food Weighing Scale for Baking Cooking - Large LCD Display", "language": "en", "score": 7.7, "source": "gpt4", "is_used": False},
        {"content": "Precision Kitchen Scale 0.1g to 5kg - Electronic Food Scale with Stainless Steel Platform - Cooking Baking Measuring", "language": "en", "score": 8.0, "source": "claude", "is_used": False},
    ],
    "BH-HK-007": [
        {"content": "Stainless Steel Spice Jar Set 8 Pack with Magnetic Lid Airtight Seasoning Storage Containers with Labels Spoon", "language": "en", "score": 8.4, "source": "claude", "is_used": True},
        {"content": "Spice Jar Set 8 Pack Stainless Steel - Airtight Magnetic Lid Seasoning Containers with Labels and Measuring Spoons", "language": "en", "score": 7.6, "source": "manual", "is_used": False},
    ],
    "BH-HK-008": [
        {"content": "Silicone Cooking Utensils Set 12 Piece Heat Resistant Non-Stick Kitchen Spatula Turner Tongs Whisk BPA Free with Holder", "language": "en", "score": 8.9, "source": "claude", "is_used": True},
        {"content": "12 Piece Silicone Kitchen Utensil Set - Heat Resistant Cooking Spatulas with Wooden Handles and Holder Rack", "language": "en", "score": 8.3, "source": "gpt4", "is_used": False},
    ],
    "BH-HK-009": [
        {"content": "Foldable Storage Box with Lid Large Capacity Fabric Closet Organizer Bin Container for Clothes Toys Blanket", "language": "en", "score": 8.1, "source": "claude", "is_used": True},
        {"content": "Storage Box with Lid Foldable - Large Fabric Organizer Bins for Closet Clothes Toys - 3 Pack Stackable Containers", "language": "en", "score": 7.4, "source": "gpt4", "is_used": False},
    ],
    "BH-HK-010": [
        {"content": "Stainless Steel Insulated Lunch Box 3-Tier Bento Box Food Container with Bag Leak Proof for Adults Kids School Office", "language": "en", "score": 8.5, "source": "claude", "is_used": True},
        {"content": "Insulated Lunch Container 3-Tier - Stainless Steel Bento Box with Carrying Bag - Leak Proof for Adults Office School", "language": "en", "score": 7.8, "source": "gpt4", "is_used": False},
    ],
}

KEYWORDS_DATA = [
    # 家居厨房通用关键词
    {"word": "insulated water bottle", "search_volume": 185000, "competition": "high", "cpc": 1.25, "category": "家居厨房", "source": "helium10"},
    {"word": "stainless steel tumbler", "search_volume": 120000, "competition": "high", "cpc": 1.10, "category": "家居厨房", "source": "helium10"},
    {"word": "silicone kitchen utensils set", "search_volume": 95000, "competition": "medium", "cpc": 0.95, "category": "家居厨房", "source": "helium10"},
    {"word": "bamboo cutting board", "search_volume": 82000, "competition": "medium", "cpc": 0.88, "category": "家居厨房", "source": "helium10"},
    {"word": "collapsible colander", "search_volume": 45000, "competition": "low", "cpc": 0.62, "category": "家居厨房", "source": "helium10"},
    {"word": "spice rack organizer", "search_volume": 78000, "competition": "medium", "cpc": 0.92, "category": "家居厨房", "source": "helium10"},
    {"word": "silicone baking mold", "search_volume": 55000, "competition": "low", "cpc": 0.58, "category": "家居厨房", "source": "helium10"},
    {"word": "kitchen digital scale", "search_volume": 110000, "competition": "high", "cpc": 1.05, "category": "家居厨房", "source": "helium10"},
    {"word": "spice jar set", "search_volume": 62000, "competition": "medium", "cpc": 0.78, "category": "家居厨房", "source": "helium10"},
    {"word": "foldable storage box", "search_volume": 48000, "competition": "low", "cpc": 0.55, "category": "家居厨房", "source": "helium10"},
    {"word": "insulated lunch box", "search_volume": 72000, "competition": "medium", "cpc": 0.85, "category": "家居厨房", "source": "helium10"},
    {"word": "bento box adults", "search_volume": 88000, "competition": "medium", "cpc": 0.90, "category": "家居厨房", "source": "helium10"},
    {"word": "vacuum water bottle 500ml", "search_volume": 35000, "competition": "low", "cpc": 0.48, "category": "家居厨房", "source": "junglescout"},
    {"word": "kitchen cooking utensils", "search_volume": 130000, "competition": "high", "cpc": 1.15, "category": "家居厨房", "source": "helium10"},
    {"word": "food grade silicone", "search_volume": 42000, "competition": "low", "cpc": 0.52, "category": "家居厨房", "source": "junglescout"},
    {"word": "BPA free water bottle", "search_volume": 68000, "competition": "medium", "cpc": 0.82, "category": "家居厨房", "source": "helium10"},
    {"word": "rotating lazy susan", "search_volume": 38000, "competition": "low", "cpc": 0.58, "category": "家居厨房", "source": "junglescout"},
    {"word": "muffin pan silicone", "search_volume": 41000, "competition": "low", "cpc": 0.50, "category": "家居厨房", "source": "helium10"},
    {"word": "storage organizer bins", "search_volume": 92000, "competition": "high", "cpc": 1.02, "category": "家居厨房", "source": "helium10"},
    {"word": "kitchen scale digital", "search_volume": 75000, "competition": "medium", "cpc": 0.88, "category": "家居厨房", "source": "junglescout"},
    {"word": "heat resistant spatula", "search_volume": 33000, "competition": "low", "cpc": 0.45, "category": "家居厨房", "source": "helium10"},
    {"word": "leak proof lunch container", "search_volume": 28000, "competition": "low", "cpc": 0.42, "category": "家居厨房", "source": "junglescout"},
    {"word": "portable coffee mug", "search_volume": 58000, "competition": "medium", "cpc": 0.75, "category": "家居厨房", "source": "helium10"},
    {"word": "seasoning storage containers", "search_volume": 25000, "competition": "low", "cpc": 0.38, "category": "家居厨房", "source": "junglescout"},
    {"word": "chopping board set", "search_volume": 36000, "competition": "medium", "cpc": 0.65, "category": "家居厨房", "source": "helium10"},
]


# ============================================================
# 主逻辑
# ============================================================

async def check_and_create_tables(session: AsyncSession):
    """检查并创建缺失的表"""
    from app.core.database import Base, engine

    progress("INIT", "检查并创建数据库表...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    progress("INIT", "数据库表就绪")


async def check_data_exists(session: AsyncSession) -> bool:
    """检查是否已有数据"""
    result = await session.execute(select(func.count(Store.id)))
    count = result.scalar()
    return count > 0


async def seed_stores(session: AsyncSession) -> dict:
    """创建店铺数据"""
    progress("1/7", "创建店铺数据...")
    store_map = {}

    for data in STORES_DATA:
        store = Store(**data)
        session.add(store)
        await session.flush()
        store_map[data["marketplace"]] = store.id
        progress("1/7", f"  + 店铺: {data['name']} ({data['marketplace']}) -> ID={store.id}")

    return store_map


async def seed_products(session: AsyncSession, store_map: dict) -> dict:
    """创建产品数据"""
    progress("2/7", "创建产品数据...")
    product_map = {}

    for data in PRODUCTS_DATA:
        store_id = store_map[STORES_DATA[data["store_idx"]]["marketplace"]]
        product = Product(
            store_id=store_id,
            spu=data["spu"],
            title_cn=data["title_cn"],
            title_en=data["title_en"],
            category=data["category"],
            sub_category=data["sub_category"],
            brand=data["brand"],
            description=data["description"],
            selling_points=data["selling_points"],
            source_platform=data["source_platform"],
            status="ready",
            created_at=random_date(60),
        )
        session.add(product)
        await session.flush()
        product_map[data["spu"]] = product.id
        progress("2/7", f"  + 产品: {data['title_cn']} -> ID={product.id}")

    return product_map


async def seed_skus(session: AsyncSession, product_map: dict) -> dict:
    """创建 SKU 数据"""
    progress("3/7", "创建 SKU 数据...")
    sku_map = {}  # spu -> list of (sku_id, sku_code)

    sku_counter = 1
    for data in PRODUCTS_DATA:
        spu = data["spu"]
        product_id = product_map[spu]
        sku_list = []

        for sku_data in data["skus"]:
            sku_code = f"BH-SKU-{sku_counter:04d}"
            margin = round(((float(sku_data["price"]) - float(sku_data["cost"]) / 7.2 - float(sku_data["shipping"])) / float(sku_data["price"])) * 100, 2)

            sku = SKU(
                product_id=product_id,
                sku=sku_code,
                color=sku_data["color"],
                size=sku_data["size"],
                price=Decimal(str(sku_data["price"])),
                cost=Decimal(str(sku_data["cost"])),
                shipping_cost=Decimal(str(sku_data["shipping"])),
                profit_margin=Decimal(str(margin)),
                stock=sku_data["stock"],
                fba_stock=sku_data["fba"],
                upc=random_upc(),
                ean=random_ean(),
                weight=Decimal(str(sku_data["weight"])),
                length=Decimal(str(round(random.uniform(15, 40), 2))),
                width=Decimal(str(round(random.uniform(10, 30), 2))),
                height=Decimal(str(round(random.uniform(5, 20), 2))),
                status="active",
                created_at=random_date(50),
            )
            session.add(sku)
            await session.flush()
            sku_list.append((sku.id, sku_code))
            progress("3/7", f"  + SKU: {sku_code} ({sku_data['color']}/{sku_data['size']}) -> ID={sku.id}")
            sku_counter += 1

        sku_map[spu] = sku_list

    return sku_map


async def seed_titles(session: AsyncSession, product_map: dict) -> dict:
    """创建标题版本数据"""
    progress("4/7", "创建标题版本数据...")
    title_map = {}  # spu -> list of title_ids

    for spu, titles in TITLES_DATA.items():
        product_id = product_map[spu]
        title_ids = []

        for idx, t in enumerate(titles, 1):
            title = Title(
                product_id=product_id,
                content=t["content"],
                language=t["language"],
                version=idx,
                score=Decimal(str(t["score"])),
                keywords=[kw for kw in t["content"].lower().split() if len(kw) > 3][:8],
                source=t["source"],
                is_used=t["is_used"],
                created_at=random_date(40),
            )
            session.add(title)
            await session.flush()
            title_ids.append(title.id)
            used_mark = " [USED]" if t["is_used"] else ""
            progress("4/7", f"  + 标题 v{idx} (score={t['score']}) -> ID={title.id}{used_mark}")

        title_map[spu] = title_ids

    return title_map


async def seed_listings(session: AsyncSession, sku_map: dict, title_map: dict):
    """创建上架记录数据"""
    progress("5/7", "创建上架记录数据...")

    listing_statuses = ["draft", "pending_review", "approved", "publishing", "published", "failed"]
    status_weights = [0.15, 0.15, 0.15, 0.10, 0.35, 0.10]

    for spu, sku_list in sku_map.items():
        title_ids = title_map.get(spu, [])

        for sku_id, sku_code in sku_list:
            status = random.choices(listing_statuses, weights=status_weights, k=1)[0]
            title_id = random.choice(title_ids) if title_ids else None

            created = random_date(45)
            reviewed = None
            published = None
            asin = None
            amazon_url = None
            review_note = None
            error_msg = None

            if status in ("pending_review", "approved", "publishing", "published", "failed"):
                reviewed = created + timedelta(days=random.randint(1, 3))
                review_note = random.choice([
                    "标题优化到位，主图质量良好",
                    "建议增加A+页面内容",
                    "关键词覆盖全面，可以发布",
                    "图片分辨率需要提升",
                    "卖点描述可以更具体",
                ])

            if status == "published":
                published = reviewed + timedelta(days=random.randint(1, 5)) if reviewed else None
                asin = random_asin()
                amazon_url = f"https://www.amazon.com/dp/{asin}"

            if status == "failed":
                error_msg = random.choice([
                    "Amazon API rate limit exceeded, please retry later",
                    "Invalid product category mapping",
                    "Image upload failed: file too large",
                    "Missing required attribute: bullet_point",
                ])

            listing = Listing(
                sku_id=sku_id,
                title_id=title_id,
                status=status,
                review_note=review_note,
                reviewer_id=random.choice([1, 2, 3]) if reviewed else None,
                reviewed_at=reviewed,
                amazon_asin=asin,
                amazon_url=amazon_url,
                published_at=published,
                error_message=error_msg,
                retry_count=random.randint(0, 3) if status == "failed" else 0,
                created_at=created,
            )
            session.add(listing)
            progress("5/7", f"  + Listing: {sku_code} -> status={status}" + (f" ASIN={asin}" if asin else ""))


async def seed_monitors(session: AsyncSession, sku_map: dict):
    """创建监控记录数据"""
    progress("6/7", "创建监控记录数据...")

    monitor_count = 0
    for spu, sku_list in sku_map.items():
        for sku_id, sku_code in sku_list:
            # 库存监控
            inventory_alert = random.random() < 0.3  # 30% 概率触发告警
            monitor_inv = Monitor(
                sku_id=sku_id,
                type="inventory",
                value={"current_stock": random.randint(10, 500), "fba_stock": random.randint(5, 200), "daily_velocity": round(random.uniform(2, 30), 1)},
                threshold={"min_stock": 50, "min_fba": 30, "alert_days": 7},
                is_alerted=inventory_alert,
                alerted_at=datetime.now() - timedelta(hours=random.randint(1, 48)) if inventory_alert else None,
                status="active" if not inventory_alert else random.choice(["active", "acknowledged"]),
                created_at=random_date(30),
            )
            session.add(monitor_inv)
            monitor_count += 1

            # 价格监控
            price_alert = random.random() < 0.2
            monitor_price = Monitor(
                sku_id=sku_id,
                type="price",
                value={"current_price": round(random.uniform(15, 50), 2), "competitor_avg": round(random.uniform(14, 48), 2), "price_rank": random.randint(1, 20)},
                threshold={"max_drop_pct": 10, "min_margin_pct": 20},
                is_alerted=price_alert,
                alerted_at=datetime.now() - timedelta(hours=random.randint(1, 72)) if price_alert else None,
                status="active" if not price_alert else random.choice(["active", "acknowledged", "escalated"]),
                created_at=random_date(30),
            )
            session.add(monitor_price)
            monitor_count += 1

            # 评论监控
            review_alert = random.random() < 0.15
            monitor_review = Monitor(
                sku_id=sku_id,
                type="review",
                value={"avg_rating": round(random.uniform(3.5, 5.0), 1), "total_reviews": random.randint(5, 500), "recent_1star": random.randint(0, 5)},
                threshold={"min_rating": 4.0, "max_1star_daily": 2},
                is_alerted=review_alert,
                alerted_at=datetime.now() - timedelta(hours=random.randint(1, 24)) if review_alert else None,
                status="active" if not review_alert else "escalated",
                created_at=random_date(15),
            )
            session.add(monitor_review)
            monitor_count += 1

    await session.flush()
    progress("6/7", f"  + 共创建 {monitor_count} 条监控记录")


async def seed_keywords(session: AsyncSession):
    """创建关键词数据"""
    progress("7/7", "创建关键词数据...")

    for kw_data in KEYWORDS_DATA:
        keyword = Keyword(
            word=kw_data["word"],
            search_volume=kw_data["search_volume"],
            competition=kw_data["competition"],
            cpc=Decimal(str(kw_data["cpc"])),
            category=kw_data["category"],
            source=kw_data["source"],
            created_at=random_date(60),
        )
        session.add(keyword)

    await session.flush()
    progress("7/7", f"  + 共创建 {len(KEYWORDS_DATA)} 个关键词")


async def run_seed():
    """执行种子数据填充"""
    print("\n" + "=" * 60)
    print("  Amazon 跨境电商智能运营 Agent - 种子数据填充")
    print("=" * 60)

    # 导入数据库引擎（使用应用的配置）
    from app.core.database import engine, async_session_factory

    async with async_session_factory() as session:
        try:
            # 确保表存在
            await check_and_create_tables(session)

            # 检查是否已有数据
            if await check_data_exists(session):
                print("\n  [WARNING] 数据库中已有数据!")
                if "--force" in sys.argv:
                    answer = "y"
                else:
                    answer = input("  是否清空现有数据并重新填充? (y/N): ").strip().lower()
                if answer != "y":
                    print("  操作已取消。")
                    return
                # 清空数据（按外键依赖顺序）
                progress("CLEAN", "清空现有数据...")
                await session.execute(text("DELETE FROM pipeline_stages"))
                await session.execute(text("DELETE FROM pipelines"))
                await session.execute(text("DELETE FROM monitors"))
                await session.execute(text("DELETE FROM listings"))
                await session.execute(text("DELETE FROM titles"))
                await session.execute(text("DELETE FROM images"))
                await session.execute(text("DELETE FROM skus"))
                await session.execute(text("DELETE FROM products"))
                await session.execute(text("DELETE FROM stores"))
                await session.execute(text("DELETE FROM keywords"))
                await session.execute(text("DELETE FROM system_settings"))
                await session.commit()
                progress("CLEAN", "数据已清空")

            # 按顺序填充数据
            print("\n  开始填充数据...\n")

            store_map = await seed_stores(session)
            await session.commit()

            product_map = await seed_products(session, store_map)
            await session.commit()

            sku_map = await seed_skus(session, product_map)
            await session.commit()

            title_map = await seed_titles(session, product_map)
            await session.commit()

            await seed_listings(session, sku_map, title_map)
            await session.commit()

            await seed_monitors(session, sku_map)
            await session.commit()

            await seed_keywords(session)
            await session.commit()

            # 统计
            print("\n" + "=" * 60)
            print("  数据填充完成!")
            print("=" * 60)
            stats = [
                ("店铺 (stores)", len(STORES_DATA)),
                ("产品 (products)", len(PRODUCTS_DATA)),
                ("SKU (skus)", sum(len(d["skus"]) for d in PRODUCTS_DATA)),
                ("标题 (titles)", sum(len(v) for v in TITLES_DATA.values())),
                ("上架记录 (listings)", sum(len(v) for v in sku_map.values())),
                ("监控记录 (monitors)", sum(len(v) for v in sku_map.values()) * 3),
                ("关键词 (keywords)", len(KEYWORDS_DATA)),
            ]
            for name, count in stats:
                print(f"    {name}: {count}")
            print()

        except Exception as e:
            print(f"\n  [ERROR] 数据填充失败: {e}")
            await session.rollback()
            raise


if __name__ == "__main__":
    asyncio.run(run_seed())
