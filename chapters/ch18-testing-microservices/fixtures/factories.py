"""Factory classes for generating test data."""

import uuid
from datetime import datetime, timezone
from typing import Optional


class UserFactory:
    """Factory for creating test user data."""

    @staticmethod
    def create(
        user_id: Optional[str] = None,
        username: str = "testuser",
        email: str = "test@example.com",
        roles: list[str] = None,
        is_active: bool = True,
    ) -> dict:
        """Create user data."""
        return {
            "user_id": user_id or str(uuid.uuid4()),
            "username": username,
            "email": email,
            "roles": roles or ["user"],
            "is_active": is_active,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

    @staticmethod
    def create_admin(**kwargs) -> dict:
        """Create admin user data."""
        return UserFactory.create(
            username="admin",
            email="admin@example.com",
            roles=["admin"],
            **kwargs,
        )


class OrderFactory:
    """Factory for creating test order data."""

    @staticmethod
    def create(
        order_id: Optional[str] = None,
        user_id: Optional[str] = None,
        items: list = None,
        status: str = "pending",
    ) -> dict:
        """Create order data."""
        return {
            "order_id": order_id or str(uuid.uuid4()),
            "user_id": user_id or str(uuid.uuid4()),
            "items": items or [],
            "status": status,
            "total_amount": sum(
                item.get("quantity", 1) * item.get("unit_price", 0)
                for item in (items or [])
            ),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }


class OrderItemFactory:
    """Factory for creating test order items."""

    @staticmethod
    def create(
        item_id: Optional[str] = None,
        product_id: Optional[str] = None,
        quantity: int = 1,
        unit_price: float = 100.0,
    ) -> dict:
        """Create order item data."""
        return {
            "item_id": item_id or str(uuid.uuid4()),
            "product_id": product_id or f"prod-{uuid.uuid4().hex[:8]}",
            "quantity": quantity,
            "unit_price": unit_price,
        }


class ProductFactory:
    """Factory for creating test product data."""

    @staticmethod
    def create(
        product_id: Optional[str] = None,
        name: str = "Test Product",
        description: str = "A test product",
        price: float = 99.99,
        stock: int = 100,
    ) -> dict:
        """Create product data."""
        return {
            "product_id": product_id or str(uuid.uuid4()),
            "name": name,
            "description": description,
            "price": price,
            "stock": stock,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }


class AddressFactory:
    """Factory for creating test address data."""

    @staticmethod
    def create(
        street: str = "123 Main St",
        city: str = "Example City",
        state: str = "CA",
        zip_code: str = "12345",
        country: str = "USA",
    ) -> dict:
        """Create address data."""
        return {
            "street": street,
            "city": city,
            "state": state,
            "zip_code": zip_code,
            "country": country,
        }


# Batch creation helpers
def create_users(count: int) -> list[dict]:
    """Create multiple test users."""
    return [
        UserFactory.create(
            username=f"user{i}",
            email=f"user{i}@example.com",
        )
        for i in range(count)
    ]


def create_products(count: int) -> list[dict]:
    """Create multiple test products."""
    return [
        ProductFactory.create(
            name=f"Product {i}",
            price=10.0 * (i + 1),
        )
        for i in range(count)
    ]


def create_order_with_items(
    item_count: int = 3,
) -> dict:
    """Create order with multiple items."""
    items = [
        OrderItemFactory.create(
            product_id=f"prod-{i}",
            quantity=i + 1,
            unit_price=50.0,
        )
        for i in range(item_count)
    ]

    return OrderFactory.create(items=items)
