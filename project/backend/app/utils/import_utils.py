"""
数据导入工具模块

提供 CSV/Excel 文件的解析、验证和导入功能。
支持 UTF-8 和 GBK 编码，处理中文数据导入。
"""

import csv
import io
from typing import Any, Dict, List, Optional, Type

from fastapi import UploadFile
from loguru import logger
from pydantic import BaseModel, ValidationError


async def read_upload_file(file: UploadFile) -> bytes:
    """
    读取上传文件内容。

    Args:
        file: FastAPI UploadFile 对象

    Returns:
        文件内容的字节数据
    """
    content = await file.read()
    await file.seek(0)  # 重置文件指针，允许后续读取
    return content


def detect_encoding(content: bytes) -> str:
    """
    检测文件编码，优先尝试 UTF-8，失败则尝试 GBK。

    Args:
        content: 文件字节内容

    Returns:
        检测到的编码名称
    """
    # 尝试 UTF-8 (带 BOM 和不带 BOM)
    try:
        content.decode("utf-8-sig")
        return "utf-8-sig"
    except UnicodeDecodeError:
        pass

    try:
        content.decode("utf-8")
        return "utf-8"
    except UnicodeDecodeError:
        pass

    # 尝试 GBK (中文 Windows 常用)
    try:
        content.decode("gbk")
        return "gbk"
    except UnicodeDecodeError:
        pass

    # 尝试 GB18030 (GBK 的超集)
    try:
        content.decode("gb18030")
        return "gb18030"
    except UnicodeDecodeError:
        pass

    # 默认返回 UTF-8
    return "utf-8"


def parse_csv(content: bytes, filename: str = "") -> List[Dict[str, Any]]:
    """
    解析 CSV 文件内容。

    Args:
        content: CSV 文件的字节内容
        filename: 文件名（用于日志）

    Returns:
        解析后的数据列表，每行为一个字典

    Raises:
        ValueError: 文件格式错误或编码不支持
    """
    encoding = detect_encoding(content)

    try:
        text = content.decode(encoding)
    except UnicodeDecodeError as e:
        raise ValueError(f"文件编码不支持，尝试的编码: {encoding}。错误: {e}")

    # 自动检测分隔符
    sniffer = csv.Sniffer()
    try:
        dialect = sniffer.sniff(text[:4096])
    except csv.Error:
        # 默认使用逗号分隔
        dialect = csv.excel

    reader = csv.DictReader(io.StringIO(text), dialect=dialect)

    rows = []
    for i, row in enumerate(reader, start=1):
        # 跳过空行
        if not any(row.values()):
            continue
        # 清理字段名和值的空白
        cleaned = {k.strip() if k else k: v.strip() if v else v for k, v in row.items()}
        cleaned["__row_number__"] = i + 1  # +1 for header row
        rows.append(cleaned)

    logger.info(f"CSV 解析完成: {filename}, 共 {len(rows)} 行, 编码: {encoding}")
    return rows


def parse_excel(content: bytes, filename: str = "") -> List[Dict[str, Any]]:
    """
    解析 Excel 文件内容（.xlsx, .xls）。

    Args:
        content: Excel 文件的字节内容
        filename: 文件名（用于日志）

    Returns:
        解析后的数据列表，每行为一个字典

    Raises:
        ValueError: 文件格式错误或依赖缺失
    """
    try:
        import openpyxl
    except ImportError:
        raise ValueError("Excel 文件解析需要安装 openpyxl 库: pip install openpyxl")

    try:
        workbook = openpyxl.load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    except Exception as e:
        raise ValueError(f"无法打开 Excel 文件: {e}")

    sheet = workbook.active
    if sheet is None:
        raise ValueError("Excel 文件没有工作表")

    # 读取表头
    headers = []
    for cell in next(sheet.iter_rows(min_row=1, max_row=1)):
        headers.append(str(cell.value).strip() if cell.value else "")

    # 读取数据行
    rows = []
    for i, row in enumerate(sheet.iter_rows(min_row=2, values_only=True), start=2):
        # 跳过空行
        if not any(row):
            continue

        row_data = {}
        for j, value in enumerate(row):
            if j < len(headers) and headers[j]:
                # 处理特殊类型
                if value is None:
                    row_data[headers[j]] = ""
                elif isinstance(value, (int, float)):
                    row_data[headers[j]] = str(value)
                else:
                    row_data[headers[j]] = str(value).strip()

        row_data["__row_number__"] = i
        rows.append(row_data)

    workbook.close()
    logger.info(f"Excel 解析完成: {filename}, 共 {len(rows)} 行")
    return rows


def parse_import_file(file: UploadFile, content: bytes) -> List[Dict[str, Any]]:
    """
    根据文件类型自动选择解析器。

    Args:
        file: UploadFile 对象
        content: 文件字节内容

    Returns:
        解析后的数据列表

    Raises:
        ValueError: 不支持的文件格式
    """
    filename = file.filename or ""
    lower_name = filename.lower()

    if lower_name.endswith(".csv"):
        return parse_csv(content, filename)
    elif lower_name.endswith((".xlsx", ".xls")):
        return parse_excel(content, filename)
    else:
        raise ValueError(f"不支持的文件格式: {filename}。请上传 CSV 或 Excel (.xlsx) 文件")


# 列名映射配置 - 支持中文列名映射到模型字段
COLUMN_MAPPINGS = {
    "products": {
        # 中文列名 -> 模型字段
        "中文标题": "title_cn",
        "标题": "title_cn",
        "商品标题": "title_cn",
        "英文标题": "title_en",
        "英文名": "title_en",
        "品类": "category",
        "主类目": "category",
        "类目": "category",
        "子品类": "sub_category",
        "子类目": "sub_category",
        "品牌": "brand",
        "品牌名": "brand",
        "描述": "description",
        "商品描述": "description",
        "来源链接": "source_url",
        "来源URL": "source_url",
        "URL": "source_url",
        "链接": "source_url",
        "来源平台": "source_platform",
        "平台": "source_platform",
        "卖点": "selling_points",
        "核心卖点": "selling_points",
        # 英文列名直接映射
        "title_cn": "title_cn",
        "title_en": "title_en",
        "category": "category",
        "sub_category": "sub_category",
        "brand": "brand",
        "description": "description",
        "source_url": "source_url",
        "source_platform": "source_platform",
        "selling_points": "selling_points",
        "store_id": "store_id",
        "店铺ID": "store_id",
        "店铺": "store_id",
    },
    "keywords": {
        # 中文列名 -> 模型字段
        "关键词": "word",
        "关键字": "word",
        "词": "word",
        "搜索词": "word",
        "搜索量": "search_volume",
        "月搜索量": "search_volume",
        "月均搜索量": "search_volume",
        "竞争度": "competition",
        "竞争": "competition",
        "CPC": "cpc",
        "CPC出价": "cpc",
        "出价": "cpc",
        "品类": "category",
        "类目": "category",
        "来源": "source",
        "数据来源": "source",
        # 英文列名直接映射
        "word": "word",
        "keyword": "word",
        "search_volume": "search_volume",
        "volume": "search_volume",
        "competition": "competition",
        "cpc": "cpc",
        "category": "category",
        "source": "source",
    },
}


def map_columns(
    data: List[Dict[str, Any]],
    mapping_type: str,
    custom_mapping: Optional[Dict[str, str]] = None,
) -> List[Dict[str, Any]]:
    """
    将导入数据的列名映射到模型字段。

    Args:
        data: 原始导入数据
        mapping_type: 映射类型（"products" 或 "keywords"）
        custom_mapping: 自定义列名映射（覆盖默认映射）

    Returns:
        映射后的数据列表
    """
    default_mapping = COLUMN_MAPPINGS.get(mapping_type, {})
    mapping = {**default_mapping}
    if custom_mapping:
        mapping.update(custom_mapping)

    mapped_data = []
    for row in data:
        mapped_row = {}
        for col_name, value in row.items():
            if col_name == "__row_number__":
                mapped_row[col_name] = value
                continue

            # 尝试精确匹配
            if col_name in mapping:
                field_name = mapping[col_name]
                mapped_row[field_name] = value
            else:
                # 尝试模糊匹配（忽略大小写和空格）
                normalized = col_name.strip().lower()
                matched = False
                for key, field in mapping.items():
                    if key.strip().lower() == normalized:
                        mapped_row[field] = value
                        matched = True
                        break
                if not matched:
                    # 保留原始列名
                    mapped_row[col_name] = value

        mapped_data.append(mapped_row)

    return mapped_data


def validate_import_data(
    data: List[Dict[str, Any]],
    schema: Type[BaseModel],
    required_fields: Optional[List[str]] = None,
) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    验证导入数据，分离有效和无效行。

    Args:
        data: 待验证的数据列表
        schema: Pydantic 验证模型
        required_fields: 必填字段列表

    Returns:
        (valid_rows, errors) 元组：
        - valid_rows: 验证通过的数据列表
        - errors: 错误列表，每项包含 row, field, message
    """
    valid_rows = []
    errors = []

    for row in data:
        row_number = row.get("__row_number__", 0)
        # 移除内部字段
        row_data = {k: v for k, v in row.items() if not k.startswith("__")}

        # 检查必填字段
        if required_fields:
            missing = []
            for field in required_fields:
                value = row_data.get(field)
                if value is None or (isinstance(value, str) and not value.strip()):
                    missing.append(field)

            if missing:
                errors.append({
                    "row": row_number,
                    "field": ", ".join(missing),
                    "message": f"必填字段缺失: {', '.join(missing)}",
                })
                continue

        # 使用 Pydantic 验证
        try:
            # 处理特殊字段
            if "selling_points" in row_data and isinstance(row_data["selling_points"], str):
                # 将逗号或换行分隔的卖点转为列表
                if row_data["selling_points"]:
                    row_data["selling_points"] = [
                        s.strip() for s in row_data["selling_points"].replace("\n", ",").split(",") if s.strip()
                    ]
                else:
                    row_data["selling_points"] = None

            if "search_volume" in row_data and row_data["search_volume"]:
                try:
                    row_data["search_volume"] = int(float(row_data["search_volume"]))
                except (ValueError, TypeError):
                    errors.append({
                        "row": row_number,
                        "field": "search_volume",
                        "message": f"搜索量必须是数字，当前值: {row_data['search_volume']}",
                    })
                    continue

            if "cpc" in row_data and row_data["cpc"]:
                try:
                    row_data["cpc"] = float(row_data["cpc"])
                except (ValueError, TypeError):
                    errors.append({
                        "row": row_number,
                        "field": "cpc",
                        "message": f"CPC 必须是数字，当前值: {row_data['cpc']}",
                    })
                    continue

            if "store_id" in row_data and row_data["store_id"]:
                try:
                    row_data["store_id"] = int(row_data["store_id"])
                except (ValueError, TypeError):
                    errors.append({
                        "row": row_number,
                        "field": "store_id",
                        "message": f"店铺ID必须是数字，当前值: {row_data['store_id']}",
                    })
                    continue

            # Pydantic 模型验证
            schema(**row_data)
            valid_rows.append(row_data)

        except ValidationError as e:
            for error in e.errors():
                field = ".".join(str(loc) for loc in error["loc"])
                errors.append({
                    "row": row_number,
                    "field": field,
                    "message": error["msg"],
                })
        except Exception as e:
            errors.append({
                "row": row_number,
                "field": "",
                "message": f"数据验证失败: {str(e)}",
            })

    return valid_rows, errors


def get_column_preview(
    data: List[Dict[str, Any]], max_rows: int = 5
) -> Dict[str, Any]:
    """
    获取导入数据的预览信息。

    Args:
        data: 导入数据列表
        max_rows: 最大预览行数

    Returns:
        包含 headers 和 preview_rows 的字典
    """
    if not data:
        return {"headers": [], "preview_rows": [], "total_rows": 0}

    # 获取所有列名（保持顺序）
    headers = []
    seen = set()
    for row in data:
        for key in row.keys():
            if not key.startswith("__") and key not in seen:
                headers.append(key)
                seen.add(key)

    preview_rows = data[:max_rows]
    return {
        "headers": headers,
        "preview_rows": preview_rows,
        "total_rows": len(data),
    }
