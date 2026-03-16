"""
Query Handler - Query-Side Read Operations

Queries use the read models for fast, optimized access to data.
"""

import logging
from typing import List, Optional, Dict, Any

from queries.read_models import OrderReadModel, ReadModelUpdater

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class QueryHandler:
    """Handles queries against read models"""

    def __init__(self, read_model_updater: ReadModelUpdater):
        self.read_models = read_model_updater

    def get_order(self, order_id: str) -> Optional[Dict[str, Any]]:
        """Query: Get order by ID"""

        order = self.read_models.get_order(order_id)

        if order:
            logger.info(f"Retrieved order: {order_id}")
            return order.to_dict()

        logger.warning(f"Order not found: {order_id}")
        return None

    def get_user_orders(self, user_id: str) -> List[Dict[str, Any]]:
        """Query: Get all orders for a user"""

        orders = self.read_models.get_orders_by_user(user_id)

        logger.info(f"Retrieved {len(orders)} orders for user: {user_id}")

        return [o.to_dict() for o in orders]

    def get_pending_orders(self) -> List[Dict[str, Any]]:
        """Query: Get all pending orders"""

        orders = self.read_models.get_orders_by_status("pending")

        logger.info(f"Retrieved {len(orders)} pending orders")

        return [o.to_dict() for o in orders]

    def get_shipped_orders(self) -> List[Dict[str, Any]]:
        """Query: Get all shipped orders"""

        orders = self.read_models.get_orders_by_status("shipped")

        logger.info(f"Retrieved {len(orders)} shipped orders")

        return [o.to_dict() for o in orders]

    def get_user_spending(self, user_id: str) -> Dict[str, Any]:
        """Query: Get user spending statistics"""

        orders = self.read_models.get_orders_by_user(user_id)

        total_orders = len(orders)
        total_spent = sum(o.total_amount for o in orders)
        average_order = total_spent / total_orders if total_orders > 0 else 0.0

        logger.info(f"Retrieved spending stats for user: {user_id}")

        return {
            "user_id": user_id,
            "total_orders": total_orders,
            "total_spent": f"${total_spent:.2f}",
            "average_order_value": f"${average_order:.2f}"
        }

    def get_orders_summary(self) -> Dict[str, Any]:
        """Query: Get summary statistics"""

        all_orders = self.read_models.orders.values()

        by_status = {}
        for status in ["pending", "paid", "shipped", "cancelled"]:
            by_status[status] = len(self.read_models.get_orders_by_status(status))

        total_value = sum(o.total_amount for o in all_orders)

        logger.info("Retrieved orders summary")

        return {
            "total_orders": len(all_orders),
            "by_status": by_status,
            "total_value": f"${total_value:.2f}",
            "average_order_value": f"${(total_value/len(all_orders)):.2f}" if all_orders else "$0.00"
        }

    def search_orders(self, **filters) -> List[Dict[str, Any]]:
        """Query: Search orders with filters"""

        results = list(self.read_models.orders.values())

        # Apply filters
        if filters.get("user_id"):
            results = [o for o in results if o.user_id == filters["user_id"]]

        if filters.get("status"):
            results = [o for o in results if o.status == filters["status"]]

        if filters.get("min_amount"):
            results = [o for o in results if o.total_amount >= filters["min_amount"]]

        if filters.get("max_amount"):
            results = [o for o in results if o.total_amount <= filters["max_amount"]]

        logger.info(f"Search found {len(results)} orders")

        return [o.to_dict() for o in results]


# Demo
if __name__ == "__main__":
    print("=== Query Handler Demo ===\n")

    # Create read model updater and query handler
    read_model_updater = ReadModelUpdater()
    query_handler = QueryHandler(read_model_updater)

    # Simulate events
    events = [
        {
            "event_type": "OrderCreated",
            "aggregate_id": "order-1",
            "user_id": "user-123",
            "total_amount": 299.99,
            "items": [{"product_id": "prod-1", "quantity": 2}],
            "shipping_address": "123 Main St"
        },
        {
            "event_type": "OrderCreated",
            "aggregate_id": "order-2",
            "user_id": "user-123",
            "total_amount": 149.99,
            "items": [{"product_id": "prod-2", "quantity": 1}],
            "shipping_address": "456 Oak Ave"
        },
        {
            "event_type": "PaymentProcessed",
            "aggregate_id": "order-1",
            "user_id": "user-123",
            "amount": 299.99
        },
        {
            "event_type": "OrderShipped",
            "aggregate_id": "order-1"
        }
    ]

    print("Processing events and updating read models...\n")

    for event in events:
        read_model_updater.handle_event(event)

    # Execute queries
    print("\n=== Executing Queries ===\n")

    print("Get order by ID:")
    order = query_handler.get_order("order-1")
    print(f"  {order}\n")

    print("Get user orders:")
    orders = query_handler.get_user_orders("user-123")
    for order in orders:
        print(f"  - {order['order_id']}: ${order['total_amount']}")

    print("\nGet user spending:")
    spending = query_handler.get_user_spending("user-123")
    print(f"  {spending}\n")

    print("Get orders summary:")
    summary = query_handler.get_orders_summary()
    print(f"  {summary}\n")

    print("Search orders (status=shipped):")
    results = query_handler.search_orders(status="shipped")
    for order in results:
        print(f"  - {order['order_id']}")
