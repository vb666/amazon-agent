"""
静态文件服务 - 用于访问生成的图片
"""

import os
import re
from pathlib import Path
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.core.config import settings

router = APIRouter()

# 图片生成目录
GENERATED_IMAGES_DIR = Path(settings.GENERATED_IMAGES_DIR)


def _validate_filename(filename: str) -> str:
    """验证文件名，防止路径遍历攻击"""
    # Strip any directory components
    filename = os.path.basename(filename)
    # Only allow alphanumeric, hyphens, underscores, dots
    if not re.match(r'^[\w\-.]+\.\w{1,10}$', filename):
        raise HTTPException(status_code=400, detail="无效的文件名")
    # Block hidden files and double extensions
    if filename.startswith('.') or '..' in filename:
        raise HTTPException(status_code=400, detail="无效的文件名")
    return filename


@router.get("/images/file/{filename}")
async def get_generated_image(filename: str):
    """获取生成的图片"""
    safe_filename = _validate_filename(filename)
    filepath = (GENERATED_IMAGES_DIR / safe_filename).resolve()

    # Ensure resolved path is still within the allowed directory
    try:
        filepath.relative_to(GENERATED_IMAGES_DIR.resolve())
    except ValueError:
        raise HTTPException(status_code=403, detail="访问被拒绝")

    if not filepath.exists():
        raise HTTPException(status_code=404, detail="图片不存在")

    return FileResponse(str(filepath), media_type="image/png")


@router.get("/images/list")
async def list_generated_images():
    """列出所有生成的图片"""
    if not GENERATED_IMAGES_DIR.exists():
        return {"images": []}

    images = []
    for f in GENERATED_IMAGES_DIR.glob("*.png"):
        images.append({
            "filename": f.name,
            "size": f.stat().st_size,
            "created": f.stat().st_ctime,
        })

    return {"images": sorted(images, key=lambda x: x["created"], reverse=True)}
