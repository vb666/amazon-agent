"""
认证接口
"""

from fastapi import APIRouter, Body, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from loguru import logger

from app.core.database import get_db
from app.core.exceptions import AuthenticationError, AuthorizationError, ValidationError
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_access_token,
    get_current_user,
)
from app.models.user import User
from app.schemas.common import ResponseModel, success_response

router = APIRouter()


class LoginRequest(BaseModel):
    """登录请求体"""
    username: str = Field(..., min_length=1, max_length=50, description="用户名")
    password: str = Field(..., min_length=1, max_length=128, description="密码")


class RefreshRequest(BaseModel):
    """刷新令牌请求体"""
    refresh_token: str = Field(..., description="刷新令牌")


class ChangePasswordRequest(BaseModel):
    """修改密码请求体"""
    old_password: str = Field(..., min_length=1, max_length=128, description="当前密码")
    new_password: str = Field(..., min_length=8, max_length=128, description="新密码（至少8位）")


async def _ensure_default_admin(db: AsyncSession):
    """如果用户表为空，自动创建默认管理员账号 admin/admin123"""
    count_result = await db.execute(select(User).limit(1))
    if count_result.scalar_one_or_none() is None:
        admin = User(
            username="admin",
            password_hash=hash_password("admin123"),
            role="admin",
        )
        db.add(admin)
        await db.commit()
        logger.warning(
            "Default admin account created (admin/admin123). "
            "CHANGE THE PASSWORD IMMEDIATELY in production."
        )


@router.post(
    "/login",
    response_model=ResponseModel,
    summary="用户登录",
    description="使用用户名密码登录，返回 access_token 和 refresh_token。首次登录自动创建默认管理员。",
)
async def login(
    request: Request,
    body: LoginRequest = Body(...),
    db: AsyncSession = Depends(get_db),
):
    """
    用户登录

    首次登录时若无用户会自动创建默认管理员 admin/admin123。
    """
    client_ip = request.client.host if request.client else "unknown"
    username = body.username
    password = body.password

    # 首次自动建默认管理员
    await _ensure_default_admin(db)

    result = await db.execute(select(User).where(User.username == username))
    user = result.scalar_one_or_none()

    if user is None or not verify_password(password, user.password_hash):
        logger.warning(
            "Login failed: username={username}, ip={ip}, reason=invalid_credentials",
            username=username, ip=client_ip,
        )
        raise AuthenticationError(message="用户名或密码错误")

    if not user.is_active:
        logger.warning(
            "Login failed: username={username}, ip={ip}, reason=account_disabled",
            username=username, ip=client_ip,
        )
        raise AuthorizationError(message="用户已被停用")

    token = create_access_token(data={"sub": str(user.id), "role": user.role})
    refresh = create_refresh_token(data={"sub": str(user.id), "role": user.role})
    logger.info(
        "Login success: user_id={user_id}, username={username}, ip={ip}",
        user_id=user.id, username=username, ip=client_ip,
    )

    # Warn if using default admin password
    must_change = (user.username == "admin" and verify_password("admin123", user.password_hash))

    return success_response(
        data={
            "access_token": token,
            "refresh_token": refresh,
            "token_type": "bearer",
            "expires_in": 86400,
            "must_change_password": must_change,
        }
    )


@router.post(
    "/refresh",
    response_model=ResponseModel,
    summary="刷新访问令牌",
    description="使用 refresh_token 获取新的 access_token 和 refresh_token",
)
async def refresh_token(
    request: Request,
    body: RefreshRequest = Body(...),
    db: AsyncSession = Depends(get_db),
):
    """
    刷新访问令牌

    - **refresh_token**: 当前的刷新令牌（通过请求体传递，避免泄露到日志）
    """
    try:
        payload = decode_access_token(body.refresh_token)
        token_type = payload.get("type")
        if token_type != "refresh":
            raise AuthenticationError(message="无效的刷新令牌")
        user_id = payload.get("sub")
        if user_id is None:
            raise AuthenticationError(message="无法验证凭据")
        # Verify user still exists and is active
        result = await db.execute(select(User).where(User.id == int(user_id)))
        user = result.scalar_one_or_none()
        if user is None:
            raise AuthenticationError(message="用户不存在")
        if not user.is_active:
            raise AuthorizationError(message="用户已被停用")
        new_access_token = create_access_token(data={"sub": user_id, "role": user.role})
        new_refresh_token = create_refresh_token(data={"sub": user_id, "role": user.role})
        return success_response(
            data={
                "access_token": new_access_token,
                "refresh_token": new_refresh_token,
                "token_type": "bearer",
                "expires_in": 86400,
            }
        )
    except (AuthenticationError, AuthorizationError):
        raise
    except Exception:
        raise AuthenticationError(message="无法验证凭据")


@router.post("/change-password", response_model=ResponseModel)
async def change_password(
    request: Request,
    body: ChangePasswordRequest = Body(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """修改当前用户密码"""
    if not verify_password(body.old_password, current_user.password_hash):
        raise ValidationError(message="当前密码错误")

    if len(body.new_password) < 8:
        raise ValidationError(errors={"new_password": "新密码至少需要8个字符"})

    current_user.password_hash = hash_password(body.new_password)
    await db.commit()

    client_ip = request.client.host if request.client else "unknown"
    logger.info(
        "Password changed: user_id={user_id}, ip={ip}",
        user_id=current_user.id, ip=client_ip,
    )
    return success_response(message="密码修改成功")


@router.get("/me", response_model=ResponseModel)
async def get_me(
    current_user: User = Depends(get_current_user),
):
    """获取当前用户信息"""
    from app.schemas.user import UserResponse

    return success_response(data=UserResponse.from_orm(current_user))
