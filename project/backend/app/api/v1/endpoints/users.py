"""
用户管理接口
"""

from fastapi import APIRouter, Body, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.core.security import get_current_user, require_role, hash_password
from app.core.exceptions import (
    BusinessLogicError,
    DuplicateError,
    NotFoundError,
    ValidationError,
)
from app.models.user import User
from app.schemas.common import ResponseModel, success_response, paginated_response
from app.schemas.user import UserCreate, UserUpdate, UserResponse, PasswordChange

router = APIRouter()


@router.get(
    "/me",
    response_model=ResponseModel,
    summary="获取当前用户信息",
    description="返回当前登录用户的详细信息",
)
async def get_me(current_user: User = Depends(get_current_user)):
    """获取当前用户信息"""
    return success_response(data=UserResponse.from_orm(current_user))


@router.put(
    "/me/password",
    response_model=ResponseModel,
    summary="修改密码",
    description="修改当前用户密码，需提供原密码验证",
)
async def change_password(
    body: PasswordChange = Body(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """修改当前用户密码"""
    from app.core.security import verify_password

    if not verify_password(body.old_password, current_user.password_hash):
        raise ValidationError(message="原密码错误")

    current_user.password_hash = hash_password(body.new_password)
    await db.flush()
    await db.commit()
    return success_response(message="密码修改成功")


@router.get(
    "",
    response_model=ResponseModel,
    summary="获取用户列表",
    description="分页查询用户列表，仅管理员可访问",
)
async def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
):
    """获取用户列表（仅管理员）"""
    count_query = select(func.count()).select_from(User)
    total = (await db.execute(count_query)).scalar()

    query = (
        select(User)
        .order_by(User.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    result = await db.execute(query)
    users = result.scalars().all()

    return paginated_response(
        items=[UserResponse.from_orm(u) for u in users],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post(
    "",
    response_model=ResponseModel,
    summary="创建用户",
    description="创建新用户，角色可选 admin/operator/viewer，仅管理员可操作",
)
async def create_user(
    user_data: UserCreate,
    current_user: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
):
    """创建用户（仅管理员）"""
    # 检查用户名是否重复
    existing = await db.execute(
        select(User).where(User.username == user_data.username)
    )
    if existing.scalar_one_or_none():
        raise DuplicateError(resource="用户名")

    if user_data.role not in ("admin", "operator", "viewer"):
        raise ValidationError(errors={"role": "无效的角色，可选: admin, operator, viewer"})

    user = User(
        username=user_data.username,
        password_hash=hash_password(user_data.password),
        email=user_data.email,
        role=user_data.role,
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)
    await db.commit()
    return success_response(data=UserResponse.from_orm(user))


@router.put(
    "/{user_id}",
    response_model=ResponseModel,
    summary="更新用户",
    description="更新用户角色/邮箱/状态，仅管理员可操作",
)
async def update_user(
    user_id: int,
    user_data: UserUpdate,
    current_user: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
):
    """更新用户（仅管理员）"""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise NotFoundError("用户")

    if user_data.role is not None:
        if user_data.role not in ("admin", "operator", "viewer"):
            raise ValidationError(errors={"role": "无效的角色，可选: admin, operator, viewer"})
        user.role = user_data.role

    if user_data.email is not None:
        user.email = user_data.email

    if user_data.is_active is not None:
        user.is_active = user_data.is_active

    await db.flush()
    await db.refresh(user)
    await db.commit()
    return success_response(data=UserResponse.from_orm(user))


@router.delete(
    "/{user_id}",
    response_model=ResponseModel,
    summary="删除用户",
    description="删除指定用户，不能删除自己，仅管理员可操作",
)
async def delete_user(
    user_id: int,
    current_user: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
):
    """删除用户（仅管理员）"""
    if user_id == current_user.id:
        raise BusinessLogicError(message="不能删除自己")

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise NotFoundError("用户")

    await db.delete(user)
    await db.commit()
    return success_response(message="删除成功")
