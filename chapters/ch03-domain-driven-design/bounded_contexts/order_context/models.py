"""
Order Bounded Context - Domain Models
Aggregates, entities, and value objects for order management.
"""

from datetime import datetime
from typing import List, Optional
from bounded_contexts.shared.value_objects import Money


class OrderItem:
    """
    Order Item Entity
    Represents a single item within an order.
    """

    def __init__(
        self,
        item_id: str,
        product_id: str,
        quantity: int,
        unit_price: Money,
    ):
        """Initialize order item."""
        if quantity <= 0:
            raise ValueError("Quantity must be positive")
        self.item_id = item_id
        self.product_id = product_id
        self.quantity = quantity
        self.unit_price = unit_price

    def get_line_total(self) -> Money:
        """Calculate total price for this item."""
        return self.unit_price * self.quantity

    def __repr__(self) -> str:
        return f"<OrderItem(product_id={self.product_id}, qty={self.quantity})>"


class Order:
    """
    Order Aggregate Root
    Represents a purchase order with all order-related state and behavior.
    """

    STATUSES = {"pending", "confirmed", "shipped", "delivered", "cancelled"}

    def __init__(
        self,
        order_id: str,
        user_id: str,
        items: Optional[List[OrderItem]] = None,
    ):
        """Initialize order aggregate."""
        if not items or len(items) == 0:
            raise ValueError("Order must have at least one item")

        self.order_id = order_id
        self.user_id = user_id
        self.items = items
        self.status = "pending"
        self.created_at = datetime.now()
        self.updated_at = datetime.now()
        self.shipped_at: Optional[datetime] = None
        self.delivered_at: Optional[datetime] = None

    def confirm(self) -> None:
        """Move order from pending to confirmed."""
        if self.status != "pending":
            raise ValueError(f"Cannot confirm order with status {self.status}")
        self.status = "confirmed"
        self.updated_at = datetime.now()

    def ship(self) -> None:
        """Move order to shipped status."""
        if self.status != "confirmed":
            raise ValueError(f"Cannot ship order with status {self.status}")
        self.status = "shipped"
        self.shipped_at = datetime.now()
        self.updated_at = datetime.now()

    def deliver(self) -> None:
        """Move order to delivered status."""
        if self.status != "shipped":
            raise ValueError(f"Cannot deliver order with status {self.status}")
        self.status = "delivered"
        self.delivered_at = datetime.now()
        self.updated_at = datetime.now()

    def cancel(self) -> None:
        """Cancel order (only if not delivered)."""
        if self.status == "delivered":
            raise ValueError("Cannot cancel a delivered order")
        if self.status == "cancelled":
            raise ValueError("Order is already cancelled")
        self.status = "cancelled"
        self.updated_at = datetime.now()

    def get_total_price(self) -> Money:
        """Calculate total order price."""
        total = None
        for item in self.items:
            item_total = item.get_line_total()
            if total is None:
                total = item_total
            else:
                total = total + item_total
        return total

    def get_item_count(self) -> int:
        """Get total number of items in order."""
        return sum(item.quantity for item in self.items)

    def add_item(self, item: OrderItem) -> None:
        """Add item to order (only if pending)."""
        if self.status != "pending":
            raise ValueError(f"Cannot add items to {self.status} order")
        self.items.append(item)
        self.updated_at = datetime.now()

    def remove_item(self, item_id: str) -> None:
        """Remove item from order (only if pending)."""
        if self.status != "pending":
            raise ValueError(f"Cannot remove items from {self.status} order")
        original_length = len(self.items)
        self.items = [item for item in self.items if item.item_id != item_id]
        if len(self.items) == original_length:
            raise ValueError(f"Item {item_id} not found")
        self.updated_at = datetime.now()

    def __repr__(self) -> str:
        return f"<Order(id={self.order_id}, user_id={self.user_id}, status={self.status})>"


class Shipment:
    """
    Shipment Value Object
    Represents shipping information for an order.
    """

    def __init__(
        self,
        order_id: str,
        tracking_number: str,
        carrier: str,
        estimated_delivery: Optional[datetime] = None,
    ):
        """Initialize shipment."""
        if not tracking_number or len(tracking_number) < 5:
            raise ValueError("Invalid tracking number")
        if not carrier or len(carrier) < 2:
            raise ValueError("Invalid carrier")

        self.order_id = order_id
        self.tracking_number = tracking_number
        self.carrier = carrier
        self.estimated_delivery = estimated_delivery
        self.created_at = datetime.now()

    def __repr__(self) -> str:
        return f"<Shipment(order={self.order_id}, carrier={self.carrier})>"
