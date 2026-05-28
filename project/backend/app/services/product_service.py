"""
商品服务
"""

from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from loguru import logger

from app.models.product import Product
from app.models.sku import SKU


class ProductService:
    """商品服务"""
    
    @staticmethod
    async def create_product(db: AsyncSession, product_data: dict) -> Product:
        """创建商品"""
        product = Product(**product_data)
        db.add(product)
        await db.flush()
        await db.refresh(product)
        logger.info(f"创建商品: {product.id}")
        return product
    
    @staticmethod
    async def get_product(db: AsyncSession, product_id: int) -> Optional[Product]:
        """获取商品"""
        result = await db.execute(select(Product).where(Product.id == product_id))
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_products(
        db: AsyncSession,
        page: int = 1,
        page_size: int = 20,
        status: Optional[str] = None,
        category: Optional[str] = None
    ) -> tuple[List[Product], int]:
        """获取商品列表"""
        query = select(Product)
        
        if status:
            query = query.where(Product.status == status)
        if category:
            query = query.where(Product.category == category)
        
        # 计算总数
        from sqlalchemy import func
        count_query = select(func.count()).select_from(query.subquery())
        total = (await db.execute(count_query)).scalar()
        
        # 分页查询
        query = query.order_by(Product.created_at.desc())
        query = query.offset((page - 1) * page_size).limit(page_size)
        result = await db.execute(query)
        products = result.scalars().all()
        
        return products, total
    
    @staticmethod
    async def update_product(db: AsyncSession, product_id: int, update_data: dict) -> Optional[Product]:
        """更新商品"""
        product = await ProductService.get_product(db, product_id)
        if not product:
            return None
        
        for key, value in update_data.items():
            setattr(product, key, value)
        
        await db.flush()
        await db.refresh(product)
        return product
    
    @staticmethod
    async def delete_product(db: AsyncSession, product_id: int) -> bool:
        """删除商品"""
        product = await ProductService.get_product(db, product_id)
        if not product:
            return False
        
        await db.delete(product)
        return True
    
    @staticmethod
    async def create_sku(db: AsyncSession, product_id: int, sku_data: dict) -> SKU:
        """创建 SKU"""
        sku = SKU(product_id=product_id, **sku_data)
        db.add(sku)
        await db.flush()
        await db.refresh(sku)
        return sku
    
    @staticmethod
    async def get_skus(db: AsyncSession, product_id: int) -> List[SKU]:
        """获取商品 SKU 列表"""
        result = await db.execute(
            select(SKU).where(SKU.product_id == product_id)
        )
        return result.scalars().all()
