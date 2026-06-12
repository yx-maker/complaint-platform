"""
数据库连接配置
"""
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
import os

# 数据库连接URL
DATABASE_URL = os.getenv("DATABASE_URL", "")

# 自动选择数据库驱动
if not DATABASE_URL:
    # 默认使用 SQLite（本地开发）
    DATABASE_URL = "sqlite+aiosqlite:///./complaint.db"
elif DATABASE_URL.startswith("postgresql://"):
    # PostgreSQL 使用 asyncpg
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")

# 创建异步引擎
engine_kwargs = {
    "echo": False,
}

# SQLite 不支持连接池参数
if "sqlite" not in DATABASE_URL:
    engine_kwargs.update({
        "pool_size": 20,
        "max_overflow": 10,
        "pool_pre_ping": True,
    })

engine = create_async_engine(DATABASE_URL, **engine_kwargs)

# 创建异步会话工厂
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


# 模型基类
class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncSession:
    """获取数据库会话（依赖注入）"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db():
    """初始化数据库（创建表）"""
    async with engine.begin() as conn:
        # 启用 pgvector 扩展（PostgreSQL 专用）
        if "postgresql" in DATABASE_URL:
            try:
                from sqlalchemy import text
                await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
                print("[DB] pgvector extension enabled")
            except Exception as e:
                print(f"[DB] pgvector extension skipped: {e}")

        # 导入所有模型
        from app.models import User, Post, Comment, Like, Topic, Embedding
        await conn.run_sync(Base.metadata.create_all)
