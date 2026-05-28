"""
数据导出工具模块

提供 CSV 格式的数据导出功能，支持 StreamingResponse 流式传输大数据集。
"""

import csv
import io
from datetime import datetime
from typing import AsyncGenerator, List, Optional

from fastapi.responses import StreamingResponse


def generate_csv_filename(prefix: str, extension: str = "csv") -> str:
    """
    生成带时间戳的导出文件名。

    Args:
        prefix: 文件名前缀（如 products、listings）
        extension: 文件扩展名，默认 csv

    Returns:
        格式如 products_20260528_143022.csv 的文件名
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"{prefix}_{timestamp}.{extension}"


def create_csv_response(
    headers: List[str],
    rows: List[List[str]],
    filename: Optional[str] = None,
    encoding: str = "utf-8-sig",
) -> StreamingResponse:
    """
    创建 CSV 文件下载响应。

    使用 StreamingResponse 流式传输，适合大数据集导出。
    自动添加 BOM 头以确保 Excel 正确识别中文编码。

    Args:
        headers: CSV 表头列表
        rows: 数据行列表，每行是一个字符串列表
        filename: 下载文件名，不指定则自动生成
        encoding: 输出编码，默认 utf-8-sig（带 BOM）

    Returns:
        StreamingResponse 对象，可直接作为 FastAPI 端点返回值
    """
    if filename is None:
        filename = generate_csv_filename("export")

    def iter_csv() -> io.StringIO:
        """生成 CSV 内容的生成器"""
        buffer = io.StringIO()
        writer = csv.writer(buffer)

        # 写入表头
        writer.writerow(headers)
        buffer.seek(0)
        data = buffer.getvalue()
        buffer.truncate(0)
        buffer.seek(0)
        yield data

        # 逐行写入数据
        for row in rows:
            writer.writerow(row)
            buffer.seek(0)
            data = buffer.getvalue()
            buffer.truncate(0)
            buffer.seek(0)
            yield data

    def generate():
        """字节流生成器"""
        for chunk in iter_csv():
            yield chunk.encode(encoding)

    return StreamingResponse(
        generate(),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Access-Control-Expose-Headers": "Content-Disposition",
        },
    )


async def create_csv_response_async(
    headers: List[str],
    row_generator: AsyncGenerator[List[str], None],
    filename: Optional[str] = None,
    encoding: str = "utf-8-sig",
) -> StreamingResponse:
    """
    创建异步 CSV 文件下载响应。

    适用于数据量大、需要从数据库流式读取的场景。

    Args:
        headers: CSV 表头列表
        row_generator: 异步行生成器
        filename: 下载文件名
        encoding: 输出编码

    Returns:
        StreamingResponse 对象
    """
    if filename is None:
        filename = generate_csv_filename("export")

    async def generate():
        buffer = io.StringIO()
        writer = csv.writer(buffer)

        # 写入表头
        writer.writerow(headers)
        buffer.seek(0)
        yield buffer.getvalue().encode(encoding)
        buffer.truncate(0)
        buffer.seek(0)

        # 逐行写入数据
        async for row in row_generator:
            writer.writerow(row)
            buffer.seek(0)
            yield buffer.getvalue().encode(encoding)
            buffer.truncate(0)
            buffer.seek(0)

    return StreamingResponse(
        generate(),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Access-Control-Expose-Headers": "Content-Disposition",
        },
    )
