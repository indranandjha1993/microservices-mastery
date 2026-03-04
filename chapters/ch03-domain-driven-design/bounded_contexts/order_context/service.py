"""
Order Bounded Context - Domain Service
Orchestrates order-related business logic and operations.
"""

from typing import List, Optional
from bounded_contexts.order_context.models import Order, OrderItem
from bounded_contexts.order_context.events import (
    OrderCreated,
    OrderConfirmed,
    OrderShipped,
    OrderDelivered,
    OrderCancelled,
    DomainEvent,
)
from bounded_contexts.shared.value_objects import Money


class OrderDomainService:
    """
    Domain service for order operations.
    Coordinates between order aggregates and external systems.
    """

    def __init__(self):
        """Initialize order domain service."""
        self._events: List[DomainEvent] = []

    async def create_order(
        self,
        order_id: str,
        user_id: str,
        items: List[OrderItem],
    ) -> Order:
        """
        Create a new order.

        Publishes OrderCreated event for downstream services.
        """
        # Validate items
        if not items:
            raise ValueError("Order must have at least one item")

        # Create order aggregate
        order = Order(order_id=order_id, user_id=user_id, items=items)

        # Calculate total price
        total_price = order.get_total_price()

        # Publish event
        event = OrderCreated(
            order_id=order_id,
            user_id=user_id,
            total_price=total_price.amount,
            currency=total_price.currency,
        )
        self._events.append(event)

        return order

    async def confirm_order(self, order: Order) -> Order:
        """
        Confirm an order.

        Publishes OrderConfirmed event.
        """
        order.confirm()

        event = OrderConfirmed(order_id=order.order_id, user_id=order.user_id)
        self._events.append(event)

        return order

    async def ship_order(
        self,
        order: Order,
        tracking_number: str,
        carrier: str,
    ) -> Order:
        """
        Ship an order.

        Publishes OrderShipped event with tracking details.
        """
        order.ship()

        event = OrderShipped(
            order_id=order.order_id,
            user_id=order.user_id,
            tracking_number=tracking_number,
            carrier=carrier,
        )
        self._events.append(event)

        return order

    async def deliver_order(self, order: Order) -> Order:
        """
        Deliver an order.

        Publishes OrderDelivered event.
        """
        order.deliver()

        event = OrderDelivered(order_id=order.order_id, user_id=order.user_id)
        self._events.append(event)

        return order

    async def cancel_order(self, order: Order, reason: str) -> Order:
        """
        Cancel an order.

        Publishes OrderCancelled event with reason for refund processing.
        """
        order.cancel()

        event = OrderCancelled(
            order_id=order.order_id,
            user_id=order.user_id,
            reason=reason,
        )
        self._events.append(event)

        return order

    def get_pending_events(self) -> List[DomainEvent]:
        """Get all events that need to be published."""
        return self._events.copy()

    def clear_events(self) -> None:
        """Clear pending events after publishing."""
        self._events.clear()

    async def calculate_order_total(self, items: List[OrderItem]) -> Money:
        """
        Calculate total price for order items.

        Extracted as separate method for reusability.
        """
        if not items:
            raise ValueError("Cannot calculate total for empty order")

        total = None
        for item in items:
            item_total = item.get_line_total()
            if total is None:
                total = item_total
            else:
                total = total + item_total

        return total

    async def apply_discount(
        self,
        order: Order,
        discount_percent: float,
    ) -> Money:
        """
        Calculate discounted order total.

        Note: In production, validate discount codes and constraints.
        """
        if not 0 <= discount_percent <= 100:
            raise ValueError("Discount percentage must be between 0 and 100")

        total = order.get_total_price()
        discount_amount = total * (discount_percent / 100)
        final_price = total - discount_amount

        return final_price
