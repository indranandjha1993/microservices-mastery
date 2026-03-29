"""Event publishing for the payment service."""

import logging
from datetime import datetime
import uuid
import json

from aiokafka import AIOKafkaProducer

from app.models import Payment
from app.config import PaymentServiceConfig

logger = logging.getLogger(__name__)
config = PaymentServiceConfig()


class PaymentEventPublisher:
    """Publishes payment-related events to Kafka."""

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
        logger.info("Payment event publisher started")

    async def stop(self) -> None:
        """Stop the Kafka producer."""
        if self.producer:
            await self.producer.stop()
            logger.info("Payment event publisher stopped")

    async def publish_payment_initiated(self, payment: Payment) -> None:
        """Publish a PaymentInitiated event."""
        if not self.producer:
            return

        event = {
            "event_type": "payment.initiated",
            "timestamp": datetime.utcnow().isoformat(),
            "correlation_id": str(uuid.uuid4()),
            "source_service": config.SERVICE_NAME,
            "version": "1.0",
            "payment_id": str(payment.id),
            "order_id": payment.order_id,
            "user_id": payment.user_id,
            "amount": payment.amount,
            "currency": payment.currency,
            "initiated_at": datetime.utcnow().isoformat(),
        }

        try:
            await self.producer.send_and_wait(
                "payment.events",
                value=event,
                key=payment.order_id.encode(),
            )
            logger.info(f"Published PaymentInitiated event for payment {payment.id}")
        except Exception as e:
            logger.error(f"Failed to publish PaymentInitiated event: {e}", exc_info=True)

    async def publish_payment_processed(self, payment: Payment) -> None:
        """Publish a PaymentProcessed event."""
        if not self.producer:
            return

        event = {
            "event_type": "payment.processed",
            "timestamp": datetime.utcnow().isoformat(),
            "correlation_id": str(uuid.uuid4()),
            "source_service": config.SERVICE_NAME,
            "version": "1.0",
            "payment_id": str(payment.id),
            "order_id": payment.order_id,
            "user_id": payment.user_id,
            "amount": payment.amount,
            "currency": payment.currency,
            "transaction_id": payment.transaction_id,
            "processed_at": datetime.utcnow().isoformat(),
        }

        try:
            await self.producer.send_and_wait(
                "payment.events",
                value=event,
                key=payment.order_id.encode(),
            )
            logger.info(f"Published PaymentProcessed event for payment {payment.id}")
        except Exception as e:
            logger.error(f"Failed to publish PaymentProcessed event: {e}", exc_info=True)

    async def publish_payment_failed(self, payment: Payment) -> None:
        """Publish a PaymentFailed event."""
        if not self.producer:
            return

        event = {
            "event_type": "payment.failed",
            "timestamp": datetime.utcnow().isoformat(),
            "correlation_id": str(uuid.uuid4()),
            "source_service": config.SERVICE_NAME,
            "version": "1.0",
            "payment_id": str(payment.id),
            "order_id": payment.order_id,
            "user_id": payment.user_id,
            "amount": payment.amount,
            "currency": payment.currency,
            "error_message": payment.error_message or "Unknown error",
            "failed_at": datetime.utcnow().isoformat(),
        }

        try:
            await self.producer.send_and_wait(
                "payment.events",
                value=event,
                key=payment.order_id.encode(),
            )
            logger.info(f"Published PaymentFailed event for payment {payment.id}")
        except Exception as e:
            logger.error(f"Failed to publish PaymentFailed event: {e}", exc_info=True)
