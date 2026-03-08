"""
Kafka Event Producer
Publishes domain events to Kafka topics.
"""

import asyncio
import json
import logging
from typing import Optional
from event_example.events import (
    OrderCreatedEvent,
    OrderShippedEvent,
    OrderDeliveredEvent,
    PaymentProcessedEvent,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class KafkaProducer:
    """
    Kafka event producer.
    Publishes events to Kafka topics.
    """

    def __init__(self, bootstrap_servers: str = "localhost:9092"):
        """Initialize producer."""
        self.bootstrap_servers = bootstrap_servers
        logger.info(f"Initializing Kafka producer: {bootstrap_servers}")

        # In production:
        # from aiokafka import AIOKafkaProducer
        # self.producer = AIOKafkaProducer(bootstrap_servers=bootstrap_servers)

    async def start(self):
        """Start producer."""
        logger.info("Starting Kafka producer...")
        # await self.producer.start()

    async def stop(self):
        """Stop producer."""
        logger.info("Stopping Kafka producer...")
        # await self.producer.stop()

    async def publish_order_created(
        self,
        order_id: str,
        user_id: str,
        total_amount: float,
        items: list,
    ) -> None:
        """Publish OrderCreated event."""
        event = OrderCreatedEvent(
            order_id=order_id,
            user_id=user_id,
            total_amount=total_amount,
            items=items,
        )

        await self.publish("orders", event.model_dump_json(), order_id)
        logger.info(f"Published OrderCreated event: {order_id}")

    async def publish_order_shipped(
        self,
        order_id: str,
        user_id: str,
        tracking_number: str,
        carrier: str,
    ) -> None:
        """Publish OrderShipped event."""
        event = OrderShippedEvent(
            order_id=order_id,
            user_id=user_id,
            tracking_number=tracking_number,
            carrier=carrier,
        )

        await self.publish("orders", event.model_dump_json(), order_id)
        logger.info(f"Published OrderShipped event: {order_id}")

    async def publish_payment_processed(
        self,
        order_id: str,
        user_id: str,
        amount: float,
        payment_method: str,
    ) -> None:
        """Publish PaymentProcessed event."""
        event = PaymentProcessedEvent(
            order_id=order_id,
            user_id=user_id,
            amount=amount,
            payment_method=payment_method,
            status="success",
        )

        await self.publish("payments", event.model_dump_json(), order_id)
        logger.info(f"Published PaymentProcessed event: {order_id}")

    async def publish(
        self,
        topic: str,
        message: str,
        key: Optional[str] = None,
    ) -> None:
        """
        Publish message to Kafka topic.
        """
        logger.debug(f"Publishing to {topic}: {message[:100]}...")

        # In production:
        # await self.producer.send_and_wait(
        #     topic,
        #     message.encode('utf-8'),
        #     key=key.encode('utf-8') if key else None,
        # )

        # For demo, simulate publishing
        print(f"\n📤 Published to topic '{topic}':")
        print(f"   Key: {key}")
        print(f"   Message: {message}")


async def demo_producer():
    """Demonstrate event producer."""
    print("\n" + "=" * 70)
    print("Kafka Event Producer Demo")
    print("=" * 70 + "\n")

    producer = KafkaProducer(bootstrap_servers="localhost:9092")
    await producer.start()

    try:
        # Simulate order creation event
        print("1. Publishing OrderCreated event...")
        await producer.publish_order_created(
            order_id="ORD-001",
            user_id="USR-123",
            total_amount=99.99,
            items=[
                {"product_id": "PROD-1", "quantity": 2},
                {"product_id": "PROD-2", "quantity": 1},
            ],
        )
        await asyncio.sleep(1)

        # Simulate payment processed event
        print("\n2. Publishing PaymentProcessed event...")
        await producer.publish_payment_processed(
            order_id="ORD-001",
            user_id="USR-123",
            amount=99.99,
            payment_method="credit_card",
        )
        await asyncio.sleep(1)

        # Simulate order shipped event
        print("\n3. Publishing OrderShipped event...")
        await producer.publish_order_shipped(
            order_id="ORD-001",
            user_id="USR-123",
            tracking_number="TRACK-12345",
            carrier="FedEx",
        )
        await asyncio.sleep(1)

        print("\n" + "=" * 70)
        print("Events published successfully!")
        print("\nIn production, these events would be:")
        print("  - Persisted in Kafka")
        print("  - Consumed by multiple services")
        print("  - Used for audit trails")
        print("  - Trigger downstream workflows")
        print("=" * 70 + "\n")

    finally:
        await producer.stop()


if __name__ == "__main__":
    asyncio.run(demo_producer())
