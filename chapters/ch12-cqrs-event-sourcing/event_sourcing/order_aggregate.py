"""
Order Aggregate - Example Event-Sourced Aggregate

This demonstrates how aggregates maintain consistency boundaries
and generate events through business operations.
"""

import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone

from event_sourcing.aggregate import AggregateRoot, Event

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class OrderAggregate(AggregateRoot):
    """Order aggregate root"""

    def __init__(self, order_id: str):
        super().__init__(order_id, "Order")
        self.user_id: Optional[str] = None
        self.status: str = "pending"
        self.items: List[Dict[str, Any]] = []
        self.total_amount: float = 0.0
        self.shipping_address: Optional[str] = None
        self.created_at: Optional[datetime] = None
        self.updated_at: Optional[datetime] = None

    def create(
        self,
        user_id: str,
        items: List[Dict[str, Any]],
        total_amount: float,
        shipping_address: str
    ):
        """Create a new order"""

        if not user_id:
            raise ValueError("user_id is required")

        if not items:
            raise ValueError("Order must have at least one item")

        if total_amount <= 0:
            raise ValueError("total_amount must be positive")

        event = Event(
            event_type="OrderCreated",
            aggregate_id=self.id,
            aggregate_type=self.type,
            data={
                "user_id": user_id,
                "items": items,
                "total_amount": total_amount,
                "shipping_address": shipping_address
            }
        )

        self.record_event(event)

    def update_items(self, items: List[Dict[str, Any]], new_total: float):
        """Update order items"""

        if self.status != "pending":
            raise ValueError(f"Cannot update order in {self.status} status")

        event = Event(
            event_type="OrderItemsUpdated",
            aggregate_id=self.id,
            aggregate_type=self.type,
            data={
                "items": items,
                "total_amount": new_total
            }
        )

        self.record_event(event)

    def process_payment(self, amount: float) -> bool:
        """Process payment for order"""

        if self.status != "pending":
            raise ValueError(f"Cannot process payment for {self.status} order")

        if amount < self.total_amount:
            raise ValueError(f"Insufficient payment: {amount} < {self.total_amount}")

        event = Event(
            event_type="PaymentProcessed",
            aggregate_id=self.id,
            aggregate_type=self.type,
            data={
                "amount": amount,
                "payment_time": datetime.now(timezone.utc).isoformat()
            }
        )

        self.record_event(event)
        return True

    def ship(self, tracking_number: str):
        """Ship the order"""

        if self.status != "paid":
            raise ValueError(f"Cannot ship {self.status} order")

        event = Event(
            event_type="OrderShipped",
            aggregate_id=self.id,
            aggregate_type=self.type,
            data={
                "tracking_number": tracking_number,
                "shipped_at": datetime.now(timezone.utc).isoformat()
            }
        )

        self.record_event(event)

    def cancel(self, reason: str):
        """Cancel the order"""

        if self.status not in ["pending", "paid"]:
            raise ValueError(f"Cannot cancel {self.status} order")

        event = Event(
            event_type="OrderCancelled",
            aggregate_id=self.id,
            aggregate_type=self.type,
            data={
                "reason": reason,
                "cancelled_at": datetime.now(timezone.utc).isoformat()
            }
        )

        self.record_event(event)

    # Event handlers
    def _on_ordercreated(self, event: Event):
        """Handle order created event"""
        self.user_id = event.data["user_id"]
        self.items = event.data["items"]
        self.total_amount = event.data["total_amount"]
        self.shipping_address = event.data["shipping_address"]
        self.status = "pending"
        self.created_at = event.timestamp
        self.updated_at = event.timestamp

    def _on_orderitemsupdated(self, event: Event):
        """Handle items updated event"""
        self.items = event.data["items"]
        self.total_amount = event.data["total_amount"]
        self.updated_at = event.timestamp

    def _on_paymentprocessed(self, event: Event):
        """Handle payment processed event"""
        self.status = "paid"
        self.updated_at = event.timestamp

    def _on_ordershipped(self, event: Event):
        """Handle order shipped event"""
        self.status = "shipped"
        self.updated_at = event.timestamp

    def _on_ordercancelled(self, event: Event):
        """Handle order cancelled event"""
        self.status = "cancelled"
        self.updated_at = event.timestamp

    def get_state(self) -> Dict[str, Any]:
        """Get current state"""
        return {
            "order_id": self.id,
            "user_id": self.user_id,
            "status": self.status,
            "items": self.items,
            "total_amount": self.total_amount,
            "shipping_address": self.shipping_address,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "version": self.version
        }


# Demo
if __name__ == "__main__":
    print("=== Order Aggregate Demo ===\n")

    # Create order
    order = OrderAggregate("order-123")

    print("Creating order...\n")
    order.create(
        user_id="user-456",
        items=[
            {"product_id": "prod-1", "quantity": 2, "price": 99.99},
            {"product_id": "prod-2", "quantity": 1, "price": 49.99}
        ],
        total_amount=249.97,
        shipping_address="123 Main St"
    )

    print(f"Order state: {order.get_state()}\n")

    # Update items
    print("Updating items...\n")
    order.update_items(
        items=[
            {"product_id": "prod-1", "quantity": 1, "price": 99.99},
            {"product_id": "prod-2", "quantity": 1, "price": 49.99}
        ],
        new_total=149.98
    )

    print(f"Order state: {order.get_state()}\n")

    # Process payment
    print("Processing payment...\n")
    order.process_payment(149.98)

    print(f"Order state: {order.get_state()}\n")

    # Ship order
    print("Shipping order...\n")
    order.ship("TRK123456789")

    print(f"Order state: {order.get_state()}\n")

    # Display events
    print("=== Events ===")
    for event in order.applied_events:
        print(f"- {event.event_type} (v{event.version})")

    # Demonstrate event replay
    print("\n=== Event Replay Demo ===\n")

    new_order = OrderAggregate("order-123")
    new_order.load_from_history(order.applied_events)

    print(f"Replayed order state: {new_order.get_state()}")
