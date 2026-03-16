"""
Read Models - Denormalized Views for Queries

Read models are optimized denormalized copies of data,
separate from the write model.
"""

from typing import List, Optional, Dict, Any
from dataclasses import dataclass, field
from datetime import datetime, timezone
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class OrderReadModel:
    """Read model for orders - optimized for queries"""
    order_id: str
    user_id: str
    status: str
    total_amount: float
    items_count: int = 0
    items: List[Dict[str, Any]] = field(default_factory=list)
    shipping_address: str = None
    created_at: datetime = None
    updated_at: datetime = None
    shipped_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "order_id": self.order_id,
            "user_id": self.user_id,
            "status": self.status,
            "total_amount": self.total_amount,
            "items_count": self.items_count,
            "items": self.items,
            "shipping_address": self.shipping_address,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "shipped_at": self.shipped_at.isoformat() if self.shipped_at else None
        }


@dataclass
class UserReadModel:
    """Read model for users"""
    user_id: str
    email: str
    name: str
    total_orders: int = 0
    total_spent: float = 0.0
    average_order_value: float = 0.0
    created_at: datetime = None
    last_order_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "user_id": self.user_id,
            "email": self.email,
            "name": self.name,
            "total_orders": self.total_orders,
            "total_spent": f"${self.total_spent:.2f}",
            "average_order_value": f"${self.average_order_value:.2f}",
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "last_order_at": self.last_order_at.isoformat() if self.last_order_at else None
        }


@dataclass
class ProductReadModel:
    """Read model for products"""
    product_id: str
    sku: str
    name: str
    price: float
    quantity_in_stock: int
    times_purchased: int = 0
    total_revenue: float = 0.0
    rating: float = 0.0
    created_at: datetime = None
    updated_at: datetime = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "product_id": self.product_id,
            "sku": self.sku,
            "name": self.name,
            "price": f"${self.price:.2f}",
            "quantity_in_stock": self.quantity_in_stock,
            "times_purchased": self.times_purchased,
            "total_revenue": f"${self.total_revenue:.2f}",
            "rating": f"{self.rating:.1f}",
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }


class ReadModelUpdater:
    """Updates read models based on events"""

    def __init__(self):
        self.orders: Dict[str, OrderReadModel] = {}
        self.users: Dict[str, UserReadModel] = {}
        self.products: Dict[str, ProductReadModel] = {}

    def handle_event(self, event: Dict[str, Any]):
        """Update read models based on event"""

        event_type = event.get("event_type")

        handlers = {
            "OrderCreated": self.handle_order_created,
            "OrderUpdated": self.handle_order_updated,
            "OrderCancelled": self.handle_order_cancelled,
            "PaymentProcessed": self.handle_payment_processed,
            "OrderShipped": self.handle_order_shipped
        }

        handler = handlers.get(event_type)

        if handler:
            handler(event)
            logger.info(f"Read model updated: {event_type}")
        else:
            logger.warning(f"No handler for event: {event_type}")

    def handle_order_created(self, event: Dict[str, Any]):
        """Update read model for order created"""

        order = OrderReadModel(
            order_id=event.get("aggregate_id"),
            user_id=event.get("user_id"),
            status="pending",
            total_amount=event.get("total_amount", 0.0),
            items=event.get("items", []),
            items_count=len(event.get("items", [])),
            shipping_address=event.get("shipping_address"),
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc)
        )

        self.orders[order.order_id] = order

    def handle_order_updated(self, event: Dict[str, Any]):
        """Update read model for order updated"""

        order_id = event.get("aggregate_id")

        if order_id in self.orders:
            order = self.orders[order_id]

            if event.get("status"):
                order.status = event.get("status")

            if event.get("items"):
                order.items = event.get("items")
                order.items_count = len(event.get("items", []))

            if event.get("total_amount"):
                order.total_amount = event.get("total_amount")

            order.updated_at = datetime.now(timezone.utc)

    def handle_order_cancelled(self, event: Dict[str, Any]):
        """Update read model for order cancelled"""

        order_id = event.get("aggregate_id")

        if order_id in self.orders:
            self.orders[order_id].status = "cancelled"
            self.orders[order_id].updated_at = datetime.now(timezone.utc)

    def handle_payment_processed(self, event: Dict[str, Any]):
        """Update read model for payment processed"""

        order_id = event.get("aggregate_id")

        if order_id in self.orders:
            self.orders[order_id].status = "paid"
            self.orders[order_id].updated_at = datetime.now(timezone.utc)

    def handle_order_shipped(self, event: Dict[str, Any]):
        """Update read model for order shipped"""

        order_id = event.get("aggregate_id")

        if order_id in self.orders:
            self.orders[order_id].status = "shipped"
            self.orders[order_id].shipped_at = datetime.now(timezone.utc)
            self.orders[order_id].updated_at = datetime.now(timezone.utc)

    def get_order(self, order_id: str) -> Optional[OrderReadModel]:
        """Get order from read model"""
        return self.orders.get(order_id)

    def get_orders_by_user(self, user_id: str) -> List[OrderReadModel]:
        """Get all orders for a user"""
        return [o for o in self.orders.values() if o.user_id == user_id]

    def get_orders_by_status(self, status: str) -> List[OrderReadModel]:
        """Get orders by status"""
        return [o for o in self.orders.values() if o.status == status]
