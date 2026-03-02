"""
Chapter 1: Monolith Example
Simple Flask-based e-commerce application with all business logic in one app.
Demonstrates the traditional monolithic architecture approach.
"""

from datetime import datetime
from typing import Optional, Dict, List
from dataclasses import dataclass, asdict
from flask import Flask, jsonify, request
import uuid

# ============================================================================
# Models (All in Memory - For Demo Purposes)
# ============================================================================

@dataclass
class User:
    """User domain model."""
    id: str
    username: str
    email: str
    created_at: datetime

    def to_dict(self) -> Dict:
        data = asdict(self)
        data['created_at'] = self.created_at.isoformat()
        return data


@dataclass
class Product:
    """Product domain model."""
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
class OrderItem:
    """Individual item in an order."""
    product_id: str
    quantity: int
    unit_price: float

    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class Order:
    """Order domain model."""
    id: str
    user_id: str
    items: List[OrderItem]
    total_price: float
    status: str
    created_at: datetime

    def to_dict(self) -> Dict:
        data = asdict(self)
        data['created_at'] = self.created_at.isoformat()
        data['items'] = [item.to_dict() for item in self.items]
        return data


# ============================================================================
# In-Memory Storage (Simulating Database)
# ============================================================================

users_db: Dict[str, User] = {}
products_db: Dict[str, Product] = {}
orders_db: Dict[str, Order] = {}

# Seed initial data
def seed_database() -> None:
    """Initialize database with sample data."""
    # Create users
    user1 = User(
        id=str(uuid.uuid4()),
        username="alice",
        email="alice@example.com",
        created_at=datetime.now()
    )
    user2 = User(
        id=str(uuid.uuid4()),
        username="bob",
        email="bob@example.com",
        created_at=datetime.now()
    )
    users_db[user1.id] = user1
    users_db[user2.id] = user2

    # Create products
    product1 = Product(
        id=str(uuid.uuid4()),
        name="Laptop",
        price=999.99,
        stock=10,
        created_at=datetime.now()
    )
    product2 = Product(
        id=str(uuid.uuid4()),
        name="Mouse",
        price=29.99,
        stock=100,
        created_at=datetime.now()
    )
    products_db[product1.id] = product1
    products_db[product2.id] = product2


# ============================================================================
# Service Logic (Business Rules)
# ============================================================================

def validate_user(user_id: str) -> Optional[User]:
    """Validate that user exists."""
    return users_db.get(user_id)


def validate_product(product_id: str) -> Optional[Product]:
    """Validate that product exists and has stock."""
    return products_db.get(product_id)


def create_order(user_id: str, items: List[Dict]) -> Optional[Order]:
    """
    Create an order after validating user and products.
    Demonstrates tight coupling - order service needs to know about users and products.
    """
    # Validate user exists
    user = validate_user(user_id)
    if not user:
        return None

    order_items = []
    total_price = 0.0

    # Validate and process each item
    for item in items:
        product = validate_product(item['product_id'])
        if not product or product.stock < item['quantity']:
            return None

        unit_price = product.price
        order_items.append(OrderItem(
            product_id=product.id,
            quantity=item['quantity'],
            unit_price=unit_price
        ))
        total_price += unit_price * item['quantity']

        # Update stock (side effect)
        product.stock -= item['quantity']

    # Create order
    order = Order(
        id=str(uuid.uuid4()),
        user_id=user_id,
        items=order_items,
        total_price=total_price,
        status='pending',
        created_at=datetime.now()
    )
    orders_db[order.id] = order
    return order


# ============================================================================
# Flask Application
# ============================================================================

app = Flask(__name__)


# --- User Endpoints ---

@app.route('/users', methods=['GET'])
def list_users():
    """Get all users."""
    return jsonify([user.to_dict() for user in users_db.values()])


@app.route('/users/<user_id>', methods=['GET'])
def get_user(user_id: str):
    """Get a specific user."""
    user = users_db.get(user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    return jsonify(user.to_dict())


@app.route('/users', methods=['POST'])
def create_user():
    """Create a new user."""
    data = request.json
    user = User(
        id=str(uuid.uuid4()),
        username=data['username'],
        email=data['email'],
        created_at=datetime.now()
    )
    users_db[user.id] = user
    return jsonify(user.to_dict()), 201


# --- Product Endpoints ---

@app.route('/products', methods=['GET'])
def list_products():
    """Get all products."""
    return jsonify([product.to_dict() for product in products_db.values()])


@app.route('/products/<product_id>', methods=['GET'])
def get_product(product_id: str):
    """Get a specific product."""
    product = products_db.get(product_id)
    if not product:
        return jsonify({'error': 'Product not found'}), 404
    return jsonify(product.to_dict())


@app.route('/products', methods=['POST'])
def create_product():
    """Create a new product."""
    data = request.json
    product = Product(
        id=str(uuid.uuid4()),
        name=data['name'],
        price=data['price'],
        stock=data['stock'],
        created_at=datetime.now()
    )
    products_db[product.id] = product
    return jsonify(product.to_dict()), 201


# --- Order Endpoints ---

@app.route('/orders', methods=['GET'])
def list_orders():
    """Get all orders."""
    return jsonify([order.to_dict() for order in orders_db.values()])


@app.route('/orders/<order_id>', methods=['GET'])
def get_order(order_id: str):
    """Get a specific order."""
    order = orders_db.get(order_id)
    if not order:
        return jsonify({'error': 'Order not found'}), 404
    return jsonify(order.to_dict())


@app.route('/orders', methods=['POST'])
def create_order_endpoint():
    """Create a new order."""
    data = request.json
    order = create_order(data['user_id'], data['items'])
    if not order:
        return jsonify({'error': 'Failed to create order'}), 400
    return jsonify(order.to_dict()), 201


# --- Health Check ---

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint."""
    return jsonify({'status': 'healthy'})


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    seed_database()
    app.run(debug=True, port=5000)
