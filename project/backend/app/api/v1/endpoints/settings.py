"""
系统设置接口
"""

import json
from fastapi import APIRouter, Body, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.security import get_current_user, require_role
from app.core.exceptions import BusinessLogicError
from app.models.user import User
from app.models.settings import SystemSettings
from app.schemas.common import ResponseModel, success_response
from app.schemas.settings import SettingsData, AITestRequest

router = APIRouter()


@router.get(
    "/{category}",
    response_model=ResponseModel,
    summary="获取系统设置",
    description="按类别获取系统设置（如 ai/general/notification），仅管理员",
)
async def get_settings(
    category: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    """获取指定类别的设置"""
    result = await db.execute(
        select(SystemSettings).where(SystemSettings.category == category)
    )
    settings_row = result.scalar_one_or_none()
    if not settings_row:
        return success_response(data={})
    data = json.loads(settings_row.data) if settings_row.data else {}
    return success_response(data=data)


@router.put(
    "/{category}",
    response_model=ResponseModel,
    summary="保存系统设置",
    description="保存指定类别的系统设置，不存在则创建，仅管理员",
)
async def save_settings(
    category: str,
    body: SettingsData = Body(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    """保存指定类别的设置"""
    result = await db.execute(
        select(SystemSettings).where(SystemSettings.category == category)
    )
    settings_row = result.scalar_one_or_none()

    if settings_row:
        settings_row.data = json.dumps(body.data, ensure_ascii=False)
    else:
        settings_row = SystemSettings(
            category=category,
            data=json.dumps(body.data, ensure_ascii=False)
        )
        db.add(settings_row)

    await db.flush()
    await db.refresh(settings_row)
    await db.commit()
    return success_response(message="设置已保存", data=json.loads(settings_row.data))


@router.delete(
    "/{category}",
    response_model=ResponseModel,
    summary="重置系统设置",
    description="删除指定类别的设置记录，仅管理员",
)
async def reset_settings(
    category: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    """重置指定类别的设置"""
    result = await db.execute(
        select(SystemSettings).where(SystemSettings.category == category)
    )
    settings_row = result.scalar_one_or_none()
    if settings_row:
        await db.delete(settings_row)
        await db.commit()
    return success_response(message="设置已重置", data={})


@router.post(
    "/test-ai",
    response_model=ResponseModel,
    summary="测试 AI 服务连接",
    description="测试 MiMo/OpenAI/Claude 等 AI 服务的 API 连通性，仅管理员",
)
async def test_ai_connection(
    body: AITestRequest = Body(...),
    current_user: User = Depends(require_role("admin")),
):
    """测试 AI 服务连接"""
    import httpx

    try:
        if body.provider == "mimo":
            base_url = body.api_base or "https://platform.xiaomimimo.com/v1"
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.get(
                    f"{base_url}/models",
                    headers={"Authorization": f"Bearer {body.api_key}"}
                )
                if resp.status_code == 200:
                    return success_response(data={"success": True, "message": "MiMo 连接成功"})
                return success_response(data={"success": False, "message": f"连接失败: HTTP {resp.status_code}"})

        elif body.provider == "openai":
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.get(
                    "https://api.openai.com/v1/models",
                    headers={"Authorization": f"Bearer {body.api_key}"}
                )
                if resp.status_code == 200:
                    return success_response(data={"success": True, "message": "OpenAI 连接成功"})
                return success_response(data={"success": False, "message": f"连接失败: HTTP {resp.status_code}"})

        elif body.provider == "claude":
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.post(
                    "https://api.anthropic.com/v1/messages",
                    headers={
                        "x-api-key": body.api_key,
                        "anthropic-version": "2023-06-01",
                        "content-type": "application/json"
                    },
                    json={
                        "model": "claude-3-5-sonnet-20241022",
                        "max_tokens": 1,
                        "messages": [{"role": "user", "content": "ping"}]
                    }
                )
                if resp.status_code in (200, 400):
                    return success_response(data={"success": True, "message": "Claude 连接成功"})
                return success_response(data={"success": False, "message": f"连接失败: HTTP {resp.status_code}"})

        else:
            raise BusinessLogicError(message=f"不支持的 AI 服务商: {body.provider}")

    except httpx.ConnectError:
        return success_response(data={"success": False, "message": "网络连接失败，请检查网络"})
    except httpx.TimeoutException:
        return success_response(data={"success": False, "message": "连接超时"})
    except Exception as e:
        return success_response(data={"success": False, "message": f"测试失败: {str(e)}"})
