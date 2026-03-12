"""
Event-Driven Data Synchronization

This module demonstrates how to keep data synchronized across services
using event-driven architecture. Events are published when data changes,
and other services listen and update their local caches/views.
"""

import asyncio
import logging
import json
from typing import Dict, Any, Callable, List
from dataclasses import dataclass
from enum import Enum
from datetime import datetime, timezone
import uuid

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class EventType(Enum):
    """Types of events"""
    USER_CREATED = "user.created"
    USER_UPDATED = "user.updated"
    USER_DELETED = "user.deleted"
    PRODUCT_CREATED = "product.created"
    PRODUCT_UPDATED = "product.updated"
    PRODUCT_DELETED = "product.deleted"
    INVENTORY_UPDATED = "inventory.updated"


@dataclass
class Event:
    """Represents a domain event"""
    event_type: EventType
    aggregate_id: str
    aggregate_type: str
    data: Dict[str, Any]
    event_id: str = None
    timestamp: datetime = None
    version: int = 1

    def __post_init__(self):
        if self.event_id is None:
            self.event_id = str(uuid.uuid4())
        if self.timestamp is None:
            self.timestamp = datetime.now(timezone.utc)

    def to_dict(self) -> Dict[str, Any]:
        """Convert event to dictionary"""
        return {
            "event_id": self.event_id,
            "event_type": self.event_type.value,
            "aggregate_id": self.aggregate_id,
            "aggregate_type": self.aggregate_type,
            "data": self.data,
            "timestamp": self.timestamp.isoformat(),
            "version": self.version
        }

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "Event":
        """Create event from dictionary"""
        return Event(
            event_type=EventType(data["event_type"]),
            aggregate_id=data["aggregate_id"],
            aggregate_type=data["aggregate_type"],
            data=data["data"],
            event_id=data.get("event_id"),
            timestamp=datetime.fromisoformat(data.get("timestamp", datetime.now(timezone.utc).isoformat())),
            version=data.get("version", 1)
        )


class EventStore:
    """In-memory event store"""

    def __init__(self):
        self.events: List[Event] = []
        self.snapshots: Dict[str, Any] = {}

    def append(self, event: Event):
        """Append event to store"""
        self.events.append(event)
        logger.info(f"Event stored: {event.event_type.value} ({event.aggregate_id})")

    def get_events_for_aggregate(
        self,
        aggregate_id: str,
        from_version: int = 0
    ) -> List[Event]:
        """Get all events for an aggregate"""
        return [
            e for e in self.events
            if e.aggregate_id == aggregate_id and e.version > from_version
        ]

    def get_events_by_type(self, event_type: EventType) -> List[Event]:
        """Get all events of a specific type"""
        return [e for e in self.events if e.event_type == event_type]

    def get_all_events(self) -> List[Event]:
        """Get all events"""
        return self.events.copy()

    def save_snapshot(self, aggregate_id: str, state: Any, version: int):
        """Save snapshot of aggregate state"""
        self.snapshots[aggregate_id] = {
            "state": state,
            "version": version,
            "timestamp": datetime.now(timezone.utc)
        }
        logger.info(f"Snapshot saved for {aggregate_id} at version {version}")

    def get_snapshot(self, aggregate_id: str) -> Dict[str, Any]:
        """Get latest snapshot for aggregate"""
        return self.snapshots.get(aggregate_id)


class EventBus:
    """Event bus for publishing and subscribing to events"""

    def __init__(self):
        self.subscribers: Dict[EventType, List[Callable]] = {}
        self.event_store = EventStore()

    def subscribe(self, event_type: EventType, handler: Callable):
        """Subscribe to events"""
        if event_type not in self.subscribers:
            self.subscribers[event_type] = []

        self.subscribers[event_type].append(handler)
        logger.info(f"Subscriber registered for {event_type.value}")

    async def publish(self, event: Event):
        """Publish an event"""
        # Store event
        self.event_store.append(event)

        # Call subscribers
        handlers = self.subscribers.get(event.event_type, [])

        if not handlers:
            logger.warning(f"No handlers for event: {event.event_type.value}")
            return

        # Call all handlers
        tasks = [self._call_handler(handler, event) for handler in handlers]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Handler error: {result}")

    @staticmethod
    async def _call_handler(handler: Callable, event: Event):
        """Call event handler"""
        try:
            if asyncio.iscoroutinefunction(handler):
                return await handler(event)
            else:
                return handler(event)
        except Exception as e:
            logger.error(f"Error in event handler: {e}")
            raise


# Global event bus instance
_event_bus: EventBus = None


def get_event_bus() -> EventBus:
    """Get or create global event bus"""
    global _event_bus

    if _event_bus is None:
        _event_bus = EventBus()

    return _event_bus


# Event handlers for cross-service synchronization

class UserEventHandler:
    """Handles user events"""

    @staticmethod
    async def on_user_created(event: Event):
        """Handle user created event"""
        user_data = event.data

        logger.info(f"USER CREATED: {user_data.get('email')}")

        # Other services could listen to this event
        # For example, order-service might want to create a user account
        # or notification-service might want to send a welcome email

    @staticmethod
    async def on_user_updated(event: Event):
        """Handle user updated event"""
        user_data = event.data

        logger.info(f"USER UPDATED: {user_data.get('email')}")

        # Update user caches in other services
        # Invalidate user-related caches

    @staticmethod
    async def on_user_deleted(event: Event):
        """Handle user deleted event"""
        user_id = event.aggregate_id

        logger.info(f"USER DELETED: {user_id}")

        # Clean up related data in other services


class ProductEventHandler:
    """Handles product events"""

    @staticmethod
    async def on_product_created(event: Event):
        """Handle product created event"""
        product_data = event.data

        logger.info(f"PRODUCT CREATED: {product_data.get('name')}")

        # Notification service could send alerts
        # Search service could index the product
        # Cache service could invalidate product list caches

    @staticmethod
    async def on_product_updated(event: Event):
        """Handle product updated event"""
        product_data = event.data

        logger.info(f"PRODUCT UPDATED: {product_data.get('name')}")

        # Update product caches
        # Notify subscribers about price changes

    @staticmethod
    async def on_product_deleted(event: Event):
        """Handle product deleted event"""
        product_id = event.aggregate_id

        logger.info(f"PRODUCT DELETED: {product_id}")

        # Remove from search index
        # Update order service to mark this product unavailable


class InventoryEventHandler:
    """Handles inventory events"""

    @staticmethod
    async def on_inventory_updated(event: Event):
        """Handle inventory updated event"""
        inventory_data = event.data

        logger.info(
            f"INVENTORY UPDATED: Product {inventory_data.get('product_id')} - "
            f"Available: {inventory_data.get('available_units')}"
        )

        # Alert if stock is low
        if inventory_data.get('available_units', 0) < 10:
            logger.warning(f"Low stock alert for product {inventory_data.get('product_id')}")

        # Update product availability
        # Update search results


# Setup all event handlers
def setup_event_handlers():
    """Setup all event handlers"""
    bus = get_event_bus()

    # User events
    bus.subscribe(EventType.USER_CREATED, UserEventHandler.on_user_created)
    bus.subscribe(EventType.USER_UPDATED, UserEventHandler.on_user_updated)
    bus.subscribe(EventType.USER_DELETED, UserEventHandler.on_user_deleted)

    # Product events
    bus.subscribe(EventType.PRODUCT_CREATED, ProductEventHandler.on_product_created)
    bus.subscribe(EventType.PRODUCT_UPDATED, ProductEventHandler.on_product_updated)
    bus.subscribe(EventType.PRODUCT_DELETED, ProductEventHandler.on_product_deleted)

    # Inventory events
    bus.subscribe(EventType.INVENTORY_UPDATED, InventoryEventHandler.on_inventory_updated)

    logger.info("Event handlers setup complete")


# Demo and testing
async def demo():
    """Demonstrate event-driven synchronization"""

    print("=== Event-Driven Architecture Demo ===\n")

    bus = get_event_bus()
    setup_event_handlers()

    # Create and publish events
    print("Publishing events...\n")

    # User created event
    user_event = Event(
        event_type=EventType.USER_CREATED,
        aggregate_id="user-123",
        aggregate_type="User",
        data={
            "email": "john@example.com",
            "first_name": "John",
            "last_name": "Doe"
        }
    )

    await bus.publish(user_event)

    # Product created event
    product_event = Event(
        event_type=EventType.PRODUCT_CREATED,
        aggregate_id="product-456",
        aggregate_type="Product",
        data={
            "name": "Laptop",
            "price": 999.99,
            "sku": "LAPTOP-001"
        }
    )

    await bus.publish(product_event)

    # Inventory updated event
    inventory_event = Event(
        event_type=EventType.INVENTORY_UPDATED,
        aggregate_id="product-456",
        aggregate_type="Product",
        data={
            "product_id": 456,
            "total_units": 50,
            "available_units": 48
        }
    )

    await bus.publish(inventory_event)

    # Display event store
    print("\n=== Event Store ===")
    for event in bus.event_store.get_all_events():
        print(f"- {event.event_type.value} ({event.aggregate_id})")
        print(f"  Data: {event.data}")


if __name__ == "__main__":
    asyncio.run(demo())
