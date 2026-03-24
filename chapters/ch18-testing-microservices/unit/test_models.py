"""Unit tests for domain models."""

import pytest
from datetime import datetime, timezone
from pydantic import ValidationError


class TestUserModel:
    """Test User model."""

    def test_user_creation(self):
        """Test creating a user."""
        from models import User, UserRole

        user = User(
            user_id="user-1",
            username="testuser",
            email="test@example.com",
            roles=[UserRole.USER],
            is_active=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )

        assert user.user_id == "user-1"
        assert user.username == "testuser"
        assert user.email == "test@example.com"
        assert UserRole.USER in user.roles

    def test_user_validation(self):
        """Test user validation."""
        from models import User, UserRole

        with pytest.raises(ValidationError):
            User(
                user_id="user-1",
                username="",  # Invalid: empty
                email="invalid-email",  # Invalid email format
                roles=[UserRole.USER],
                is_active=True,
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc),
            )

    def test_user_roles(self):
        """Test user roles."""
        from models import User, UserRole

        admin = User(
            user_id="admin-1",
            username="admin",
            email="admin@example.com",
            roles=[UserRole.ADMIN],
            is_active=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )

        assert UserRole.ADMIN in admin.roles
        assert len(admin.roles) == 1


class TestOrderModel:
    """Test Order model."""

    def test_order_creation(self):
        """Test creating an order."""
        from models import Order, OrderStatus

        order = Order(
            order_id="order-1",
            user_id="user-1",
            items=[],
            status=OrderStatus.PENDING,
            total_amount=100.0,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )

        assert order.order_id == "order-1"
        assert order.user_id == "user-1"
        assert order.status == OrderStatus.PENDING

    def test_order_validation(self):
        """Test order validation."""
        from models import Order, OrderStatus

        with pytest.raises(ValidationError):
            Order(
                order_id="order-1",
                user_id="user-1",
                items=[],
                status=OrderStatus.PENDING,
                total_amount=-100.0,  # Invalid: negative amount
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc),
            )


class TestOrderItemModel:
    """Test OrderItem model."""

    def test_order_item_creation(self):
        """Test creating an order item."""
        from models import OrderItem

        item = OrderItem(
            item_id="item-1",
            product_id="product-1",
            quantity=2,
            unit_price=50.0,
        )

        assert item.product_id == "product-1"
        assert item.quantity == 2
        assert item.unit_price == 50.0

    def test_order_item_total(self):
        """Test order item total calculation."""
        from models import OrderItem

        item = OrderItem(
            item_id="item-1",
            product_id="product-1",
            quantity=3,
            unit_price=25.0,
        )

        assert item.get_total() == 75.0

    def test_order_item_validation(self):
        """Test order item validation."""
        from models import OrderItem

        with pytest.raises(ValidationError):
            OrderItem(
                item_id="item-1",
                product_id="product-1",
                quantity=0,  # Invalid: zero quantity
                unit_price=50.0,
            )


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
