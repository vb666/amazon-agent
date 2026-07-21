"""
店铺管理接口
"""

from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.security import get_current_user
from app.core.exceptions import NotFoundError, DuplicateError, BusinessLogicError
from app.models.user import User
from app.models.store import Store
from app.schemas.common import ResponseModel, success_response
from app.schemas.store import StoreCreate, StoreUpdate, StoreResponse

router = APIRouter()


@router.get(
    "",
    response_model=ResponseModel,
    summary="获取店铺列表",
    description="查询所有已配置的 Amazon 店铺",
)
async def get_stores(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取店铺列表"""
    result = await db.execute(select(Store).order_by(Store.created_at.desc()))
    stores = result.scalars().all()
    return success_response(data=[StoreResponse.from_orm(s) for s in stores])


@router.post(
    "",
    response_model=ResponseModel,
    summary="创建店铺",
    description="添加新的 Amazon 店铺配置，Seller ID + 站点不能重复",
)
async def create_store(
    store_data: StoreCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """创建店铺"""
    # 检查 seller_id 是否重复
    existing = await db.execute(
        select(Store).where(
            Store.seller_id == store_data.seller_id,
            Store.marketplace == store_data.marketplace
        )
    )
    if existing.scalar_one_or_none():
        raise DuplicateError("该站点已存在相同 Seller ID")
    
    store = Store(**store_data.dict())
    db.add(store)
    await db.flush()
    await db.refresh(store)
    await db.commit()  # 显式提交事务
    return success_response(data=StoreResponse.from_orm(store))


@router.get(
    "/{store_id}",
    response_model=ResponseModel,
    summary="获取店铺详情",
    description="根据店铺 ID 获取完整店铺信息",
)
async def get_store(
    store_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取店铺详情"""
    result = await db.execute(select(Store).where(Store.id == store_id))
    store = result.scalar_one_or_none()
    if not store:
        raise NotFoundError("店铺")
    return success_response(data=StoreResponse.from_orm(store))


@router.put(
    "/{store_id}",
    response_model=ResponseModel,
    summary="更新店铺",
    description="更新店铺配置信息",
)
async def update_store(
    store_id: int,
    store_data: StoreUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """更新店铺"""
    result = await db.execute(select(Store).where(Store.id == store_id))
    store = result.scalar_one_or_none()
    if not store:
        raise NotFoundError("店铺")

    update_data = store_data.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(store, key, value)

    await db.flush()
    await db.refresh(store)
    return success_response(data=StoreResponse.from_orm(store))


@router.delete(
    "/{store_id}",
    response_model=ResponseModel,
    summary="删除店铺",
    description="删除指定店铺配置",
)
async def delete_store(
    store_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """删除店铺"""
    result = await db.execute(select(Store).where(Store.id == store_id))
    store = result.scalar_one_or_none()
    if not store:
        raise NotFoundError("店铺")

    await db.delete(store)
    return success_response(message="删除成功")


@router.post(
    "/{store_id}/test",
    response_model=ResponseModel,
    summary="测试店铺连接",
    description="测试 Amazon API 连接是否正常",
)
async def test_store_connection(
    store_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """测试店铺连接"""
    result = await db.execute(select(Store).where(Store.id == store_id))
    store = result.scalar_one_or_none()
    if not store:
        raise NotFoundError("店铺")

    raise BusinessLogicError(
        message="Amazon 店铺连接测试尚未接入，未执行真实验证",
        code=501,
    )
