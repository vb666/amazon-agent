"""
关键词管理接口
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, Query, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from loguru import logger

from app.core.database import get_db
from app.core.security import get_current_user, require_role
from app.core.exceptions import NotFoundError
from app.models.user import User
from app.models.keyword import Keyword
from app.schemas.common import ResponseModel, success_response, paginated_response
from app.schemas.import_data import ImportResult, ImportError, KeywordImportRow, ImportPreview
from app.utils.export import create_csv_response, generate_csv_filename
from app.utils.import_utils import (
    parse_import_file,
    read_upload_file,
    map_columns,
    validate_import_data,
    get_column_preview,
)

router = APIRouter()


@router.get(
    "",
    response_model=ResponseModel,
    summary="获取关键词列表",
    description="分页查询关键词库，支持按品类/来源筛选",
)
async def get_keywords(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    category: Optional[str] = None,
    source: Optional[str] = None,
    keyword: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取关键词列表"""
    query = select(Keyword)

    # 筛选条件
    if category:
        query = query.where(Keyword.category == category)
    if source:
        query = query.where(Keyword.source == source)
    if keyword:
        query = query.where(Keyword.word.ilike(f"%{keyword}%"))

    # 计算总数
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar()

    # 分页
    query = query.order_by(Keyword.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    keywords = result.scalars().all()

    return paginated_response(
        items=[
            {
                "id": k.id,
                "word": k.word,
                "search_volume": k.search_volume,
                "competition": k.competition,
                "cpc": float(k.cpc) if k.cpc else None,
                "category": k.category,
                "source": k.source,
                "created_at": str(k.created_at) if k.created_at else None,
            }
            for k in keywords
        ],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post(
    "",
    response_model=ResponseModel,
    summary="创建关键词",
    description="添加单个关键词到库中",
)
async def create_keyword(
    word: str,
    search_volume: Optional[int] = None,
    competition: Optional[str] = None,
    cpc: Optional[float] = None,
    category: Optional[str] = None,
    source: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin", "operator")),
):
    """创建关键词"""
    keyword = Keyword(
        word=word,
        search_volume=search_volume,
        competition=competition,
        cpc=cpc,
        category=category,
        source=source or "manual",
    )
    db.add(keyword)
    await db.flush()
    await db.refresh(keyword)
    await db.commit()

    logger.info("Keyword created: word={word}, user_id={user_id}", word=word, user_id=current_user.id)
    return success_response(data={
        "id": keyword.id,
        "word": keyword.word,
        "search_volume": keyword.search_volume,
        "competition": keyword.competition,
        "cpc": float(keyword.cpc) if keyword.cpc else None,
        "category": keyword.category,
        "source": keyword.source,
    })


@router.get("/export")
async def export_keywords(
    category: Optional[str] = None,
    format: str = Query("csv", pattern="^(csv|json)$"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """导出关键词数据为 CSV"""
    query = select(Keyword)

    if category:
        query = query.where(Keyword.category == category)

    query = query.order_by(Keyword.created_at.desc())
    result = await db.execute(query)
    keywords = result.scalars().all()

    headers = ["关键词", "月搜索量", "竞争度", "CPC出价", "品类", "来源"]
    rows = [
        [
            k.word or "",
            str(k.search_volume) if k.search_volume else "",
            k.competition or "",
            str(k.cpc) if k.cpc else "",
            k.category or "",
            k.source or "",
        ]
        for k in keywords
    ]

    filename = generate_csv_filename("keywords")
    return create_csv_response(headers=headers, rows=rows, filename=filename)


@router.post("/import/preview")
async def preview_import(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
):
    """预览导入文件内容，返回前5行数据和列名映射建议"""
    try:
        content = await read_upload_file(file)
        raw_data = parse_import_file(file, content)

        if not raw_data:
            return ResponseModel(
                code=400,
                message="文件为空或格式不正确",
                data=None,
            )

        # 获取列名预览
        preview = get_column_preview(raw_data, max_rows=5)

        # 生成建议的列名映射
        from app.utils.import_utils import COLUMN_MAPPINGS
        suggested = {}
        for header in preview["headers"]:
            mapping = COLUMN_MAPPINGS.get("keywords", {})
            if header in mapping:
                suggested[header] = mapping[header]
            else:
                normalized = header.strip().lower()
                for key, field in mapping.items():
                    if key.strip().lower() == normalized:
                        suggested[header] = field
                        break

        return ResponseModel(data=ImportPreview(
            headers=preview["headers"],
            preview_rows=preview["preview_rows"],
            total_rows=preview["total_rows"],
            suggested_mapping=suggested if suggested else None,
        ))

    except ValueError as e:
        return ResponseModel(code=400, message=str(e), data=None)
    except Exception as e:
        logger.error(f"Keywords import preview failed: {e}")
        return ResponseModel(code=500, message="文件解析失败", data=None)


@router.post("/import")
async def import_keywords(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin", "operator")),
):
    """从 CSV/Excel 文件导入关键词数据"""
    try:
        content = await read_upload_file(file)
        raw_data = parse_import_file(file, content)

        if not raw_data:
            return ResponseModel(
                code=400,
                message="文件为空或格式不正确",
                data=None,
            )

        # 列名映射
        mapped_data = map_columns(raw_data, "keywords")

        # 数据验证
        valid_rows, validation_errors = validate_import_data(
            mapped_data,
            KeywordImportRow,
            required_fields=["word"],  # 关键词是必填
        )

        if not valid_rows:
            return ResponseModel(
                code=400,
                message="没有有效的数据行",
                data=ImportResult(
                    total=len(raw_data),
                    success=0,
                    failed=len(raw_data),
                    errors=[ImportError(**e) for e in validation_errors[:50]],
                ),
            )

        # 批量导入
        success_count = 0
        import_errors = list(validation_errors)

        for i, row in enumerate(valid_rows):
            try:
                # 设置默认来源
                if "source" not in row or not row["source"]:
                    row["source"] = "import"

                # 创建关键词记录
                keyword = Keyword(**row)
                db.add(keyword)
                success_count += 1

            except Exception as e:
                row_num = row.get("__row_number__", i + 1)
                import_errors.append({
                    "row": row_num,
                    "field": "",
                    "message": f"导入失败: {str(e)}",
                })

        # 提交事务
        if success_count > 0:
            await db.commit()

        result = ImportResult(
            total=len(raw_data),
            success=success_count,
            failed=len(raw_data) - success_count,
            errors=[ImportError(**e) for e in import_errors[:50]],
        )

        logger.info(
            "Keywords import completed: user_id={user_id}, total={total}, success={success}, failed={failed}",
            user_id=current_user.id,
            total=result.total,
            success=result.success,
            failed=result.failed,
        )

        return ResponseModel(
            message=f"导入完成: 成功 {result.success} 条，失败 {result.failed} 条",
            data=result,
        )

    except ValueError as e:
        return ResponseModel(code=400, message=str(e), data=None)
    except Exception as e:
        logger.error(f"Keywords import failed: {e}")
        await db.rollback()
        return ResponseModel(code=500, message="导入失败，请稍后重试", data=None)


@router.delete(
    "/{keyword_id}",
    response_model=ResponseModel,
    summary="删除关键词",
    description="删除指定关键词，需要 admin 或 operator 角色",
)
async def delete_keyword(
    keyword_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin", "operator")),
):
    """删除关键词"""
    result = await db.execute(select(Keyword).where(Keyword.id == keyword_id))
    keyword = result.scalar_one_or_none()
    if not keyword:
        raise NotFoundError("关键词")

    await db.delete(keyword)
    logger.info(
        "Keyword deleted: keyword_id={keyword_id}, word={word}, user_id={user_id}",
        keyword_id=keyword_id, word=keyword.word, user_id=current_user.id,
    )
    return success_response(message="删除成功")
