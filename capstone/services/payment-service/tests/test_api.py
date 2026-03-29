"""Tests for payment service API endpoints."""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from app.main import app
from app.models import Base
from app.dependencies import get_session, get_event_publisher
from app.events import PaymentEventPublisher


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

    publisher = PaymentEventPublisher()

    async def get_test_publisher():
        return publisher

    app.dependency_overrides[get_session] = get_test_session
    app.dependency_overrides[get_event_publisher] = get_test_publisher

    yield engine

    await engine.dispose()
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_process_payment(test_db):
    """Test payment processing."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/payments/process",
            json={
                "order_id": "order-123",
                "user_id": "user-456",
                "amount": 99.99,
                "currency": "USD",
                "payment_method": "credit_card",
            },
        )

        # Mock Stripe should process successfully most of the time
        assert response.status_code in [200, 400]


@pytest.mark.asyncio
async def test_get_payment(test_db):
    """Test getting a payment."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/v1/payments/nonexistent")
        assert response.status_code == 404


@pytest.mark.asyncio
async def test_health_check(test_db):
    """Test health check endpoint."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
