"""
RabbitMQ Publisher - Event Publishing

This module demonstrates publishing events to RabbitMQ using aio_pika
with async/await patterns.
"""

import asyncio
import json
import logging
from typing import Optional
import aio_pika
from aio_pika import Exchange, ExchangeType, Message, DeliveryMode

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RabbitMQPublisher:
    """RabbitMQ event publisher"""

    def __init__(
        self,
        url: str = "amqp://guest:guest@localhost/",
        exchange_name: str = "events"
    ):
        self.url = url
        self.exchange_name = exchange_name
        self.connection: Optional[aio_pika.Connection] = None
        self.channel: Optional[aio_pika.Channel] = None
        self.exchange: Optional[Exchange] = None

    async def connect(self):
        """Connect to RabbitMQ"""
        try:
            self.connection = await aio_pika.connect_robust(self.url)
            self.channel = await self.connection.channel()

            # Declare exchange (topic-based routing)
            self.exchange = await self.channel.declare_exchange(
                self.exchange_name,
                ExchangeType.TOPIC,
                durable=True
            )

            logger.info(f"Connected to RabbitMQ: {self.url}")

        except Exception as e:
            logger.error(f"Failed to connect to RabbitMQ: {e}")
            raise

    async def disconnect(self):
        """Disconnect from RabbitMQ"""
        if self.connection:
            await self.connection.close()
            logger.info("Disconnected from RabbitMQ")

    async def publish_event(
        self,
        event: dict,
        routing_key: str,
        persistent: bool = True
    ) -> bool:
        """Publish event to exchange"""

        if not self.channel or not self.exchange:
            logger.error("Not connected to RabbitMQ")
            return False

        try:
            # Serialize event to JSON
            body = json.dumps(event, default=str).encode()

            # Create message
            message = Message(
                body=body,
                content_type="application/json",
                delivery_mode=DeliveryMode.PERSISTENT if persistent else DeliveryMode.NOT_PERSISTENT,
                headers={"event_type": event.get("event_type")}
            )

            # Publish to exchange
            await self.exchange.publish(
                message,
                routing_key=routing_key
            )

            logger.info(f"Event published: {routing_key}")
            return True

        except Exception as e:
            logger.error(f"Failed to publish event: {e}")
            return False

    async def publish_batch(
        self,
        events: list,
        routing_key_fn=None
    ) -> bool:
        """Publish batch of events"""

        if not routing_key_fn:
            routing_key_fn = lambda event: event.get("event_type")

        success_count = 0

        for event in events:
            routing_key = routing_key_fn(event)

            if await self.publish_event(event, routing_key):
                success_count += 1

        logger.info(f"Published {success_count}/{len(events)} events")
        return success_count == len(events)


async def demo_publisher():
    """Demonstrate RabbitMQ publisher"""

    print("=== RabbitMQ Publisher Demo ===\n")

    publisher = RabbitMQPublisher()

    try:
        await publisher.connect()

        # Publish sample events
        events = [
            {
                "event_id": "evt-001",
                "event_type": "user.created",
                "aggregate_id": "user-123",
                "email": "john@example.com",
                "first_name": "John",
                "last_name": "Doe"
            },
            {
                "event_id": "evt-002",
                "event_type": "product.created",
                "aggregate_id": "product-456",
                "sku": "LAPTOP-001",
                "name": "Gaming Laptop",
                "price": 1299.99
            },
            {
                "event_id": "evt-003",
                "event_type": "order.created",
                "aggregate_id": "order-789",
                "user_id": "user-123",
                "total_amount": 1299.99
            }
        ]

        print("Publishing events...\n")

        for event in events:
            routing_key = event.get("event_type")
            success = await publisher.publish_event(event, routing_key)

            if success:
                print(f"✓ Published: {routing_key}")

        # Publish batch
        print("\nPublishing batch of events...\n")

        batch_events = [
            {
                "event_id": f"evt-batch-{i}",
                "event_type": "user.created",
                "aggregate_id": f"user-batch-{i}",
                "email": f"user{i}@example.com",
                "first_name": f"User{i}",
                "last_name": "Batch"
            }
            for i in range(1, 4)
        ]

        await publisher.publish_batch(batch_events)

        print("\nKeeping publisher running (10 seconds)...")
        await asyncio.sleep(10)

    except Exception as e:
        logger.error(f"Error: {e}")

    finally:
        await publisher.disconnect()


if __name__ == "__main__":
    asyncio.run(demo_publisher())
