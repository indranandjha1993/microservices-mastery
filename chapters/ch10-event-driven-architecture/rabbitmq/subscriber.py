"""
RabbitMQ Subscriber - Event Consumption

This module demonstrates consuming events from RabbitMQ using aio_pika
with proper error handling and acknowledgment.
"""

import asyncio
import json
import logging
from typing import Optional, Callable
import aio_pika
from aio_pika import ExchangeType, Message

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RabbitMQSubscriber:
    """RabbitMQ event subscriber"""

    def __init__(
        self,
        url: str = "amqp://guest:guest@localhost/",
        exchange_name: str = "events",
        queue_name: str = None,
        binding_keys: list = None
    ):
        self.url = url
        self.exchange_name = exchange_name
        self.queue_name = queue_name or f"queue-{id(self)}"
        self.binding_keys = binding_keys or ["#"]  # Subscribe to all by default
        self.connection: Optional[aio_pika.Connection] = None
        self.channel: Optional[aio_pika.Channel] = None
        self.queue: Optional[aio_pika.Queue] = None
        self.handlers: dict = {}

    async def connect(self):
        """Connect to RabbitMQ"""
        try:
            self.connection = await aio_pika.connect_robust(self.url)
            self.channel = await self.connection.channel()

            # Set QoS
            await self.channel.set_qos(prefetch_count=1)

            # Declare exchange
            exchange = await self.channel.declare_exchange(
                self.exchange_name,
                ExchangeType.TOPIC,
                durable=True
            )

            # Declare queue
            self.queue = await self.channel.declare_queue(
                self.queue_name,
                durable=True
            )

            # Bind queue to exchange with routing keys
            for binding_key in self.binding_keys:
                await self.queue.bind(exchange, binding_key)

            logger.info(
                f"Connected to RabbitMQ: {self.url} "
                f"(queue: {self.queue_name}, keys: {self.binding_keys})"
            )

        except Exception as e:
            logger.error(f"Failed to connect to RabbitMQ: {e}")
            raise

    async def disconnect(self):
        """Disconnect from RabbitMQ"""
        if self.connection:
            await self.connection.close()
            logger.info("Disconnected from RabbitMQ")

    def register_handler(self, event_type: str, handler: Callable):
        """Register handler for event type"""
        self.handlers[event_type] = handler
        logger.info(f"Handler registered for: {event_type}")

    async def consume(self):
        """Start consuming messages"""

        if not self.queue:
            logger.error("Not connected to RabbitMQ")
            return

        try:
            async with self.queue.iterator() as iterator:
                async for message in iterator:
                    await self._process_message(message)

        except Exception as e:
            logger.error(f"Error consuming messages: {e}")

    async def _process_message(self, message: aio_pika.Message):
        """Process incoming message"""

        try:
            # Deserialize event
            body = json.loads(message.body.decode())

            event_type = body.get("event_type")
            logger.info(f"Received event: {event_type}")

            # Call handler if registered
            if event_type in self.handlers:
                handler = self.handlers[event_type]

                try:
                    if asyncio.iscoroutinefunction(handler):
                        await handler(body)
                    else:
                        handler(body)

                    # Acknowledge message after successful processing
                    await message.ack()

                except Exception as e:
                    logger.error(f"Handler error for {event_type}: {e}")
                    # Negative acknowledge - requeue message
                    await message.nack(requeue=True)

            else:
                logger.warning(f"No handler for event type: {event_type}")
                await message.ack()

        except Exception as e:
            logger.error(f"Error processing message: {e}")
            await message.nack(requeue=True)


# Event handlers

async def handle_user_created(event: dict):
    """Handle user created event"""
    logger.info(f"USER CREATED: {event.get('email')}")
    await asyncio.sleep(0.1)  # Simulate processing


async def handle_product_created(event: dict):
    """Handle product created event"""
    logger.info(f"PRODUCT CREATED: {event.get('name')}")
    await asyncio.sleep(0.1)


async def handle_order_created(event: dict):
    """Handle order created event"""
    logger.info(
        f"ORDER CREATED: user_id={event.get('user_id')}, "
        f"amount={event.get('total_amount')}"
    )
    await asyncio.sleep(0.1)


async def demo_subscriber():
    """Demonstrate RabbitMQ subscriber"""

    print("=== RabbitMQ Subscriber Demo ===\n")

    # Create subscriber
    subscriber = RabbitMQSubscriber(
        queue_name="user-service-queue",
        binding_keys=["user.*", "order.*"]  # Subscribe to user and order events
    )

    # Register handlers
    subscriber.register_handler("user.created", handle_user_created)
    subscriber.register_handler("product.created", handle_product_created)
    subscriber.register_handler("order.created", handle_order_created)

    try:
        await subscriber.connect()

        print("Consuming events (will run for 30 seconds)...\n")

        # Consume for limited time in demo
        try:
            await asyncio.wait_for(subscriber.consume(), timeout=30)
        except asyncio.TimeoutError:
            pass

    except KeyboardInterrupt:
        print("\nShutting down...")

    finally:
        await subscriber.disconnect()


async def demo_multiple_subscribers():
    """Demonstrate multiple subscribers"""

    print("=== Multiple RabbitMQ Subscribers Demo ===\n")

    # Create subscribers for different services
    user_subscriber = RabbitMQSubscriber(
        queue_name="user-service-queue",
        binding_keys=["user.*"]
    )
    user_subscriber.register_handler("user.created", handle_user_created)

    product_subscriber = RabbitMQSubscriber(
        queue_name="product-service-queue",
        binding_keys=["product.*"]
    )
    product_subscriber.register_handler("product.created", handle_product_created)

    order_subscriber = RabbitMQSubscriber(
        queue_name="order-service-queue",
        binding_keys=["order.*"]
    )
    order_subscriber.register_handler("order.created", handle_order_created)

    try:
        # Connect all subscribers
        await user_subscriber.connect()
        await product_subscriber.connect()
        await order_subscriber.connect()

        print("Multiple subscribers connected and consuming...\n")

        # Consume from all concurrently
        tasks = [
            asyncio.wait_for(user_subscriber.consume(), timeout=30),
            asyncio.wait_for(product_subscriber.consume(), timeout=30),
            asyncio.wait_for(order_subscriber.consume(), timeout=30)
        ]

        try:
            await asyncio.gather(*tasks, return_exceptions=True)
        except asyncio.TimeoutError:
            pass

    except KeyboardInterrupt:
        print("\nShutting down...")

    finally:
        await user_subscriber.disconnect()
        await product_subscriber.disconnect()
        await order_subscriber.disconnect()


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "multi":
        asyncio.run(demo_multiple_subscribers())
    else:
        asyncio.run(demo_subscriber())
