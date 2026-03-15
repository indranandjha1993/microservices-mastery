"""
Order Service - Choreography Pattern Implementation

Order service that initiates the saga by publishing OrderCreated events.
Subscribes to compensation events for saga rollback.
"""

import logging
import asyncio
from typing import Dict, Any, Optional
from datetime import datetime, timezone
from dataclasses import dataclass, asdict
from enum import Enum
import uuid

try:
    from aiokafka import AIOKafkaProducer, AIOKafkaConsumer
except ImportError:
    AIOKafkaProducer = None
    AIOKafkaConsumer = None

import json

logger = logging.getLogger(__name__)


class OrderStatus(str, Enum):
    """Order statuses"""
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"


@dataclass
class OrderCreatedEvent:
    """Event published when order is created"""
    order_id: str
    user_id: str
    items: list
    amount: float
    created_at: str

    def to_json(self) -> str:
        return json.dumps(asdict(self))


@dataclass
class OrderCancelledEvent:
    """Event published when order is cancelled"""
    order_id: str
    reason: str
    timestamp: str

    def to_json(self) -> str:
        return json.dumps(asdict(self))


class OrderService:
    """Service for managing orders in choreography pattern"""

    def __init__(self, bootstrap_servers: str = "localhost:9092"):
        self.bootstrap_servers = bootstrap_servers
        self.producer: Optional[AIOKafkaProducer] = None
        self.consumer: Optional[AIOKafkaConsumer] = None
        self.orders: Dict[str, Dict[str, Any]] = {}
        self.running = False

    async def start(self) -> None:
        """Start the service"""
        if not AIOKafkaProducer:
            logger.warning(
                "aiokafka not installed. Using mock mode."
            )
            self.mock_mode = True
            return

        self.mock_mode = False

        try:
            self.producer = AIOKafkaProducer(
                bootstrap_servers=self.bootstrap_servers
            )
            await self.producer.start()

            self.consumer = AIOKafkaConsumer(
                "OrderCompensation",
                bootstrap_servers=self.bootstrap_servers,
                group_id="order-service-group",
                auto_offset_reset="earliest",
                value_deserializer=lambda m: json.loads(m.decode("utf-8")),
            )
            await self.consumer.start()

            self.running = True
            logger.info("Order service started")

            # Start listening for compensation events
            asyncio.create_task(self._listen_for_compensation())

        except Exception as e:
            logger.error(f"Failed to start service: {e}")
            self.mock_mode = True

    async def stop(self) -> None:
        """Stop the service"""
        self.running = False

        if self.producer:
            await self.producer.stop()

        if self.consumer:
            await self.consumer.stop()

        logger.info("Order service stopped")

    async def create_order(
        self,
        user_id: str,
        items: list,
        amount: float
    ) -> str:
        """Create a new order and publish OrderCreated event"""

        order_id = str(uuid.uuid4())

        # Store order
        self.orders[order_id] = {
            "order_id": order_id,
            "user_id": user_id,
            "items": items,
            "amount": amount,
            "status": OrderStatus.PENDING.value,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        logger.info(f"Order created: {order_id} for user {user_id}")

        # Publish OrderCreated event
        event = OrderCreatedEvent(
            order_id=order_id,
            user_id=user_id,
            items=items,
            amount=amount,
            created_at=datetime.now(timezone.utc).isoformat(),
        )

        await self._publish_event("OrderCreated", event.to_json())

        return order_id

    async def confirm_order(self, order_id: str) -> bool:
        """Confirm order when payment is processed"""

        if order_id not in self.orders:
            logger.error(f"Order not found: {order_id}")
            return False

        self.orders[order_id]["status"] = OrderStatus.CONFIRMED.value

        logger.info(f"Order confirmed: {order_id}")
        return True

    async def cancel_order(self, order_id: str, reason: str) -> bool:
        """Cancel order"""

        if order_id not in self.orders:
            logger.error(f"Order not found: {order_id}")
            return False

        self.orders[order_id]["status"] = OrderStatus.CANCELLED.value

        logger.info(f"Order cancelled: {order_id} - {reason}")

        # Publish OrderCancelled event
        event = OrderCancelledEvent(
            order_id=order_id,
            reason=reason,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

        await self._publish_event("OrderCancelled", event.to_json())

        return True

    async def get_order(self, order_id: str) -> Optional[Dict[str, Any]]:
        """Get order details"""
        return self.orders.get(order_id)

    async def _publish_event(self, topic: str, message: str) -> None:
        """Publish an event to Kafka"""

        if self.mock_mode:
            logger.info(f"[MOCK] Publishing to {topic}: {message}")
            return

        if not self.producer:
            logger.warning("Producer not available")
            return

        try:
            await self.producer.send_and_wait(topic, message.encode("utf-8"))
            logger.info(f"Event published to {topic}")

        except Exception as e:
            logger.error(f"Failed to publish event: {e}")

    async def _listen_for_compensation(self) -> None:
        """Listen for compensation events from other services"""

        if not self.consumer:
            return

        try:
            async for message in self.consumer:
                event = message.value

                if message.topic == "OrderCompensation":
                    order_id = event.get("order_id")
                    reason = event.get("reason")

                    logger.info(
                        f"Compensation event received for {order_id}: {reason}"
                    )

                    await self.cancel_order(order_id, reason)

        except Exception as e:
            logger.error(f"Error listening for compensation: {e}")


# Demo usage
async def demo():
    """Demonstrate order service"""

    print("=== Order Service Demo ===\n")

    service = OrderService()
    await service.start()

    try:
        # Create orders
        print("Creating orders...\n")

        order_id_1 = await service.create_order(
            user_id="user-123",
            items=[
                {"product_id": "prod-1", "quantity": 2},
                {"product_id": "prod-2", "quantity": 1},
            ],
            amount=299.99
        )

        print(f"Order created: {order_id_1}\n")

        # Get order
        order = await service.get_order(order_id_1)
        print(f"Order details: {order}\n")

        # Confirm order
        await service.confirm_order(order_id_1)
        print(f"Order confirmed\n")

        # Verify confirmation
        order = await service.get_order(order_id_1)
        print(f"Order status: {order.get('status')}\n")

        await asyncio.sleep(1)

    finally:
        await service.stop()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(demo())
