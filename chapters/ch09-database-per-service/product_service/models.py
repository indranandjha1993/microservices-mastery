"""
SQLAlchemy ORM Models for Product Service

These models define the database schema for the product service.
This service has its own independent database.
"""

from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Float, Text
from sqlalchemy.ext.declarative import declarative_base
from pydantic import BaseModel

# SQLAlchemy base class
Base = declarative_base()


class ProductDB(Base):
    """Product database model"""
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String(50), unique=True, index=True, nullable=False)
    name = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    price = Column(Float, nullable=False, index=True)
    cost = Column(Float, nullable=True)
    quantity_in_stock = Column(Integer, default=0, nullable=False)
    is_available = Column(Boolean, default=True, index=True)
    is_active = Column(Boolean, default=True, index=True)
    category_id = Column(Integer, index=True, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    deleted_at = Column(DateTime, nullable=True)

    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            "id": self.id,
            "sku": self.sku,
            "name": self.name,
            "description": self.description,
            "price": self.price,
            "cost": self.cost,
            "quantity_in_stock": self.quantity_in_stock,
            "is_available": self.is_available,
            "is_active": self.is_active,
            "category_id": self.category_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "deleted_at": self.deleted_at.isoformat() if self.deleted_at else None
        }


class InventoryDB(Base):
    """Inventory tracking database model"""
    __tablename__ = "inventory"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, unique=True, index=True, nullable=False)
    total_units = Column(Integer, nullable=False)
    reserved_units = Column(Integer, default=0, nullable=False)
    damaged_units = Column(Integer, default=0, nullable=False)
    last_counted_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> dict:
        """Convert to dictionary"""
        available = self.total_units - self.reserved_units - self.damaged_units
        return {
            "id": self.id,
            "product_id": self.product_id,
            "total_units": self.total_units,
            "reserved_units": self.reserved_units,
            "damaged_units": self.damaged_units,
            "available_units": max(0, available),
            "last_counted_at": self.last_counted_at.isoformat() if self.last_counted_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }


class PriceHistoryDB(Base):
    """Product price history tracking"""
    __tablename__ = "price_history"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, index=True, nullable=False)
    old_price = Column(Float, nullable=False)
    new_price = Column(Float, nullable=False)
    change_reason = Column(String(200), nullable=True)
    changed_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)
    changed_by = Column(String(100), nullable=True)

    def to_dict(self) -> dict:
        """Convert to dictionary"""
        price_change = self.new_price - self.old_price
        percent_change = (price_change / self.old_price * 100) if self.old_price != 0 else 0

        return {
            "id": self.id,
            "product_id": self.product_id,
            "old_price": self.old_price,
            "new_price": self.new_price,
            "price_change": price_change,
            "percent_change": percent_change,
            "change_reason": self.change_reason,
            "changed_at": self.changed_at.isoformat() if self.changed_at else None,
            "changed_by": self.changed_by
        }


# Pydantic schemas for API validation and documentation

class ProductBase(BaseModel):
    """Base product schema"""
    sku: str
    name: str
    description: Optional[str] = None
    price: float
    cost: Optional[float] = None
    quantity_in_stock: int = 0
    category_id: Optional[int] = None


class ProductCreate(ProductBase):
    """Schema for creating a product"""
    pass


class ProductUpdate(BaseModel):
    """Schema for updating a product"""
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    cost: Optional[float] = None
    quantity_in_stock: Optional[int] = None
    is_available: Optional[bool] = None
    is_active: Optional[bool] = None
    category_id: Optional[int] = None


class Product(ProductBase):
    """Product response schema"""
    id: int
    is_available: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class InventoryBase(BaseModel):
    """Base inventory schema"""
    total_units: int
    reserved_units: int = 0
    damaged_units: int = 0


class InventoryCreate(InventoryBase):
    """Schema for creating inventory"""
    product_id: int


class InventoryUpdate(BaseModel):
    """Schema for updating inventory"""
    total_units: Optional[int] = None
    reserved_units: Optional[int] = None
    damaged_units: Optional[int] = None


class Inventory(InventoryBase):
    """Inventory response schema"""
    id: int
    product_id: int
    available_units: int
    last_counted_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PriceHistory(BaseModel):
    """Price history response schema"""
    id: int
    product_id: int
    old_price: float
    new_price: float
    price_change: float
    percent_change: float
    change_reason: Optional[str] = None
    changed_at: datetime
    changed_by: Optional[str] = None

    class Config:
        from_attributes = True


class ProductWithInventory(Product):
    """Product with inventory information"""
    inventory: Optional[Inventory] = None
