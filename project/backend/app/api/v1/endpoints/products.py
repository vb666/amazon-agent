"""
商品管理接口
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, Query, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.dialects.postgresql import insert as pg_insert

from loguru import logger

from app.core.database import get_db
from app.core.security import get_current_user, require_role
from app.core.exceptions import NotFoundError, BusinessLogicError
from app.models.user import User
from app.models.product import Product
from app.schemas.common import ResponseModel, TaskResponse, success_response, paginated_response
from app.schemas.product import ProductCreate, ProductUpdate, ProductResponse, CrawlRequest
from app.schemas.import_data import ImportResult, ImportError, ProductImportRow, ImportPreview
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
    summary="获取商品列表",
    description="分页查询商品列表，支持按状态/品类/关键词筛选",
)
async def get_products(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[str] = None,
    category: Optional[str] = None,
    keyword: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取商品列表"""
    query = select(Product)
    
    # 筛选条件
    if status:
        query = query.where(Product.status == status)
    if category:
        query = query.where(Product.category == category)
    if keyword:
        query = query.where(
            Product.title_cn.ilike(f"%{keyword}%") |
            Product.title_en.ilike(f"%{keyword}%")
        )
    
    # 计算总数
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar()
    
    # 分页
    query = query.order_by(Product.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    products = result.scalars().all()
    
    return paginated_response(
        items=[ProductResponse.from_orm(p) for p in products],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post(
    "",
    response_model=ResponseModel,
    summary="创建商品",
    description="创建新商品记录，需要 admin 或 operator 角色",
)
async def create_product(
    product_data: ProductCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin", "operator")),
):
    """创建商品"""
    product = Product(**product_data.dict())
    db.add(product)
    await db.flush()
    await db.refresh(product)
    await db.commit()  # 显式提交事务
    logger.info(
        "Product created: product_id={product_id}, spu={spu}, user_id={user_id}",
        product_id=product.id, spu=product.spu, user_id=current_user.id,
    )
    return success_response(data=ProductResponse.from_orm(product))


@router.get("/export")
async def export_products(
    status: Optional[str] = None,
    category: Optional[str] = None,
    format: str = Query("csv", pattern="^(csv|json)$"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """导出商品数据为 CSV"""
    query = select(Product)

    if status:
        query = query.where(Product.status == status)
    if category:
        query = query.where(Product.category == category)

    query = query.order_by(Product.created_at.desc())
    result = await db.execute(query)
    products = result.scalars().all()

    headers = ["ID", "SPU", "中文标题", "英文标题", "品类", "品牌", "状态", "创建时间"]
    rows = [
        [
            str(p.id),
            p.spu or "",
            p.title_cn or "",
            p.title_en or "",
            p.category or "",
            p.brand or "",
            p.status or "",
            str(p.created_at) if p.created_at else "",
        ]
        for p in products
    ]

    filename = generate_csv_filename("products")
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
            mapping = COLUMN_MAPPINGS.get("products", {})
            if header in mapping:
                suggested[header] = mapping[header]
            else:
                # 尝试模糊匹配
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
        logger.error(f"Import preview failed: {e}")
        return ResponseModel(code=500, message="文件解析失败", data=None)


@router.post("/import")
async def import_products(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin", "operator")),
):
    """从 CSV/Excel 文件导入商品数据"""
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
        mapped_data = map_columns(raw_data, "products")

        # 数据验证
        valid_rows, validation_errors = validate_import_data(
            mapped_data,
            ProductImportRow,
            required_fields=["title_cn"],  # 至少需要中文标题
        )

        if not valid_rows:
            return ResponseModel(
                code=400,
                message="没有有效的数据行",
                data=ImportResult(
                    total=len(raw_data),
                    success=0,
                    failed=len(raw_data),
                    errors=[ImportError(**e) for e in validation_errors[:50]],  # 最多返回50个错误
                ),
            )

        # 批量导入
        success_count = 0
        import_errors = list(validation_errors)  # 复制验证错误

        for i, row in enumerate(valid_rows):
            try:
                # 设置默认值
                if "store_id" not in row or row["store_id"] is None:
                    row["store_id"] = 1  # 默认店铺
                if "source_platform" not in row or not row["source_platform"]:
                    row["source_platform"] = "manual"

                # 创建商品记录
                product = Product(**row)
                db.add(product)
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
            "Products import completed: user_id={user_id}, total={total}, success={success}, failed={failed}",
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
        logger.error(f"Products import failed: {e}")
        await db.rollback()
        return ResponseModel(code=500, message="导入失败，请稍后重试", data=None)


@router.get(
    "/{product_id}",
    response_model=ResponseModel,
    summary="获取商品详情",
    description="根据商品 ID 获取完整商品信息",
)
async def get_product(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取商品详情"""
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    if not product:
        raise NotFoundError("商品")
    return success_response(data=ProductResponse.from_orm(product))


@router.put(
    "/{product_id}",
    response_model=ResponseModel,
    summary="更新商品",
    description="更新商品信息，需要 admin 或 operator 角色",
)
async def update_product(
    product_id: int,
    product_data: ProductUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin", "operator")),
):
    """更新商品"""
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    if not product:
        raise NotFoundError("商品")

    update_data = product_data.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(product, key, value)

    await db.flush()
    await db.refresh(product)
    logger.info(
        "Product updated: product_id={product_id}, fields={fields}, user_id={user_id}",
        product_id=product_id, fields=list(update_data.keys()), user_id=current_user.id,
    )
    return success_response(data=ProductResponse.from_orm(product))


@router.delete(
    "/{product_id}",
    response_model=ResponseModel,
    summary="删除商品",
    description="删除指定商品，需要 admin 或 operator 角色",
)
async def delete_product(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin", "operator")),
):
    """删除商品"""
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    if not product:
        raise NotFoundError("商品")

    await db.delete(product)
    logger.info(
        "Product deleted: product_id={product_id}, spu={spu}, user_id={user_id}",
        product_id=product_id, spu=product.spu, user_id=current_user.id,
    )
    return success_response(message="删除成功")


@router.post(
    "/crawl",
    response_model=ResponseModel,
    summary="触发商品采集",
    description="提交异步采集任务，从 1688/阿里国际站采集商品数据",
)
async def crawl_products(
    crawl_data: CrawlRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin", "operator")),
):
    """触发采集任务"""
    from app.tasks.crawl_tasks import crawl_alibaba_products
    
    # 异步执行采集任务
    task = crawl_alibaba_products.delay(
        urls=crawl_data.urls,
        store_id=crawl_data.store_id,
        source=crawl_data.source
    )
    
    return success_response(data=TaskResponse(
        task_id=task.id,
        status="pending",
        message="采集任务已提交"
    ))
