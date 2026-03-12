"""
Database connection and session management for Product Service

This module handles all database interactions for the product service.
Each service has its own independent database instance.
"""

import logging
from typing import Generator
from contextlib import contextmanager

from sqlalchemy import create_engine, event, Engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

# Configure logging
logger = logging.getLogger(__name__)


class Database:
    """Database connection manager for Product Service"""

    def __init__(
        self,
        database_url: str,
        echo: bool = False,
        pool_size: int = 10,
        max_overflow: int = 20
    ):
        """Initialize database connection"""
        self.database_url = database_url
        self.echo = echo

        # Create engine with connection pooling
        if "sqlite" in database_url:
            self.engine = create_engine(
                database_url,
                echo=echo,
                connect_args={"check_same_thread": False},
                poolclass=StaticPool
            )
        else:
            self.engine = create_engine(
                database_url,
                echo=echo,
                pool_size=pool_size,
                max_overflow=max_overflow,
                pool_pre_ping=True
            )

        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine
        )

        self._setup_listeners()
        logger.info(f"Database initialized: {database_url}")

    def _setup_listeners(self):
        """Setup SQLAlchemy event listeners"""

        @event.listens_for(Engine, "connect")
        def receive_connect(dbapi_conn, connection_record):
            if "sqlite" in self.database_url:
                cursor = dbapi_conn.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()

    def get_session(self) -> Session:
        """Get a new database session"""
        return self.SessionLocal()

    @contextmanager
    def session_context(self) -> Generator[Session, None, None]:
        """Context manager for database sessions"""
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Database error: {e}")
            raise
        finally:
            session.close()

    def create_tables(self):
        """Create all tables"""
        from product_service.models import Base
        Base.metadata.create_all(bind=self.engine)
        logger.info("Database tables created")

    def drop_tables(self):
        """Drop all tables"""
        from product_service.models import Base
        Base.metadata.drop_all(bind=self.engine)
        logger.warning("All database tables dropped")

    def close(self):
        """Close database connection"""
        self.engine.dispose()
        logger.info("Database connection closed")

    def health_check(self) -> bool:
        """Check database connection health"""
        try:
            with self.session_context() as session:
                session.execute("SELECT 1")
            return True
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return False


# Global database instance
_db: Database = None


def get_database_url() -> str:
    """Get database URL from environment"""
    import os
    return os.getenv(
        "DATABASE_URL",
        "postgresql://postgres:postgres@localhost:5432/product_service"
    )


def init_database(database_url: str = None) -> Database:
    """Initialize and return global database instance"""
    global _db

    if _db is not None:
        return _db

    url = database_url or get_database_url()
    _db = Database(url)
    _db.create_tables()

    return _db


def get_database() -> Database:
    """Get global database instance"""
    global _db

    if _db is None:
        raise RuntimeError("Database not initialized. Call init_database() first.")

    return _db


def get_db_session() -> Generator[Session, None, None]:
    """FastAPI dependency for getting database session"""
    db = get_database()
    session = db.get_session()

    try:
        yield session
    finally:
        session.close()
