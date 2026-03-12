"""
Database connection and session management for User Service

This module handles all database interactions using SQLAlchemy ORM.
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
    """Database connection manager"""

    def __init__(
        self,
        database_url: str,
        echo: bool = False,
        pool_size: int = 10,
        max_overflow: int = 20
    ):
        """
        Initialize database connection.

        Args:
            database_url: Database connection URL
            echo: Enable SQL logging
            pool_size: Connection pool size
            max_overflow: Maximum overflow connections
        """
        self.database_url = database_url
        self.echo = echo

        # Create engine with connection pooling
        if "sqlite" in database_url:
            # SQLite doesn't need connection pooling
            self.engine = create_engine(
                database_url,
                echo=echo,
                connect_args={"check_same_thread": False},
                poolclass=StaticPool
            )
        else:
            # PostgreSQL with connection pooling
            self.engine = create_engine(
                database_url,
                echo=echo,
                pool_size=pool_size,
                max_overflow=max_overflow,
                pool_pre_ping=True  # Test connections before using
            )

        # Create session factory
        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine
        )

        # Setup event listeners
        self._setup_listeners()

        logger.info(f"Database initialized: {database_url}")

    def _setup_listeners(self):
        """Setup SQLAlchemy event listeners"""

        @event.listens_for(Engine, "connect")
        def receive_connect(dbapi_conn, connection_record):
            """Configure connection on connect"""
            # Enable foreign keys for SQLite
            if "sqlite" in self.database_url:
                cursor = dbapi_conn.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()

        @event.listens_for(Engine, "begin")
        def receive_begin(conn):
            """Log transaction begin"""
            logger.debug("Transaction BEGIN")

        @event.listens_for(Engine, "commit")
        def receive_commit(conn):
            """Log transaction commit"""
            logger.debug("Transaction COMMIT")

        @event.listens_for(Engine, "rollback")
        def receive_rollback(conn):
            """Log transaction rollback"""
            logger.warning("Transaction ROLLBACK")

    def get_session(self) -> Session:
        """Get a new database session"""
        return self.SessionLocal()

    @contextmanager
    def session_context(self) -> Generator[Session, None, None]:
        """
        Context manager for database sessions.

        Usage:
            with db.session_context() as session:
                user = session.query(User).first()
        """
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
        from user_service.models import Base

        Base.metadata.create_all(bind=self.engine)
        logger.info("Database tables created")

    def drop_tables(self):
        """Drop all tables (for testing/development)"""
        from user_service.models import Base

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


# Database dependency for FastAPI
def get_db() -> Generator[Session, None, None]:
    """Get database session for FastAPI dependency injection"""
    db = Database(get_database_url())
    try:
        yield db.get_session()
    finally:
        pass


def get_database_url() -> str:
    """Get database URL from environment or use default"""
    import os

    return os.getenv(
        "DATABASE_URL",
        "postgresql://user:password@localhost:5432/user_service"
    )


# Global database instance
_db: Database = None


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


# FastAPI dependency injection
def get_db_session() -> Generator[Session, None, None]:
    """FastAPI dependency for getting database session"""
    db = get_database()
    session = db.get_session()

    try:
        yield session
    finally:
        session.close()


class Repository:
    """Base repository class for database operations"""

    def __init__(self, session: Session, model_class):
        self.session = session
        self.model_class = model_class

    def get(self, id: int):
        """Get item by ID"""
        return self.session.query(self.model_class).filter(
            self.model_class.id == id
        ).first()

    def get_all(self, skip: int = 0, limit: int = 100):
        """Get all items with pagination"""
        return self.session.query(self.model_class).offset(skip).limit(limit).all()

    def create(self, obj_in):
        """Create new item"""
        db_obj = self.model_class(**obj_in.dict())
        self.session.add(db_obj)
        self.session.commit()
        self.session.refresh(db_obj)
        return db_obj

    def update(self, id: int, obj_in):
        """Update existing item"""
        db_obj = self.get(id)
        if db_obj:
            update_data = obj_in.dict(exclude_unset=True)
            for field, value in update_data.items():
                setattr(db_obj, field, value)
            self.session.commit()
            self.session.refresh(db_obj)
        return db_obj

    def delete(self, id: int) -> bool:
        """Delete item"""
        db_obj = self.get(id)
        if db_obj:
            self.session.delete(db_obj)
            self.session.commit()
            return True
        return False

    def count(self) -> int:
        """Count total items"""
        return self.session.query(self.model_class).count()
