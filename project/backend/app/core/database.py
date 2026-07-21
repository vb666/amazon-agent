"""
Amazon 跨境电商智能运营 Agent - 数据库连接
"""

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings

# 创建异步引擎（开发模式使用 SQLite 作为后备）
import os


def _get_sqlite_path() -> str:
    configured_path = settings.SQLITE_DATABASE_PATH or os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
        "data",
        "amazon_agent.db",
    )
    return os.path.abspath(os.path.expanduser(configured_path))


if settings.DATABASE_TYPE == "sqlite":
    # 显式使用 SQLite
    sqlite_path = _get_sqlite_path()
    os.makedirs(os.path.dirname(sqlite_path), exist_ok=True)
    engine = create_async_engine(
        f"sqlite+aiosqlite:///{sqlite_path}",
        echo=settings.APP_DEBUG,
    )
else:
    try:
        engine = create_async_engine(
            settings.DATABASE_URL,
            echo=settings.APP_DEBUG,
            pool_pre_ping=True,
            pool_size=10,
            max_overflow=20,
            pool_recycle=1800,  # Recycle stale connections after 30 minutes
        )
    except Exception:
        # PostgreSQL 不可用时，使用 SQLite
        sqlite_path = _get_sqlite_path()
        os.makedirs(os.path.dirname(sqlite_path), exist_ok=True)
        engine = create_async_engine(
            f"sqlite+aiosqlite:///{sqlite_path}",
            echo=False,
        )

# 创建会话工厂
async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)


# 基础模型类
class Base(DeclarativeBase):
    pass


# 依赖注入：获取数据库会话
async def get_db() -> AsyncSession:
    """获取数据库会话（手动事务控制）"""
    async with async_session_factory() as session:
        try:
            yield session
            # 注意：不在这里自动 commit，由 service 层显式控制
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# 提交事务的辅助函数
async def commit_session(session: AsyncSession):
    """提交事务"""
    try:
        await session.commit()
    except Exception:
        await session.rollback()
        raise


# 初始化数据库
async def init_db():
    """初始化数据库表结构"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
