"""
1688 登录 API - 简化版
"""

import asyncio
import json
import subprocess
import os
import time
from pathlib import Path
from fastapi import APIRouter, Depends
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.common import ResponseModel, success_response

router = APIRouter()

COOKIE_FILE = Path("f:/ai-demo/agent/utils/crawlers/cookies_1688.json")
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PROFILE_DIR = Path("f:/ai-demo/agent/chrome_profile/1688")


@router.post(
    "/login-1688",
    response_model=ResponseModel,
    summary="打开 Chrome 登录 1688",
    description="启动独立 Chrome 实例打开 1688 登录页，用户手动登录后保存 Cookie",
)
async def login_1688(current_user: User = Depends(get_current_user)):
    """
    打开 Chrome 登录 1688

    用户在真实 Chrome 中登录，登录成功后自动保存 Cookie
    """
    try:
        if not os.path.exists(CHROME_EXE):
            return ResponseModel(code=500, message="未找到 Chrome 浏览器")

        # 创建独立的 Chrome 配置目录
        PROFILE_DIR.mkdir(parents=True, exist_ok=True)

        # 启动 Chrome 打开 1688 登录页（不走代理）
        subprocess.Popen([
            CHROME_EXE,
            f"--user-data-dir={PROFILE_DIR}",
            "https://login.1688.com/member/signin.htm",
        ])

        return success_response(data={
            "success": True,
            "message": "已打开 Chrome，请登录 1688。登录成功后回来点击'已登录'",
        })

    except Exception as e:
        return ResponseModel(code=500, message=f"打开浏览器失败: {str(e)}")


@router.post(
    "/confirm-login-1688",
    response_model=ResponseModel,
    summary="确认 1688 登录",
    description="用户登录后点击确认，从 Chrome 配置中读取并保存 1688 Cookie",
)
async def confirm_login_1688(current_user: User = Depends(get_current_user)):
    """
    确认登录成功，从 Chrome 配置中读取 Cookie
    """
    try:
        import sqlite3
        import shutil

        cookie_db = PROFILE_DIR / "Default" / "Network" / "Cookies"
        if not cookie_db.exists():
            return ResponseModel(code=404, message="未找到 Cookie 文件，请先登录")

        # 复制避免锁冲突
        temp_db = PROFILE_DIR / "Cookies_copy.db"
        shutil.copy2(str(cookie_db), str(temp_db))

        conn = sqlite3.connect(str(temp_db))
        cursor = conn.cursor()

        # 读取 1688 相关 Cookie
        cursor.execute("""
            SELECT name, value, host_key, path, is_secure, is_httponly
            FROM cookies
            WHERE host_key LIKE '%1688.com%' OR host_key LIKE '%alibaba.com%'
        """)

        cookies = []
        for row in cursor.fetchall():
            name, value, host, path, secure, httponly = row
            cookies.append({
                "name": name,
                "value": value,
                "domain": host,
                "path": path,
                "secure": bool(secure),
                "httpOnly": bool(httponly),
            })

        conn.close()
        temp_db.unlink(missing_ok=True)

        # 保存
        COOKIE_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(COOKIE_FILE, "w", encoding="utf-8") as f:
            json.dump(cookies, f, ensure_ascii=False, indent=2)

        return success_response(data={
            "success": True,
            "message": f"登录成功，保存了 {len(cookies)} 个 Cookie",
            "cookie_count": len(cookies),
        })

    except Exception as e:
        return ResponseModel(code=500, message=f"读取 Cookie 失败: {str(e)}")


@router.get(
    "/status-1688",
    response_model=ResponseModel,
    summary="检查 1688 登录状态",
    description="检查是否有有效的 1688 Cookie",
)
async def check_1688_status(current_user: User = Depends(get_current_user)):
    """检查 1688 登录状态"""
    if COOKIE_FILE.exists():
        with open(COOKIE_FILE, "r", encoding="utf-8") as f:
            cookies = json.load(f)
        return success_response(data={"logged_in": True, "cookie_count": len(cookies)})
    return success_response(data={"logged_in": False, "cookie_count": 0})
