"""
Kafka Event Schemas

This module defines the structure of events using Pydantic models.
These schemas ensure type safety and enable schema validation.
"""

from typing import Optional, Dict, Any
from datetime import datetime, timezone
from enum import Enum
from pydantic import BaseModel, Field
import uuid


class EventType(str, Enum):
    """Event types"""
    USER_CREATED = "user.created"
    USER_UPDATED = "user.updated"
    USER_DELETED = "user.deleted"
    PRODUCT_CREATED = "product.created"
    PRODUCT_UPDATED = "product.updated"
    PRODUCT_DELETED = "product.deleted"
    ORDER_CREATED = "order.created"
    ORDER_UPDATED = "order.updated"
    ORDER_CANCELLED = "order.cancelled"
    INVENTORY_UPDATED = "inventory.updated"
    PAYMENT_PROCESSED = "payment.processed"
    PAYMENT_FAILED = "payment.failed"


class BaseEvent(BaseModel):
    """Base event schema"""
    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_type: EventType
    aggregate_id: str
    aggregate_type: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    version: int = 1
    metadata: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        use_enum_values = True


class UserCreatedEvent(BaseEvent):
    """User created event"""
    event_type: EventType = EventType.USER_CREATED
    aggregate_type: str = "User"

    email: str
    first_name: str
    last_name: str
    is_active: bool = True


class UserUpdatedEvent(BaseEvent):
    """User updated event"""
    event_type: EventType = EventType.USER_UPDATED
    aggregate_type: str = "User"

    email: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    is_active: Optional[bool] = None


class UserDeletedEvent(BaseEvent):
    """User deleted event"""
    event_type: EventType = EventType.USER_DELETED
    aggregate_type: str = "User"

    email: str


class ProductCreatedEvent(BaseEvent):
    """Product created event"""
    event_type: EventType = EventType.PRODUCT_CREATED
    aggregate_type: str = "Product"

    sku: str
    name: str
    description: Optional[str] = None
    price: float
    quantity_in_stock: int = 0


class ProductUpdatedEvent(BaseEvent):
    """Product updated event"""
    event_type: EventType = EventType.PRODUCT_UPDATED
    aggregate_type: str = "Product"

    sku: str
    name: Optional[str] = None
    price: Optional[float] = None
    quantity_in_stock: Optional[int] = None


class ProductDeletedEvent(BaseEvent):
    """Product deleted event"""
    event_type: EventType = EventType.PRODUCT_DELETED
    aggregate_type: str = "Product"

    name: str
    sku: str


class OrderCreatedEvent(BaseEvent):
    """Order created event"""
    event_type: EventType = EventType.ORDER_CREATED
    aggregate_type: str = "Order"

    user_id: str
    total_amount: float
    items_count: int
    status: str = "pending"


class OrderUpdatedEvent(BaseEvent):
    """Order updated event"""
    event_type: EventType = EventType.ORDER_UPDATED
    aggregate_type: str = "Order"

    user_id: str
    status: str
    updated_fields: Dict[str, Any]


class OrderCancelledEvent(BaseEvent):
    """Order cancelled event"""
    event_type: EventType = EventType.ORDER_CANCELLED
    aggregate_type: str = "Order"

    user_id: str
    reason: str


class InventoryUpdatedEvent(BaseEvent):
    """Inventory updated event"""
    event_type: EventType = EventType.INVENTORY_UPDATED
    aggregate_type: str = "Inventory"

    product_id: str
    total_units: int
    reserved_units: int
    available_units: int


class PaymentProcessedEvent(BaseEvent):
    """Payment processed event"""
    event_type: EventType = EventType.PAYMENT_PROCESSED
    aggregate_type: str = "Payment"

    order_id: str
    user_id: str
    amount: float
    currency: str = "USD"
    payment_method: str
    transaction_id: str


class PaymentFailedEvent(BaseEvent):
    """Payment failed event"""
    event_type: EventType = EventType.PAYMENT_FAILED
    aggregate_type: str = "Payment"

    order_id: str
    user_id: str
    amount: float
    failure_reason: str
    retry_count: int = 0


# Event factory
def create_event(event_type: EventType, aggregate_id: str, data: Dict[str, Any]) -> BaseEvent:
    """Create event from type and data"""

    # Map event types to event classes
    event_map = {
        EventType.USER_CREATED: UserCreatedEvent,
        EventType.USER_UPDATED: UserUpdatedEvent,
        EventType.USER_DELETED: UserDeletedEvent,
        EventType.PRODUCT_CREATED: ProductCreatedEvent,
        EventType.PRODUCT_UPDATED: ProductUpdatedEvent,
        EventType.PRODUCT_DELETED: ProductDeletedEvent,
        EventType.ORDER_CREATED: OrderCreatedEvent,
        EventType.ORDER_UPDATED: OrderUpdatedEvent,
        EventType.ORDER_CANCELLED: OrderCancelledEvent,
        EventType.INVENTORY_UPDATED: InventoryUpdatedEvent,
        EventType.PAYMENT_PROCESSED: PaymentProcessedEvent,
        EventType.PAYMENT_FAILED: PaymentFailedEvent,
    }

    event_class = event_map.get(event_type, BaseEvent)

    return event_class(
        aggregate_id=aggregate_id,
        event_type=event_type,
        **data
    )
