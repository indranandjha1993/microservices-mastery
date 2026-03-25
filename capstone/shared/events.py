"""
Event schemas for the e-commerce platform using Pydantic v2.
All microservices publish and consume these events via Kafka.
"""

from datetime import datetime
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


class OrderStatus(str, Enum):
    """Order lifecycle statuses."""
    PENDING = "pending"
    CONFIRMED = "confirmed"
    PROCESSING = "processing"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"
    FAILED = "failed"


class PaymentStatus(str, Enum):
    """Payment transaction statuses."""
    INITIATED = "initiated"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"


class EventType(str, Enum):
    """Event type enumeration for routing and filtering."""
    USER_CREATED = "user.created"
    USER_UPDATED = "user.updated"
    ORDER_PLACED = "order.placed"
    ORDER_CONFIRMED = "order.confirmed"
    ORDER_CANCELLED = "order.cancelled"
    INVENTORY_RESERVED = "inventory.reserved"
    INVENTORY_RELEASED = "inventory.released"
    PAYMENT_INITIATED = "payment.initiated"
    PAYMENT_PROCESSED = "payment.processed"
    PAYMENT_FAILED = "payment.failed"
    NOTIFICATION_SENT = "notification.sent"


class BaseEvent(BaseModel):
    """Base event model with common fields."""
    event_type: EventType
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    correlation_id: str = Field(..., description="Unique ID for tracing across services")
    source_service: str
    version: str = "1.0"

    class Config:
        use_enum_values = True


class UserCreatedEvent(BaseEvent):
    """Published when a new user registers."""
    event_type: EventType = EventType.USER_CREATED
    user_id: str
    email: str
    username: str
    created_at: datetime


class UserUpdatedEvent(BaseEvent):
    """Published when user profile is updated."""
    event_type: EventType = EventType.USER_UPDATED
    user_id: str
    email: str
    username: str
    updated_at: datetime


class OrderPlacedEvent(BaseEvent):
    """Published when a new order is placed."""
    event_type: EventType = EventType.ORDER_PLACED
    order_id: str
    user_id: str
    total_amount: float
    currency: str = "USD"
    items: List[dict]  # List of {product_id, quantity, price}
    shipping_address: dict
    created_at: datetime


class OrderConfirmedEvent(BaseEvent):
    """Published when order is confirmed and payment is processed."""
    event_type: EventType = EventType.ORDER_CONFIRMED
    order_id: str
    user_id: str
    total_amount: float
    currency: str = "USD"
    confirmed_at: datetime


class OrderCancelledEvent(BaseEvent):
    """Published when an order is cancelled."""
    event_type: EventType = EventType.ORDER_CANCELLED
    order_id: str
    user_id: str
    reason: str
    cancelled_at: datetime


class InventoryReservedEvent(BaseEvent):
    """Published when inventory is reserved for an order."""
    event_type: EventType = EventType.INVENTORY_RESERVED
    product_id: str
    order_id: str
    quantity: int
    reserved_at: datetime


class InventoryReleasedEvent(BaseEvent):
    """Published when reserved inventory is released (e.g., on cancellation)."""
    event_type: EventType = EventType.INVENTORY_RELEASED
    product_id: str
    order_id: str
    quantity: int
    released_at: datetime


class PaymentInitiatedEvent(BaseEvent):
    """Published when payment processing starts."""
    event_type: EventType = EventType.PAYMENT_INITIATED
    payment_id: str
    order_id: str
    user_id: str
    amount: float
    currency: str = "USD"
    initiated_at: datetime


class PaymentProcessedEvent(BaseEvent):
    """Published when payment is successfully processed."""
    event_type: EventType = EventType.PAYMENT_PROCESSED
    payment_id: str
    order_id: str
    user_id: str
    amount: float
    currency: str = "USD"
    transaction_id: str
    processed_at: datetime


class PaymentFailedEvent(BaseEvent):
    """Published when payment processing fails."""
    event_type: EventType = EventType.PAYMENT_FAILED
    payment_id: str
    order_id: str
    user_id: str
    amount: float
    currency: str = "USD"
    error_message: str
    failed_at: datetime


class NotificationSentEvent(BaseEvent):
    """Published when a notification is sent to the user."""
    event_type: EventType = EventType.NOTIFICATION_SENT
    notification_id: str
    user_id: str
    email: str
    notification_type: str  # e.g., "order_confirmation", "payment_receipt"
    template_id: str
    sent_at: datetime


# Event union type for type hints
EventUnion = (
    UserCreatedEvent
    | UserUpdatedEvent
    | OrderPlacedEvent
    | OrderConfirmedEvent
    | OrderCancelledEvent
    | InventoryReservedEvent
    | InventoryReleasedEvent
    | PaymentInitiatedEvent
    | PaymentProcessedEvent
    | PaymentFailedEvent
    | NotificationSentEvent
)
