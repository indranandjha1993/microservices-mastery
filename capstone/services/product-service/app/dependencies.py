"""Dependency injection for the product service."""

from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from app.config import ProductServiceConfig
from app.cache import ProductCache

config = ProductServiceConfig()

# Database engine and session factory
engine = create_async_engine(
    config.DATABASE_URL,
    echo=config.DATABASE_ECHO,
    pool_size=config.DATABASE_POOL_SIZE,
    max_overflow=config.DATABASE_MAX_OVERFLOW,
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)

# Global cache instance
_cache_instance: ProductCache | None = None


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """Dependency for getting database session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def get_cache() -> ProductCache:
    """Dependency for getting cache instance."""
    global _cache_instance
    if _cache_instance is None:
        _cache_instance = ProductCache()
        await _cache_instance.connect()
    return _cache_instance


async def init_db():
    """Initialize database tables."""
    from app.models import Base
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def close_db():
    """Close database connections."""
    await engine.dispose()
