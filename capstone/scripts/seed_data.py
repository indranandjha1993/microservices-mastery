"""Seed sample data for the platform."""

import asyncio
import httpx
import uuid


async def seed_categories():
    """Seed product categories."""
    categories = [
        {
            "name": "Electronics",
            "description": "Electronic devices and gadgets"
        },
        {
            "name": "Books",
            "description": "Physical books and publications"
        },
        {
            "name": "Clothing",
            "description": "Apparel and fashion items"
        },
        {
            "name": "Home & Garden",
            "description": "Home furnishings and garden supplies"
        },
    ]

    async with httpx.AsyncClient() as client:
        for category in categories:
            try:
                response = await client.post(
                    "http://localhost:8002/api/v1/categories",
                    json=category,
                    timeout=5.0,
                )
                if response.status_code == 201:
                    print(f"Created category: {category['name']}")
                else:
                    print(f"Failed to create category {category['name']}: {response.text}")
            except Exception as e:
                print(f"Error creating category: {e}")


async def seed_products(category_id: str):
    """Seed sample products."""
    products = [
        {
            "category_id": category_id,
            "name": "Wireless Headphones",
            "description": "High-quality wireless headphones with noise cancellation",
            "sku": "WH-001",
            "price": 99.99,
            "cost": 50.0,
        },
        {
            "category_id": category_id,
            "name": "USB-C Cable",
            "description": "Durable USB-C charging cable",
            "sku": "UC-001",
            "price": 9.99,
            "cost": 2.0,
        },
        {
            "category_id": category_id,
            "name": "Phone Stand",
            "description": "Adjustable phone stand for desk",
            "sku": "PS-001",
            "price": 14.99,
            "cost": 5.0,
        },
    ]

    async with httpx.AsyncClient() as client:
        for product in products:
            try:
                response = await client.post(
                    "http://localhost:8002/api/v1/products",
                    json=product,
                    timeout=5.0,
                )
                if response.status_code == 201:
                    print(f"Created product: {product['name']}")
                else:
                    print(f"Failed to create product {product['name']}: {response.text}")
            except Exception as e:
                print(f"Error creating product: {e}")


async def seed_user():
    """Seed a test user."""
    user = {
        "username": "testuser",
        "email": "test@example.com",
        "password": "SecurePassword123!",
        "first_name": "Test",
        "last_name": "User",
    }

    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                "http://localhost:8001/api/v1/users/register",
                json=user,
                timeout=5.0,
            )
            if response.status_code == 201:
                print("Created test user")
                return response.json()["user"]["id"]
            else:
                print(f"Failed to create user: {response.text}")
        except Exception as e:
            print(f"Error creating user: {e}")

    return None


async def main():
    """Run seeding."""
    print("Seeding database with sample data...")
    print("")

    # Wait for services to be ready
    print("Waiting for services to be ready...")
    await asyncio.sleep(5)

    print("Creating test user...")
    user_id = await seed_user()

    print("")
    print("Creating categories...")
    await seed_categories()

    # For now, skip products as we need category IDs
    print("")
    print("Seeding complete!")


if __name__ == "__main__":
    asyncio.run(main())
