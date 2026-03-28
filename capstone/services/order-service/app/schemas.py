"""Pydantic schemas for the order service."""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class AddressSchema(BaseModel):
    """Address schema."""

    street: str
    city: str
    state: str
    postal_code: str
    country: str
    phone: Optional[str] = None


class OrderItemCreate(BaseModel):
    """Order item creation schema."""

    product_id: str
    quantity: int = Field(..., gt=0)
    price_per_unit: float = Field(..., gt=0)


class OrderCreate(BaseModel):
    """Order creation schema."""

    user_id: str
    items: List[OrderItemCreate]
    total_amount: float = Field(..., gt=0)
    currency: str = "USD"
    shipping_address: AddressSchema
    billing_address: Optional[AddressSchema] = None
    notes: Optional[str] = None


class OrderItemResponse(BaseModel):
    """Order item response schema."""

    id: str
    product_id: str
    product_name: Optional[str]
    quantity: int
    price_per_unit: float
    subtotal: Optional[float] = None
    created_at: datetime

    class Config:
        from_attributes = True

    @property
    def subtotal(self) -> float:
        return self.quantity * self.price_per_unit


class OrderResponse(BaseModel):
    """Order response schema."""

    id: str
    user_id: str
    status: str
    total_amount: float
    currency: str
    items: List[OrderItemResponse]
    shipping_address: dict
    billing_address: Optional[dict]
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class OrderStatusUpdate(BaseModel):
    """Order status update schema."""

    status: str
    notes: Optional[str] = None
