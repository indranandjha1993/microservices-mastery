"""Tests for user service API endpoints."""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from app.main import app
from app.models import Base, User
from app.dependencies import get_session
from app.auth import hash_password


@pytest.fixture
async def test_db():
    """Create a test database."""
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        echo=False,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    AsyncSessionLocal = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async def get_test_session():
        async with AsyncSessionLocal() as session:
            yield session

    app.dependency_overrides[get_session] = get_test_session

    yield engine

    await engine.dispose()
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_register_user(test_db):
    """Test user registration endpoint."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/users/register",
            json={
                "username": "testuser",
                "email": "test@example.com",
                "password": "SecurePassword123!",
                "first_name": "Test",
                "last_name": "User",
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["access_token"] is not None
        assert data["token_type"] == "bearer"
        assert data["user"]["username"] == "testuser"
        assert data["user"]["email"] == "test@example.com"


@pytest.mark.asyncio
async def test_register_duplicate_email(test_db):
    """Test registration with duplicate email."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        # First registration
        await client.post(
            "/api/v1/users/register",
            json={
                "username": "user1",
                "email": "test@example.com",
                "password": "SecurePassword123!",
            },
        )

        # Duplicate registration
        response = await client.post(
            "/api/v1/users/register",
            json={
                "username": "user2",
                "email": "test@example.com",
                "password": "SecurePassword123!",
            },
        )

        assert response.status_code == 400


@pytest.mark.asyncio
async def test_login_user(test_db):
    """Test user login endpoint."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Register user first
        await client.post(
            "/api/v1/users/register",
            json={
                "username": "testuser",
                "email": "test@example.com",
                "password": "SecurePassword123!",
            },
        )

        # Login
        response = await client.post(
            "/api/v1/users/login",
            json={
                "email": "test@example.com",
                "password": "SecurePassword123!",
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["access_token"] is not None
        assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_invalid_password(test_db):
    """Test login with invalid password."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Register user
        await client.post(
            "/api/v1/users/register",
            json={
                "username": "testuser",
                "email": "test@example.com",
                "password": "SecurePassword123!",
            },
        )

        # Login with wrong password
        response = await client.post(
            "/api/v1/users/login",
            json={
                "email": "test@example.com",
                "password": "WrongPassword",
            },
        )

        assert response.status_code == 401


@pytest.mark.asyncio
async def test_health_check(test_db):
    """Test health check endpoint."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "user-service"
