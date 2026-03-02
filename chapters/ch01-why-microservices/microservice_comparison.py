"""
Chapter 1: Microservice Comparison
Same business logic as monolith_example.py, but split into three separate FastAPI services.
Demonstrates loose coupling and independent service deployment.

Run services:
    Terminal 1: python microservice_comparison.py --service user
    Terminal 2: python microservice_comparison.py --service product
    Terminal 3: python microservice_comparison.py --service order
"""

import sys
import asyncio
import uuid
from datetime import datetime
from typing import Optional, List, Dict
from dataclasses import dataclass, asdict
import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn

# ============================================================================
# Shared Models & Schemas
# ============================================================================

@dataclass
class UserData:
    id: str
    username: str
    email: str
    created_at: datetime

    def to_dict(self) -> Dict:
        data = asdict(self)
        data['created_at'] = self.created_at.isoformat()
        return data


@dataclass
class ProductData:
    id: str
    name: str
    price: float
    stock: int
    created_at: datetime

    def to_dict(self) -> Dict:
        data = asdict(self)
        data['created_at'] = self.created_at.isoformat()
        return data


@dataclass
class OrderItemData:
    product_id: str
    quantity: int
    unit_price: float

    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class OrderData:
    id: str
    user_id: str
    items: List[OrderItemData]
    total_price: float
    status: str
    created_at: datetime

    def to_dict(self) -> Dict:
        data = asdict(self)
        data['created_at'] = self.created_at.isoformat()
        data['items'] = [item.to_dict() for item in self.items]
        return data


# Pydantic schemas for request/response
class UserSchema(BaseModel):
    username: str
    email: str


class ProductSchema(BaseModel):
    name: str
    price: float
    stock: int


class OrderItemSchema(BaseModel):
    product_id: str
    quantity: int


class OrderSchema(BaseModel):
    user_id: str
    items: List[OrderItemSchema]


# ============================================================================
# USER SERVICE
# ============================================================================

class UserService:
    def __init__(self):
        self.users_db: Dict[str, UserData] = {}
        self._seed()

    def _seed(self):
        """Initialize with sample data."""
        for i in range(3):
            user = UserData(
                id=str(uuid.uuid4()),
                username=f"user{i}",
                email=f"user{i}@example.com",
                created_at=datetime.now()
            )
            self.users_db[user.id] = user

    def list_users(self) -> List[Dict]:
        return [user.to_dict() for user in self.users_db.values()]

    def get_user(self, user_id: str) -> Optional[Dict]:
        user = self.users_db.get(user_id)
        return user.to_dict() if user else None

    def create_user(self, username: str, email: str) -> Dict:
        user = UserData(
            id=str(uuid.uuid4()),
            username=username,
            email=email,
            created_at=datetime.now()
        )
        self.users_db[user.id] = user
        return user.to_dict()

    def user_exists(self, user_id: str) -> bool:
        return user_id in self.users_db


def create_user_app() -> FastAPI:
    """Create User Service FastAPI application."""
    app = FastAPI(title="User Service")
    service = UserService()

    @app.get("/health")
    async def health():
        return {"status": "healthy"}

    @app.get("/users")
    async def list_users():
        return service.list_users()

    @app.get("/users/{user_id}")
    async def get_user(user_id: str):
        user = service.get_user(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        return user

    @app.post("/users")
    async def create_user(user: UserSchema):
        return service.create_user(user.username, user.email)

    # Internal endpoint for service-to-service validation
    @app.get("/internal/users/{user_id}/exists")
    async def user_exists(user_id: str):
        return {"exists": service.user_exists(user_id)}

    return app


# ============================================================================
# PRODUCT SERVICE
# ============================================================================

class ProductService:
    def __init__(self):
        self.products_db: Dict[str, ProductData] = {}
        self._seed()

    def _seed(self):
        """Initialize with sample data."""
        products = [
            ("Laptop", 999.99, 10),
            ("Mouse", 29.99, 100),
            ("Keyboard", 79.99, 50),
        ]
        for name, price, stock in products:
            product = ProductData(
                id=str(uuid.uuid4()),
                name=name,
                price=price,
                stock=stock,
                created_at=datetime.now()
            )
            self.products_db[product.id] = product

    def list_products(self) -> List[Dict]:
        return [product.to_dict() for product in self.products_db.values()]

    def get_product(self, product_id: str) -> Optional[Dict]:
        product = self.products_db.get(product_id)
        return product.to_dict() if product else None

    def create_product(self, name: str, price: float, stock: int) -> Dict:
        product = ProductData(
            id=str(uuid.uuid4()),
            name=name,
            price=price,
            stock=stock,
            created_at=datetime.now()
        )
        self.products_db[product.id] = product
        return product.to_dict()

    def reserve_stock(self, product_id: str, quantity: int) -> bool:
        """Attempt to reserve stock for an order."""
        product = self.products_db.get(product_id)
        if not product or product.stock < quantity:
            return False
        product.stock -= quantity
        return True

    def get_product_price(self, product_id: str) -> Optional[float]:
        """Get product price for order calculation."""
        product = self.products_db.get(product_id)
        return product.price if product else None


def create_product_app() -> FastAPI:
    """Create Product Service FastAPI application."""
    app = FastAPI(title="Product Service")
    service = ProductService()

    @app.get("/health")
    async def health():
        return {"status": "healthy"}

    @app.get("/products")
    async def list_products():
        return service.list_products()

    @app.get("/products/{product_id}")
    async def get_product(product_id: str):
        product = service.get_product(product_id)
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")
        return product

    @app.post("/products")
    async def create_product(product: ProductSchema):
        return service.create_product(product.name, product.price, product.stock)

    # Internal endpoints for service-to-service calls
    @app.post("/internal/products/{product_id}/reserve")
    async def reserve_stock(product_id: str, quantity: int):
        success = service.reserve_stock(product_id, quantity)
        if not success:
            raise HTTPException(status_code=400, detail="Insufficient stock")
        return {"reserved": True}

    @app.get("/internal/products/{product_id}/price")
    async def get_price(product_id: str):
        price = service.get_product_price(product_id)
        if price is None:
            raise HTTPException(status_code=404, detail="Product not found")
        return {"price": price}

    return app


# ============================================================================
# ORDER SERVICE
# ============================================================================

class OrderService:
    def __init__(self, user_service_url: str, product_service_url: str):
        self.orders_db: Dict[str, OrderData] = {}
        self.user_service_url = user_service_url
        self.product_service_url = product_service_url

    async def create_order(self, user_id: str, items: List[Dict]) -> Optional[OrderData]:
        """
        Create order by coordinating with User and Product services.
        This demonstrates service-to-service communication complexity.
        """
        async with httpx.AsyncClient() as client:
            # Validate user exists
            try:
                user_response = await client.get(
                    f"{self.user_service_url}/internal/users/{user_id}/exists",
                    timeout=5.0
                )
                if not user_response.json()["exists"]:
                    return None
            except Exception:
                return None

            # Process order items
            order_items = []
            total_price = 0.0

            for item in items:
                product_id = item['product_id']
                quantity = item['quantity']

                try:
                    # Get product price
                    price_response = await client.get(
                        f"{self.product_service_url}/internal/products/{product_id}/price",
                        timeout=5.0
                    )
                    unit_price = price_response.json()["price"]

                    # Reserve stock
                    await client.post(
                        f"{self.product_service_url}/internal/products/{product_id}/reserve",
                        params={"quantity": quantity},
                        timeout=5.0
                    )

                    order_items.append(OrderItemData(
                        product_id=product_id,
                        quantity=quantity,
                        unit_price=unit_price
                    ))
                    total_price += unit_price * quantity

                except Exception:
                    # Rollback on failure (simplified - in production use sagas)
                    return None

            # Create order
            order = OrderData(
                id=str(uuid.uuid4()),
                user_id=user_id,
                items=order_items,
                total_price=total_price,
                status='pending',
                created_at=datetime.now()
            )
            self.orders_db[order.id] = order
            return order

    def list_orders(self) -> List[Dict]:
        return [order.to_dict() for order in self.orders_db.values()]

    def get_order(self, order_id: str) -> Optional[Dict]:
        order = self.orders_db.get(order_id)
        return order.to_dict() if order else None


def create_order_app(user_service_url: str, product_service_url: str) -> FastAPI:
    """Create Order Service FastAPI application."""
    app = FastAPI(title="Order Service")
    service = OrderService(user_service_url, product_service_url)

    @app.get("/health")
    async def health():
        return {"status": "healthy"}

    @app.get("/orders")
    async def list_orders():
        return service.list_orders()

    @app.get("/orders/{order_id}")
    async def get_order(order_id: str):
        order = service.get_order(order_id)
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")
        return order

    @app.post("/orders")
    async def create_order(order: OrderSchema):
        result = await service.create_order(
            order.user_id,
            [item.dict() for item in order.items]
        )
        if not result:
            raise HTTPException(status_code=400, detail="Failed to create order")
        return result.to_dict()

    return app


# ============================================================================
# Main - Run Services
# ============================================================================

def run_user_service():
    """Run User Service on port 8001."""
    app = create_user_app()
    uvicorn.run(app, host="127.0.0.1", port=8001)


def run_product_service():
    """Run Product Service on port 8002."""
    app = create_product_app()
    uvicorn.run(app, host="127.0.0.1", port=8002)


def run_order_service():
    """Run Order Service on port 8003."""
    app = create_order_app(
        user_service_url="http://127.0.0.1:8001",
        product_service_url="http://127.0.0.1:8002"
    )
    uvicorn.run(app, host="127.0.0.1", port=8003)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python microservice_comparison.py --service [user|product|order]")
        sys.exit(1)

    service_type = sys.argv[2]

    if service_type == "user":
        run_user_service()
    elif service_type == "product":
        run_product_service()
    elif service_type == "order":
        run_order_service()
    else:
        print(f"Unknown service: {service_type}")
        sys.exit(1)
