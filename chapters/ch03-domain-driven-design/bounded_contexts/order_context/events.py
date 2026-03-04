"""
Order Bounded Context - Domain Events
Immutable records of significant business occurrences.
Used for async communication between bounded contexts.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict


class DomainEvent(ABC):
    """
    Base class for all domain events.
    Events are immutable records of what happened in the domain.
    """

    def __init__(self):
        """Initialize domain event."""
        self.event_id = str(datetime.now().timestamp())
        self.occurred_at = datetime.now()

    @abstractmethod
    def to_dict(self) -> Dict[str, Any]:
        """Convert event to dictionary."""
        pass

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}(id={self.event_id})>"


class OrderCreated(DomainEvent):
    """
    Published when a new order is created.
    Other services can subscribe to this event to:
    - Update inventory
    - Send confirmation email
    - Create shipping task
    """

    def __init__(
        self,
        order_id: str,
        user_id: str,
        total_price: float,
        currency: str = "USD",
    ):
        """Initialize OrderCreated event."""
        super().__init__()
        self.order_id = order_id
        self.user_id = user_id
        self.total_price = total_price
        self.currency = currency

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "event_type": "order.created",
            "event_id": self.event_id,
            "order_id": self.order_id,
            "user_id": self.user_id,
            "total_price": self.total_price,
            "currency": self.currency,
            "occurred_at": self.occurred_at.isoformat(),
        }

    def __repr__(self) -> str:
        return f"<OrderCreated(order={self.order_id})>"


class OrderConfirmed(DomainEvent):
    """
    Published when an order is confirmed.
    Indicates payment has been processed and order is ready for fulfillment.
    """

    def __init__(self, order_id: str, user_id: str):
        """Initialize OrderConfirmed event."""
        super().__init__()
        self.order_id = order_id
        self.user_id = user_id

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "event_type": "order.confirmed",
            "event_id": self.event_id,
            "order_id": self.order_id,
            "user_id": self.user_id,
            "occurred_at": self.occurred_at.isoformat(),
        }

    def __repr__(self) -> str:
        return f"<OrderConfirmed(order={self.order_id})>"


class OrderShipped(DomainEvent):
    """
    Published when an order is shipped.
    Triggers notification to customer with tracking information.
    """

    def __init__(
        self,
        order_id: str,
        user_id: str,
        tracking_number: str,
        carrier: str,
    ):
        """Initialize OrderShipped event."""
        super().__init__()
        self.order_id = order_id
        self.user_id = user_id
        self.tracking_number = tracking_number
        self.carrier = carrier

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "event_type": "order.shipped",
            "event_id": self.event_id,
            "order_id": self.order_id,
            "user_id": self.user_id,
            "tracking_number": self.tracking_number,
            "carrier": self.carrier,
            "occurred_at": self.occurred_at.isoformat(),
        }

    def __repr__(self) -> str:
        return f"<OrderShipped(order={self.order_id})>"


class OrderDelivered(DomainEvent):
    """
    Published when an order is delivered.
    Triggers delivery confirmation and potentially enables returns.
    """

    def __init__(self, order_id: str, user_id: str):
        """Initialize OrderDelivered event."""
        super().__init__()
        self.order_id = order_id
        self.user_id = user_id

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "event_type": "order.delivered",
            "event_id": self.event_id,
            "order_id": self.order_id,
            "user_id": self.user_id,
            "occurred_at": self.occurred_at.isoformat(),
        }

    def __repr__(self) -> str:
        return f"<OrderDelivered(order={self.order_id})>"


class OrderCancelled(DomainEvent):
    """
    Published when an order is cancelled.
    Triggers refund processing and inventory restoration.
    """

    def __init__(
        self,
        order_id: str,
        user_id: str,
        reason: str,
    ):
        """Initialize OrderCancelled event."""
        super().__init__()
        self.order_id = order_id
        self.user_id = user_id
        self.reason = reason

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "event_type": "order.cancelled",
            "event_id": self.event_id,
            "order_id": self.order_id,
            "user_id": self.user_id,
            "reason": self.reason,
            "occurred_at": self.occurred_at.isoformat(),
        }

    def __repr__(self) -> str:
        return f"<OrderCancelled(order={self.order_id})>"


class OrderReturnInitiated(DomainEvent):
    """
    Published when a customer initiates a return.
    Triggers return authorization and shipping label generation.
    """

    def __init__(
        self,
        order_id: str,
        user_id: str,
        reason: str,
    ):
        """Initialize OrderReturnInitiated event."""
        super().__init__()
        self.order_id = order_id
        self.user_id = user_id
        self.reason = reason

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "event_type": "order.return_initiated",
            "event_id": self.event_id,
            "order_id": self.order_id,
            "user_id": self.user_id,
            "reason": self.reason,
            "occurred_at": self.occurred_at.isoformat(),
        }

    def __repr__(self) -> str:
        return f"<OrderReturnInitiated(order={self.order_id})>"


class EventPublisher:
    """
    In-memory event publisher for demonstration.
    In production, use Kafka, RabbitMQ, or event store.
    """

    def __init__(self):
        """Initialize event publisher."""
        self._subscribers: Dict[str, list] = {}

    def subscribe(self, event_type: str, handler):
        """Subscribe to an event type."""
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        self._subscribers[event_type].append(handler)

    async def publish(self, event: DomainEvent) -> None:
        """Publish event to all subscribers."""
        event_type = event.__class__.__name__
        if event_type in self._subscribers:
            for handler in self._subscribers[event_type]:
                await handler(event)
