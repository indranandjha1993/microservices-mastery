"""
Event Schemas
Pydantic models for Kafka events.
"""

from datetime import datetime
from typing import Any, Dict
from pydantic import BaseModel, Field


class Event(BaseModel):
    """Base event class."""

    event_id: str = Field(default_factory=lambda: str(datetime.utcnow().timestamp()))
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    event_type: str
    data: Dict[str, Any]

    def __str__(self) -> str:
        return f"{self.event_type}({self.event_id})"


class OrderCreatedEvent(BaseModel):
    """Event published when order is created."""

    event_id: str = Field(default_factory=lambda: str(datetime.utcnow().timestamp()))
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    order_id: str
    user_id: str
    total_amount: float
    items: list

    def to_kafka_message(self) -> str:
        """Convert to Kafka message format."""
        return self.model_dump_json()


class OrderShippedEvent(BaseModel):
    """Event published when order is shipped."""

    event_id: str = Field(default_factory=lambda: str(datetime.utcnow().timestamp()))
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    order_id: str
    user_id: str
    tracking_number: str
    carrier: str

    def to_kafka_message(self) -> str:
        """Convert to Kafka message format."""
        return self.model_dump_json()


class OrderDeliveredEvent(BaseModel):
    """Event published when order is delivered."""

    event_id: str = Field(default_factory=lambda: str(datetime.utcnow().timestamp()))
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    order_id: str
    user_id: str
    delivered_at: datetime

    def to_kafka_message(self) -> str:
        """Convert to Kafka message format."""
        return self.model_dump_json()


class PaymentProcessedEvent(BaseModel):
    """Event published when payment is processed."""

    event_id: str = Field(default_factory=lambda: str(datetime.utcnow().timestamp()))
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    order_id: str
    user_id: str
    amount: float
    payment_method: str
    status: str

    def to_kafka_message(self) -> str:
        """Convert to Kafka message format."""
        return self.model_dump_json()


class InventoryReservedEvent(BaseModel):
    """Event published when inventory is reserved."""

    event_id: str = Field(default_factory=lambda: str(datetime.utcnow().timestamp()))
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    order_id: str
    product_id: str
    quantity: int
    reserved_at: datetime

    def to_kafka_message(self) -> str:
        """Convert to Kafka message format."""
        return self.model_dump_json()
