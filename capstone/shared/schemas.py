"""
Shared Data Transfer Objects (DTOs) for the e-commerce platform.
These schemas are used across microservices for API contracts.
"""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field


class BaseDTO(BaseModel):
    """Base DTO with common configuration."""

    class Config:
        from_attributes = True


class CategoryDTO(BaseDTO):
    """Category data transfer object."""

    id: Optional[str] = None
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    created_at: Optional[datetime] = None


class ProductDTO(BaseDTO):
    """Product data transfer object."""

    id: Optional[str] = None
    name: str = Field(..., min_length=1, max_length=200)
    description: str
    price: float = Field(..., gt=0)
    category_id: str
    category: Optional[CategoryDTO] = None
    stock_quantity: int = Field(..., ge=0)
    sku: str = Field(..., unique=True)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class UserDTO(BaseDTO):
    """User data transfer object."""

    id: Optional[str] = None
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    is_active: bool = True
    created_at: Optional[datetime] = None


class OrderItemDTO(BaseDTO):
    """Order item (line item) data transfer object."""

    product_id: str
    product_name: Optional[str] = None
    quantity: int = Field(..., gt=0)
    price_per_unit: float = Field(..., gt=0)
    subtotal: Optional[float] = None


class AddressDTO(BaseDTO):
    """Shipping/billing address data transfer object."""

    street: str
    city: str
    state: str
    postal_code: str
    country: str
    phone: Optional[str] = None


class OrderDTO(BaseDTO):
    """Order data transfer object."""

    id: Optional[str] = None
    user_id: str
    items: List[OrderItemDTO]
    total_amount: float = Field(..., gt=0)
    currency: str = "USD"
    status: Optional[str] = "pending"
    shipping_address: AddressDTO
    billing_address: Optional[AddressDTO] = None
    notes: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class PaymentDTO(BaseDTO):
    """Payment data transfer object."""

    id: Optional[str] = None
    order_id: str
    user_id: str
    amount: float = Field(..., gt=0)
    currency: str = "USD"
    status: Optional[str] = "initiated"
    payment_method: str  # "credit_card", "debit_card", "paypal"
    transaction_id: Optional[str] = None
    error_message: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class NotificationDTO(BaseDTO):
    """Notification data transfer object."""

    id: Optional[str] = None
    user_id: str
    email: str
    notification_type: str
    subject: str
    body: str
    sent_at: Optional[datetime] = None
