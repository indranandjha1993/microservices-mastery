"""Pydantic schemas for the product service."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class CategoryCreate(BaseModel):
    """Schema for creating a category."""

    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None


class CategoryResponse(BaseModel):
    """Schema for category API response."""

    id: str
    name: str
    description: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ProductCreate(BaseModel):
    """Schema for creating a product."""

    category_id: str
    name: str = Field(..., min_length=1, max_length=200)
    description: str
    sku: str = Field(..., min_length=1, max_length=100)
    price: float = Field(..., gt=0)
    cost: Optional[float] = None
    weight: Optional[float] = None


class ProductUpdate(BaseModel):
    """Schema for updating a product."""

    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    cost: Optional[float] = None
    weight: Optional[float] = None
    is_active: Optional[bool] = None


class ProductResponse(BaseModel):
    """Schema for product API response."""

    id: str
    category_id: str
    name: str
    description: Optional[str]
    sku: str
    price: float
    cost: Optional[float]
    weight: Optional[float]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class InventoryResponse(BaseModel):
    """Schema for inventory response."""

    id: str
    product_id: str
    quantity_available: int
    quantity_reserved: int
    reorder_level: int
    last_updated: datetime

    class Config:
        from_attributes = True

    @property
    def quantity_on_hand(self) -> int:
        return self.quantity_available + self.quantity_reserved


class InventoryUpdate(BaseModel):
    """Schema for updating inventory."""

    quantity_available: Optional[int] = None
    quantity_reserved: Optional[int] = None
    reorder_level: Optional[int] = None


class ProductWithInventoryResponse(BaseModel):
    """Schema for product with inventory data."""

    product: ProductResponse
    inventory: InventoryResponse


class SearchProductsRequest(BaseModel):
    """Schema for product search request."""

    query: Optional[str] = None
    category_id: Optional[str] = None
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    skip: int = 0
    limit: int = 100
