"""数据库连接与初始化"""
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from app.config import settings

_engine = None
_async_session = None

def _build_engine():
    url = settings.DATABASE_URL
    # SQLite fallback (本地开发)
    if url.startswith("sqlite"):
        return create_async_engine(url, echo=settings.DATABASE_ECHO)
    # PostgreSQL
    return create_async_engine(url, echo=settings.DATABASE_ECHO, pool_size=20, max_overflow=10)


def get_engine():
    global _engine
    if _engine is None:
        _engine = _build_engine()
    return _engine


async_session = None  # lazy init


async def get_session() -> AsyncSession:
    global _async_session
    if _async_session is None:
        _async_session = async_sessionmaker(
            get_engine(), class_=AsyncSession, expire_on_commit=False
        )
    async with _async_session() as session:
        try:
            yield session
        finally:
            await session.close()


class Base(DeclarativeBase):
    """SQLAlchemy 声明式基类"""
    pass


async def init_db():
    """初始化数据库（创建表）"""
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)