"""Pydantic schemas for the payment service."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class PaymentRequest(BaseModel):
    """Schema for payment processing request."""

    order_id: str
    user_id: str
    amount: float = Field(..., gt=0)
    currency: str = "USD"
    payment_method: str


class PaymentResponse(BaseModel):
    """Schema for payment API response."""

    id: str
    order_id: str
    user_id: str
    amount: float
    currency: str
    status: str
    payment_method: str
    transaction_id: Optional[str]
    error_message: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PaymentRefundRequest(BaseModel):
    """Schema for payment refund request."""

    reason: str
    amount: Optional[float] = None


class TransactionResponse(BaseModel):
    """Schema for transaction response."""

    id: str
    payment_id: str
    transaction_id: Optional[str]
    status: str
    amount: float
    message: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True
