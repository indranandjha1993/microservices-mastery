"""Tests for product service API endpoints."""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from app.main import app
from app.models import Base
from app.dependencies import get_session, get_cache
from app.cache import ProductCache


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

    cache = ProductCache()
    # Don't connect to real Redis for tests
    cache.redis_client = None

    async def get_test_cache():
        return cache

    app.dependency_overrides[get_session] = get_test_session
    app.dependency_overrides[get_cache] = get_test_cache

    yield engine

    await engine.dispose()
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_create_category(test_db):
    """Test category creation."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/categories",
            json={
                "name": "Electronics",
                "description": "Electronic products",
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Electronics"
        assert data["is_active"] is True


@pytest.mark.asyncio
async def test_list_categories(test_db):
    """Test listing categories."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Create a category first
        await client.post(
            "/api/v1/categories",
            json={"name": "Books", "description": "Books"},
        )

        # List categories
        response = await client.get("/api/v1/categories")
        assert response.status_code == 200
        data = response.json()
        assert len(data) > 0


@pytest.mark.asyncio
async def test_create_product(test_db):
    """Test product creation."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Create category first
        cat_response = await client.post(
            "/api/v1/categories",
            json={"name": "Gadgets"},
        )
        category_id = cat_response.json()["id"]

        # Create product
        response = await client.post(
            "/api/v1/products",
            json={
                "category_id": category_id,
                "name": "Smartphone",
                "description": "A powerful smartphone",
                "sku": "PHONE-001",
                "price": 999.99,
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["product"]["name"] == "Smartphone"
        assert data["product"]["sku"] == "PHONE-001"
        assert data["inventory"]["quantity_available"] == 0


@pytest.mark.asyncio
async def test_search_products(test_db):
    """Test product search."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Create category and product
        cat_response = await client.post(
            "/api/v1/categories",
            json={"name": "Laptops"},
        )
        category_id = cat_response.json()["id"]

        await client.post(
            "/api/v1/products",
            json={
                "category_id": category_id,
                "name": "Gaming Laptop",
                "description": "High-performance laptop",
                "sku": "LAPTOP-001",
                "price": 1499.99,
            },
        )

        # Search products
        response = await client.post(
            "/api/v1/products/search",
            json={
                "query": "Gaming",
                "min_price": 1000,
                "max_price": 2000,
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data) > 0


@pytest.mark.asyncio
async def test_health_check(test_db):
    """Test health check endpoint."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
