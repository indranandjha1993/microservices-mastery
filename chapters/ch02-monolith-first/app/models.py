"""
SQLAlchemy ORM models for the e-commerce monolith.
Defines the database schema and relationships.
"""

from datetime import datetime
from typing import Optional, List
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Table, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


# Association table for many-to-many relationship between orders and products
order_items_association = Table(
    'order_items',
    Base.metadata,
    Column('order_id', Integer, ForeignKey('orders.id', ondelete='CASCADE'), primary_key=True),
    Column('product_id', Integer, ForeignKey('products.id'), primary_key=True),
    Column('quantity', Integer, nullable=False),
    Column('unit_price', Float, nullable=False),
)


class User(Base):
    """
    User model representing a customer in the e-commerce system.
    """
    __tablename__ = 'users'

    id: int = Column(Integer, primary_key=True, index=True)
    username: str = Column(String, unique=True, index=True, nullable=False)
    email: str = Column(String, unique=True, index=True, nullable=False)
    full_name: Optional[str] = Column(String, nullable=True)
    is_active: bool = Column(Boolean, default=True, nullable=False)
    created_at: datetime = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: datetime = Column(DateTime(timezone=True), onupdate=func.now(), nullable=True)

    # Relationships
    orders: List['Order'] = relationship('Order', back_populates='user', cascade='all, delete-orphan')

    def __repr__(self) -> str:
        return f"<User(id={self.id}, username={self.username}, email={self.email})>"


class Product(Base):
    """
    Product model representing items available for purchase.
    """
    __tablename__ = 'products'

    id: int = Column(Integer, primary_key=True, index=True)
    name: str = Column(String, index=True, nullable=False)
    description: Optional[str] = Column(String, nullable=True)
    price: float = Column(Float, nullable=False)
    stock: int = Column(Integer, default=0, nullable=False)
    is_available: bool = Column(Boolean, default=True, nullable=False)
    created_at: datetime = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: datetime = Column(DateTime(timezone=True), onupdate=func.now(), nullable=True)

    # Relationships
    orders: List['Order'] = relationship(
        'Order',
        secondary=order_items_association,
        back_populates='products',
        lazy='selectin'
    )

    def __repr__(self) -> str:
        return f"<Product(id={self.id}, name={self.name}, price={self.price}, stock={self.stock})>"


class Order(Base):
    """
    Order model representing a purchase made by a user.
    """
    __tablename__ = 'orders'

    id: int = Column(Integer, primary_key=True, index=True)
    user_id: int = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    total_price: float = Column(Float, nullable=False)
    status: str = Column(String, default='pending', nullable=False)  # pending, confirmed, shipped, delivered, cancelled
    created_at: datetime = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: datetime = Column(DateTime(timezone=True), onupdate=func.now(), nullable=True)

    # Relationships
    user: User = relationship('User', back_populates='orders')
    products: List[Product] = relationship(
        'Product',
        secondary=order_items_association,
        back_populates='orders',
        lazy='selectin'
    )

    def __repr__(self) -> str:
        return f"<Order(id={self.id}, user_id={self.user_id}, status={self.status}, total={self.total_price})>"
