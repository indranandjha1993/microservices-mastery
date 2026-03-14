"""
Kafka Producer - Event Publishing

This module demonstrates how to publish events to Kafka topics
using async/await patterns with aiokafka.
"""

import asyncio
import json
import logging
from typing import Optional
from aiokafka import AIOKafkaProducer
from kafka.errors import KafkaError

from schemas import EventType, BaseEvent, UserCreatedEvent, ProductCreatedEvent

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class EventProducer:
    """Kafka event producer for publishing domain events"""

    def __init__(
        self,
        bootstrap_servers: list = None,
        client_id: str = "event-producer"
    ):
        self.bootstrap_servers = bootstrap_servers or ["localhost:9092"]
        self.client_id = client_id
        self.producer: Optional[AIOKafkaProducer] = None

    async def start(self):
        """Start the producer"""
        self.producer = AIOKafkaProducer(
            bootstrap_servers=self.bootstrap_servers,
            client_id=self.client_id,
            value_serializer=self._serialize_event
        )

        await self.producer.start()
        logger.info(f"Producer started: {self.client_id}")

    async def stop(self):
        """Stop the producer"""
        if self.producer:
            await self.producer.stop()
            logger.info("Producer stopped")

    async def publish_event(
        self,
        event: BaseEvent,
        topic: str = None,
        partition: Optional[int] = None,
        key: Optional[str] = None
    ) -> bool:
        """
        Publish an event to Kafka

        Args:
            event: Event to publish
            topic: Topic name (defaults to event type)
            partition: Target partition (optional)
            key: Message key for partitioning (defaults to aggregate_id)
        """

        if not self.producer:
            logger.error("Producer not started")
            return False

        # Default topic from event type
        if not topic:
            topic = event.event_type.replace(".", "-")

        # Default key from aggregate ID
        if not key:
            key = event.aggregate_id

        try:
            logger.info(f"Publishing {event.event_type} to topic: {topic}")

            future = await self.producer.send_and_wait(
                topic,
                value=event,
                key=key.encode() if key else None,
                partition=partition
            )

            logger.info(
                f"Event published: {event.event_id} "
                f"to {future.topic}:{future.partition}@{future.offset}"
            )

            return True

        except KafkaError as e:
            logger.error(f"Failed to publish event: {e}")
            return False

    async def publish_batch(
        self,
        events: list,
        topic: str = None
    ) -> bool:
        """Publish multiple events in batch"""

        if not self.producer:
            logger.error("Producer not started")
            return False

        try:
            futures = []

            for event in events:
                topic_name = topic or event.event_type.replace(".", "-")
                key = event.aggregate_id.encode() if event.aggregate_id else None

                future = self.producer.send(
                    topic_name,
                    value=event,
                    key=key
                )

                futures.append(future)

            # Wait for all futures
            await asyncio.gather(*[
                self.producer.wait(future) for future in futures
            ])

            logger.info(f"Published batch of {len(events)} events")
            return True

        except Exception as e:
            logger.error(f"Batch publish failed: {e}")
            return False

    @staticmethod
    def _serialize_event(event: BaseEvent) -> bytes:
        """Serialize event to JSON bytes"""
        return json.dumps(event.model_dump(), default=str).encode()


async def demo_producer():
    """Demonstrate Kafka producer"""

    print("=== Kafka Producer Demo ===\n")

    producer = EventProducer()

    try:
        await producer.start()

        # Create and publish events
        print("Publishing events...\n")

        # User created event
        user_event = UserCreatedEvent(
            aggregate_id="user-123",
            email="john@example.com",
            first_name="John",
            last_name="Doe"
        )

        await producer.publish_event(user_event)

        # Product created event
        product_event = ProductCreatedEvent(
            aggregate_id="product-456",
            sku="LAPTOP-001",
            name="Gaming Laptop",
            price=1299.99,
            quantity_in_stock=50
        )

        await producer.publish_event(product_event)

        # Batch publish
        print("\nPublishing batch of events...\n")

        batch_events = [
            UserCreatedEvent(
                aggregate_id=f"user-{i}",
                email=f"user{i}@example.com",
                first_name=f"User{i}",
                last_name="Test"
            )
            for i in range(1, 6)
        ]

        await producer.publish_batch(batch_events)

        # Keep producer running for a bit
        print("\nProducer running... Press Ctrl+C to stop\n")
        await asyncio.sleep(5)

    except KeyboardInterrupt:
        print("\nShutting down...")

    finally:
        await producer.stop()


if __name__ == "__main__":
    asyncio.run(demo_producer())
