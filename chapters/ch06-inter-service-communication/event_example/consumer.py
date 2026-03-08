"""
Kafka Event Consumer
Consumes domain events from Kafka topics.
"""

import asyncio
import json
import logging
from typing import Callable, Dict, List

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class EventHandler:
    """Base event handler."""

    async def handle(self, event_data: dict) -> None:
        """Handle event."""
        raise NotImplementedError


class OrderCreatedHandler(EventHandler):
    """Handler for OrderCreated events."""

    async def handle(self, event_data: dict) -> None:
        """Process order created event."""
        order_id = event_data.get("order_id")
        user_id = event_data.get("user_id")
        total_amount = event_data.get("total_amount")

        logger.info(
            f"Handling OrderCreated event: order={order_id}, "
            f"user={user_id}, amount=${total_amount}"
        )

        # Simulate processing
        logger.info(f"  - Reserving inventory for order {order_id}")
        await asyncio.sleep(0.5)
        logger.info(f"  - Inventory reserved successfully")

        logger.info(f"  - Initiating payment for order {order_id}")
        await asyncio.sleep(0.3)
        logger.info(f"  - Payment initiated")


class PaymentProcessedHandler(EventHandler):
    """Handler for PaymentProcessed events."""

    async def handle(self, event_data: dict) -> None:
        """Process payment processed event."""
        order_id = event_data.get("order_id")
        amount = event_data.get("amount")
        status = event_data.get("status")

        logger.info(
            f"Handling PaymentProcessed event: order={order_id}, "
            f"amount=${amount}, status={status}"
        )

        if status == "success":
            # Confirm order
            logger.info(f"  - Payment successful for order {order_id}")
            logger.info(f"  - Confirming order")
            await asyncio.sleep(0.2)
            logger.info(f"  - Order confirmed")
        else:
            logger.error(f"  - Payment failed for order {order_id}")
            logger.info(f"  - Notifying user of payment failure")


class OrderShippedHandler(EventHandler):
    """Handler for OrderShipped events."""

    async def handle(self, event_data: dict) -> None:
        """Process order shipped event."""
        order_id = event_data.get("order_id")
        user_id = event_data.get("user_id")
        tracking_number = event_data.get("tracking_number")
        carrier = event_data.get("carrier")

        logger.info(
            f"Handling OrderShipped event: order={order_id}, "
            f"carrier={carrier}, tracking={tracking_number}"
        )

        # Simulate processing
        logger.info(f"  - Sending tracking notification to user {user_id}")
        await asyncio.sleep(0.2)
        logger.info(f"  - Notification sent")
        logger.info(f"  - Updating order status to 'shipped'")


class KafkaConsumer:
    """
    Kafka event consumer.
    Subscribes to topics and handles events.
    """

    def __init__(self, bootstrap_servers: str = "localhost:9092"):
        """Initialize consumer."""
        self.bootstrap_servers = bootstrap_servers
        self.handlers: Dict[str, List[EventHandler]] = {
            "OrderCreated": [OrderCreatedHandler()],
            "PaymentProcessed": [PaymentProcessedHandler()],
            "OrderShipped": [OrderShippedHandler()],
        }

        logger.info(f"Initializing Kafka consumer: {bootstrap_servers}")

        # In production:
        # from aiokafka import AIOKafkaConsumer
        # self.consumer = AIOKafkaConsumer(
        #     'orders', 'payments',
        #     bootstrap_servers=bootstrap_servers,
        #     group_id='order-processing',
        #     auto_offset_reset='earliest',
        # )

    async def start(self):
        """Start consumer."""
        logger.info("Starting Kafka consumer...")
        # await self.consumer.start()

    async def stop(self):
        """Stop consumer."""
        logger.info("Stopping Kafka consumer...")
        # await self.consumer.stop()

    async def consume_messages(self, messages: List[dict]) -> None:
        """
        Consume and process messages.
        In production, this would read from Kafka.
        """
        for message in messages:
            await self.handle_message(message)

    async def handle_message(self, message: dict) -> None:
        """Handle incoming message."""
        event_type = message.get("event_type") or self._infer_event_type(message)
        event_data = message.get("data") or message

        logger.debug(f"Received message: {event_type}")

        if event_type not in self.handlers:
            logger.warning(f"No handlers for event type: {event_type}")
            return

        for handler in self.handlers[event_type]:
            try:
                await handler.handle(event_data)
            except Exception as e:
                logger.error(f"Error handling {event_type}: {e}")

    @staticmethod
    def _infer_event_type(message: dict) -> str:
        """Infer event type from message."""
        if "order_id" in message and "total_amount" in message:
            return "OrderCreated"
        elif "order_id" in message and "tracking_number" in message:
            return "OrderShipped"
        elif "order_id" in message and "payment_method" in message:
            return "PaymentProcessed"
        return "Unknown"


async def demo_consumer():
    """Demonstrate event consumer."""
    print("\n" + "=" * 70)
    print("Kafka Event Consumer Demo")
    print("=" * 70 + "\n")

    consumer = KafkaConsumer(bootstrap_servers="localhost:9092")
    await consumer.start()

    try:
        # Simulate consuming messages
        messages = [
            {
                "event_type": "OrderCreated",
                "order_id": "ORD-001",
                "user_id": "USR-123",
                "total_amount": 99.99,
                "items": [{"product_id": "PROD-1", "quantity": 2}],
            },
            {
                "event_type": "PaymentProcessed",
                "order_id": "ORD-001",
                "user_id": "USR-123",
                "amount": 99.99,
                "payment_method": "credit_card",
                "status": "success",
            },
            {
                "event_type": "OrderShipped",
                "order_id": "ORD-001",
                "user_id": "USR-123",
                "tracking_number": "TRACK-12345",
                "carrier": "FedEx",
            },
        ]

        print("Processing events...\n")
        await consumer.consume_messages(messages)

        print("\n" + "=" * 70)
        print("Event Processing Benefits:")
        print("  - Loose coupling between services")
        print("  - Scalable event processing")
        print("  - Audit trail of all events")
        print("  - Enables complex workflows")
        print("  - Supports multiple consumers")
        print("=" * 70 + "\n")

    finally:
        await consumer.stop()


if __name__ == "__main__":
    asyncio.run(demo_consumer())
