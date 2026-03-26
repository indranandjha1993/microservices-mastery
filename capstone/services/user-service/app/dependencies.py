"""Dependency injection for the user service."""

from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from app.config import UserServiceConfig
from app.events import UserEventPublisher

config = UserServiceConfig()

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

# Global event publisher instance
_event_publisher: UserEventPublisher | None = None


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """Dependency for getting database session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def get_event_publisher() -> UserEventPublisher:
    """Dependency for getting event publisher."""
    global _event_publisher
    if _event_publisher is None:
        _event_publisher = UserEventPublisher()
        await _event_publisher.start()
    return _event_publisher


async def get_db_engine():
    """Get the database engine."""
    return engine


async def init_db():
    """Initialize database tables."""
    from app.models import Base
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def close_db():
    """Close database connections."""
    await engine.dispose()
