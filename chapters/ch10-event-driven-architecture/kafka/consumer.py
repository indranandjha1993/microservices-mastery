"""
Kafka Consumer - Event Subscription

This module demonstrates how to consume events from Kafka topics
with consumer groups and offset management.
"""

import asyncio
import json
import logging
from typing import Optional, Callable, List
from aiokafka import AIOKafkaConsumer
from kafka.errors import KafkaError

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class EventConsumer:
    """Kafka event consumer for subscribing to domain events"""

    def __init__(
        self,
        group_id: str,
        bootstrap_servers: list = None,
        topics: List[str] = None,
        auto_offset_reset: str = "earliest"
    ):
        self.group_id = group_id
        self.bootstrap_servers = bootstrap_servers or ["localhost:9092"]
        self.topics = topics or []
        self.auto_offset_reset = auto_offset_reset
        self.consumer: Optional[AIOKafkaConsumer] = None
        self.handlers = {}

    async def start(self):
        """Start the consumer"""
        self.consumer = AIOKafkaConsumer(
            *self.topics,
            bootstrap_servers=self.bootstrap_servers,
            group_id=self.group_id,
            auto_offset_reset=self.auto_offset_reset,
            value_deserializer=self._deserialize_event,
            enable_auto_commit=True,
            auto_commit_interval_ms=1000
        )

        await self.consumer.start()
        logger.info(f"Consumer started: {self.group_id} (topics: {self.topics})")

    async def stop(self):
        """Stop the consumer"""
        if self.consumer:
            await self.consumer.stop()
            logger.info("Consumer stopped")

    def subscribe(self, event_type: str, handler: Callable):
        """Register handler for event type"""
        self.handlers[event_type] = handler
        logger.info(f"Handler registered for: {event_type}")

    async def consume(self):
        """Consume messages indefinitely"""
        if not self.consumer:
            logger.error("Consumer not started")
            return

        try:
            async for message in self.consumer:
                await self._process_message(message)

        except Exception as e:
            logger.error(f"Error consuming messages: {e}")

    async def _process_message(self, message):
        """Process a single message"""
        try:
            event = message.value

            if not event:
                logger.warning("Received empty event")
                return

            event_type = event.get("event_type")

            logger.info(
                f"Received event: {event_type} "
                f"(partition: {message.partition}, offset: {message.offset})"
            )

            # Call registered handler
            if event_type in self.handlers:
                handler = self.handlers[event_type]

                try:
                    if asyncio.iscoroutinefunction(handler):
                        await handler(event)
                    else:
                        handler(event)

                except Exception as e:
                    logger.error(f"Handler error for {event_type}: {e}")
            else:
                logger.warning(f"No handler for event type: {event_type}")

        except Exception as e:
            logger.error(f"Error processing message: {e}")

    @staticmethod
    def _deserialize_event(value: bytes) -> dict:
        """Deserialize event from JSON bytes"""
        if not value:
            return None

        return json.loads(value.decode())


class MultiTopicConsumer:
    """Consumer for multiple topics"""

    def __init__(
        self,
        group_id: str,
        bootstrap_servers: list = None
    ):
        self.group_id = group_id
        self.bootstrap_servers = bootstrap_servers or ["localhost:9092"]
        self.consumers = {}

    def add_topic_consumer(
        self,
        topic: str,
        handlers: dict = None
    ) -> EventConsumer:
        """Add consumer for a topic"""

        consumer = EventConsumer(
            group_id=f"{self.group_id}-{topic}",
            bootstrap_servers=self.bootstrap_servers,
            topics=[topic]
        )

        # Register handlers
        if handlers:
            for event_type, handler in handlers.items():
                consumer.subscribe(event_type, handler)

        self.consumers[topic] = consumer
        return consumer

    async def start_all(self):
        """Start all consumers"""
        for consumer in self.consumers.values():
            await consumer.start()

    async def stop_all(self):
        """Stop all consumers"""
        for consumer in self.consumers.values():
            await consumer.stop()

    async def consume_all(self):
        """Consume from all topics concurrently"""
        tasks = [
            consumer.consume() for consumer in self.consumers.values()
        ]

        await asyncio.gather(*tasks, return_exceptions=True)


# Event handlers

async def handle_user_created(event: dict):
    """Handle user created event"""
    logger.info(f"USER CREATED: {event.get('email')}")
    # Update user cache, send welcome email, etc.


async def handle_product_created(event: dict):
    """Handle product created event"""
    logger.info(f"PRODUCT CREATED: {event.get('name')}")
    # Update product catalog, search index, etc.


async def handle_order_created(event: dict):
    """Handle order created event"""
    logger.info(f"ORDER CREATED: user_id={event.get('user_id')}, amount={event.get('total_amount')}")
    # Process order, update inventory, etc.


async def handle_payment_processed(event: dict):
    """Handle payment processed event"""
    logger.info(f"PAYMENT PROCESSED: order_id={event.get('order_id')}, amount={event.get('amount')}")
    # Update order status, send confirmation, etc.


async def demo_consumer():
    """Demonstrate Kafka consumer"""

    print("=== Kafka Consumer Demo ===\n")

    # Single topic consumer
    print("Starting consumer for user events...\n")

    consumer = EventConsumer(
        group_id="user-service-group",
        topics=["user-created", "user-updated", "user-deleted"]
    )

    # Register handlers
    consumer.subscribe("user.created", handle_user_created)
    consumer.subscribe("product.created", handle_product_created)
    consumer.subscribe("order.created", handle_order_created)

    try:
        await consumer.start()

        # Consume for limited time in demo
        print("Consuming events (will run for 30 seconds)...\n")

        # Use with timeout for demo
        try:
            await asyncio.wait_for(consumer.consume(), timeout=30)
        except asyncio.TimeoutError:
            pass

    except KeyboardInterrupt:
        print("\nShutting down...")

    finally:
        await consumer.stop()


async def demo_multi_topic():
    """Demonstrate multi-topic consumer"""

    print("=== Multi-Topic Consumer Demo ===\n")

    multi_consumer = MultiTopicConsumer(group_id="event-processor")

    # Add consumers for different topics
    multi_consumer.add_topic_consumer(
        "user-created",
        {"user.created": handle_user_created}
    )

    multi_consumer.add_topic_consumer(
        "product-created",
        {"product.created": handle_product_created}
    )

    multi_consumer.add_topic_consumer(
        "order-created",
        {"order.created": handle_order_created}
    )

    try:
        await multi_consumer.start_all()

        print("Consuming from multiple topics...\n")

        try:
            await asyncio.wait_for(multi_consumer.consume_all(), timeout=30)
        except asyncio.TimeoutError:
            pass

    except KeyboardInterrupt:
        print("\nShutting down...")

    finally:
        await multi_consumer.stop_all()


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "multi":
        asyncio.run(demo_multi_topic())
    else:
        asyncio.run(demo_consumer())
