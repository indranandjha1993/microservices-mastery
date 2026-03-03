"""
Pydantic schemas for request/response validation and serialization.
Keeps business logic separate from API contracts.
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, EmailStr, field_validator


# ============================================================================
# User Schemas
# ============================================================================

class UserBase(BaseModel):
    """Base schema with common user fields."""
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    full_name: Optional[str] = Field(None, max_length=100)


class UserCreate(UserBase):
    """Schema for creating a new user."""
    pass


class UserUpdate(BaseModel):
    """Schema for updating a user."""
    email: Optional[EmailStr] = None
    full_name: Optional[str] = Field(None, max_length=100)
    is_active: Optional[bool] = None


class UserResponse(UserBase):
    """Schema for returning user data."""
    id: int
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime]

    model_config = {"from_attributes": True}


class UserListResponse(BaseModel):
    """Schema for paginated user list."""
    total: int
    skip: int
    limit: int
    items: List[UserResponse]


# ============================================================================
# Product Schemas
# ============================================================================

class ProductBase(BaseModel):
    """Base schema with common product fields."""
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    price: float = Field(..., gt=0)
    stock: int = Field(default=0, ge=0)


class ProductCreate(ProductBase):
    """Schema for creating a new product."""
    pass


class ProductUpdate(BaseModel):
    """Schema for updating a product."""
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    price: Optional[float] = Field(None, gt=0)
    stock: Optional[int] = Field(None, ge=0)
    is_available: Optional[bool] = None


class ProductResponse(ProductBase):
    """Schema for returning product data."""
    id: int
    is_available: bool
    created_at: datetime
    updated_at: Optional[datetime]

    model_config = {"from_attributes": True}


class ProductListResponse(BaseModel):
    """Schema for paginated product list."""
    total: int
    skip: int
    limit: int
    items: List[ProductResponse]


# ============================================================================
# Order Item Schemas
# ============================================================================

class OrderItemBase(BaseModel):
    """Base schema for order items."""
    product_id: int
    quantity: int = Field(..., gt=0)

    @field_validator('product_id')
    @classmethod
    def validate_product_id(cls, v: int) -> int:
        """Ensure product_id is positive."""
        if v <= 0:
            raise ValueError('product_id must be positive')
        return v


class OrderItemResponse(OrderItemBase):
    """Schema for returning order item data."""
    unit_price: float

    model_config = {"from_attributes": True}


# ============================================================================
# Order Schemas
# ============================================================================

class OrderCreate(BaseModel):
    """Schema for creating a new order."""
    user_id: int = Field(..., gt=0)
    items: List[OrderItemBase] = Field(..., min_length=1)


class OrderStatusUpdate(BaseModel):
    """Schema for updating order status."""
    status: str = Field(..., min_length=1, max_length=50)

    @field_validator('status')
    @classmethod
    def validate_status(cls, v: str) -> str:
        """Validate that status is one of the allowed values."""
        allowed_statuses = {'pending', 'confirmed', 'shipped', 'delivered', 'cancelled'}
        if v.lower() not in allowed_statuses:
            raise ValueError(f'status must be one of: {", ".join(allowed_statuses)}')
        return v.lower()


class OrderResponse(BaseModel):
    """Schema for returning order data."""
    id: int
    user_id: int
    total_price: float
    status: str
    created_at: datetime
    updated_at: Optional[datetime]
    items: List[OrderItemResponse]

    model_config = {"from_attributes": True}


class OrderDetailedResponse(OrderResponse):
    """Extended order response with user information."""
    user: UserResponse


class OrderListResponse(BaseModel):
    """Schema for paginated order list."""
    total: int
    skip: int
    limit: int
    items: List[OrderResponse]


# ============================================================================
# Health Check
# ============================================================================

class HealthResponse(BaseModel):
    """Schema for health check response."""
    status: str
    timestamp: datetime
