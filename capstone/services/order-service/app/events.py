"""Event publishing and consumption for the order service."""

import logging
from datetime import datetime
import uuid
import json

from aiokafka import AIOKafkaProducer

from app.models import Order
from app.config import OrderServiceConfig

logger = logging.getLogger(__name__)
config = OrderServiceConfig()


class OrderEventPublisher:
    """Publishes order-related events to Kafka."""

    def __init__(self):
        """Initialize the event publisher."""
        self.producer: AIOKafkaProducer | None = None

    async def start(self) -> None:
        """Start the Kafka producer."""
        self.producer = AIOKafkaProducer(
            bootstrap_servers=config.KAFKA_BOOTSTRAP_SERVERS,
            value_serializer=lambda v: json.dumps(v, default=str).encode("utf-8"),
        )
        await self.producer.start()
        logger.info("Order event publisher started")

    async def stop(self) -> None:
        """Stop the Kafka producer."""
        if self.producer:
            await self.producer.stop()
            logger.info("Order event publisher stopped")

    async def publish_order_placed(self, order: Order) -> None:
        """Publish an OrderPlaced event."""
        if not self.producer:
            logger.warning("Producer not started, skipping event publication")
            return

        event = {
            "event_type": "order.placed",
            "timestamp": datetime.utcnow().isoformat(),
            "correlation_id": str(uuid.uuid4()),
            "source_service": config.SERVICE_NAME,
            "version": "1.0",
            "order_id": str(order.id),
            "user_id": order.user_id,
            "total_amount": order.total_amount,
            "currency": order.currency,
            "created_at": order.created_at.isoformat(),
        }

        try:
            await self.producer.send_and_wait(
                "order.events",
                value=event,
                key=str(order.id).encode(),
            )
            logger.info(f"Published OrderPlaced event for order {order.id}")
        except Exception as e:
            logger.error(f"Failed to publish OrderPlaced event: {e}", exc_info=True)

    async def publish_order_confirmed(self, order: Order) -> None:
        """Publish an OrderConfirmed event."""
        if not self.producer:
            logger.warning("Producer not started, skipping event publication")
            return

        event = {
            "event_type": "order.confirmed",
            "timestamp": datetime.utcnow().isoformat(),
            "correlation_id": str(uuid.uuid4()),
            "source_service": config.SERVICE_NAME,
            "version": "1.0",
            "order_id": str(order.id),
            "user_id": order.user_id,
            "total_amount": order.total_amount,
            "currency": order.currency,
            "confirmed_at": datetime.utcnow().isoformat(),
        }

        try:
            await self.producer.send_and_wait(
                "order.events",
                value=event,
                key=str(order.id).encode(),
            )
            logger.info(f"Published OrderConfirmed event for order {order.id}")
        except Exception as e:
            logger.error(f"Failed to publish OrderConfirmed event: {e}", exc_info=True)

    async def publish_order_cancelled(self, order: Order, reason: str) -> None:
        """Publish an OrderCancelled event."""
        if not self.producer:
            logger.warning("Producer not started, skipping event publication")
            return

        event = {
            "event_type": "order.cancelled",
            "timestamp": datetime.utcnow().isoformat(),
            "correlation_id": str(uuid.uuid4()),
            "source_service": config.SERVICE_NAME,
            "version": "1.0",
            "order_id": str(order.id),
            "user_id": order.user_id,
            "reason": reason,
            "cancelled_at": datetime.utcnow().isoformat(),
        }

        try:
            await self.producer.send_and_wait(
                "order.events",
                value=event,
                key=str(order.id).encode(),
            )
            logger.info(f"Published OrderCancelled event for order {order.id}")
        except Exception as e:
            logger.error(f"Failed to publish OrderCancelled event: {e}", exc_info=True)
