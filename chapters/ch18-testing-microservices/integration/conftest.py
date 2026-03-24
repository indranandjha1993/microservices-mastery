"""Pytest fixtures for integration tests."""

import asyncio
import os
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient


# Database fixtures
@pytest.fixture(scope="session")
def database_url():
    """Get test database URL."""
    return os.getenv(
        "TEST_DATABASE_URL",
        "postgresql://testuser:testpass@localhost/test_db"
    )


@pytest.fixture(scope="session")
def engine(database_url):
    """Create database engine for tests."""
    from sqlalchemy import create_engine
    from models import Base

    engine = create_engine(
        database_url,
        echo=False,
        isolation_level="READ_COMMITTED",
    )

    # Create tables
    Base.metadata.create_all(bind=engine)

    yield engine

    # Drop tables after tests
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def session(engine):
    """Create database session for test."""
    from sqlalchemy.orm import sessionmaker

    Session = sessionmaker(bind=engine)
    session = Session()

    yield session

    # Rollback changes after test
    session.rollback()
    session.close()


# Client fixtures
@pytest.fixture
def client():
    """Create FastAPI test client."""
    from main import app

    return TestClient(app)


@pytest.fixture
async def async_client():
    """Create async HTTP client for tests."""
    import httpx

    async with httpx.AsyncClient() as client:
        yield client


# Redis fixtures
@pytest.fixture
def redis_client():
    """Create Redis client for tests."""
    import redis

    client = redis.Redis(
        host=os.getenv("REDIS_HOST", "localhost"),
        port=int(os.getenv("REDIS_PORT", 6379)),
        db=1,  # Use separate DB for tests
        decode_responses=True,
    )

    # Clear database before test
    client.flushdb()

    yield client

    # Clear database after test
    client.flushdb()


# Authentication fixtures
@pytest.fixture
def test_user_token(client):
    """Get test user authentication token."""
    response = client.post(
        "/auth/login",
        json={
            "username": "testuser",
            "password": "password123",
        },
    )
    return response.json()["access_token"]


@pytest.fixture
def auth_headers(test_user_token):
    """Get authorization headers with token."""
    return {
        "Authorization": f"Bearer {test_user_token}",
    }


@pytest.fixture
def admin_token(client):
    """Get admin user authentication token."""
    response = client.post(
        "/auth/login",
        json={
            "username": "admin",
            "password": "admin123",
        },
    )
    return response.json()["access_token"]


@pytest.fixture
def admin_headers(admin_token):
    """Get admin authorization headers."""
    return {
        "Authorization": f"Bearer {admin_token}",
    }


# Data fixtures
@pytest.fixture
def sample_user_data():
    """Get sample user data."""
    return {
        "username": "newuser",
        "email": "newuser@example.com",
        "password": "secure_password_123",
    }


@pytest.fixture
def sample_order_data():
    """Get sample order data."""
    return {
        "items": [
            {
                "product_id": "prod-1",
                "quantity": 2,
                "unit_price": 50.0,
            },
            {
                "product_id": "prod-2",
                "quantity": 1,
                "unit_price": 100.0,
            },
        ],
        "shipping_address": {
            "street": "123 Main St",
            "city": "Example City",
            "state": "CA",
            "zip_code": "12345",
        },
    }


# Event loop fixture
@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()
