"""Kafka consumer for notification service."""

import asyncio
import json
import logging
from aiokafka import AIOKafkaConsumer

from app.config import NotificationServiceConfig
from app.email_sender import EmailSender

logger = logging.getLogger(__name__)
config = NotificationServiceConfig()


class NotificationConsumer:
    """Consumes events from Kafka and sends notifications."""

    def __init__(self):
        """Initialize consumer."""
        self.consumer: AIOKafkaConsumer | None = None
        self.email_sender = EmailSender()
        self.running = False

    async def start(self) -> None:
        """Start the Kafka consumer."""
        self.consumer = AIOKafkaConsumer(
            "order.events",
            "payment.events",
            bootstrap_servers=config.KAFKA_BOOTSTRAP_SERVERS,
            group_id=config.KAFKA_CONSUMER_GROUP,
            auto_offset_reset="earliest",
            value_deserializer=lambda m: json.loads(m.decode("utf-8")),
        )
        await self.consumer.start()
        self.running = True
        logger.info("Notification consumer started")

    async def stop(self) -> None:
        """Stop the Kafka consumer."""
        if self.consumer:
            await self.consumer.stop()
            self.running = False
            logger.info("Notification consumer stopped")

    async def run(self) -> None:
        """Run the consumer loop."""
        if not self.consumer:
            raise RuntimeError("Consumer not started")

        try:
            async for message in self.consumer:
                try:
                    event = message.value
                    await self._handle_event(event)
                except Exception as e:
                    logger.error(f"Error processing event: {e}", exc_info=True)

        except asyncio.CancelledError:
            logger.info("Consumer cancelled")
        except Exception as e:
            logger.error(f"Consumer error: {e}", exc_info=True)

    async def _handle_event(self, event: dict) -> None:
        """
        Handle an event and send appropriate notification.

        Args:
            event: Event data
        """
        event_type = event.get("event_type")
        logger.info(f"Processing event: {event_type}")

        if event_type == "order.placed":
            await self._handle_order_placed(event)
        elif event_type == "order.confirmed":
            await self._handle_order_confirmed(event)
        elif event_type == "payment.processed":
            await self._handle_payment_processed(event)
        elif event_type == "order.shipped":
            await self._handle_order_shipped(event)
        else:
            logger.debug(f"No handler for event type: {event_type}")

    async def _handle_order_placed(self, event: dict) -> None:
        """Handle OrderPlaced event."""
        order_id = event.get("order_id")
        user_email = event.get("user_email", "customer@example.com")
        total_amount = event.get("total_amount", 0)

        success = await self.email_sender.send_order_confirmation(
            user_email, order_id, total_amount
        )

        if success:
            logger.info(f"Order confirmation sent for order {order_id}")
        else:
            logger.warning(f"Failed to send order confirmation for order {order_id}")

    async def _handle_order_confirmed(self, event: dict) -> None:
        """Handle OrderConfirmed event."""
        order_id = event.get("order_id")
        user_email = event.get("user_email", "customer@example.com")

        logger.info(f"Order confirmed: {order_id}")

    async def _handle_payment_processed(self, event: dict) -> None:
        """Handle PaymentProcessed event."""
        order_id = event.get("order_id")
        user_email = event.get("user_email", "customer@example.com")
        amount = event.get("amount", 0)

        success = await self.email_sender.send_payment_receipt(
            user_email, order_id, amount
        )

        if success:
            logger.info(f"Payment receipt sent for order {order_id}")
        else:
            logger.warning(f"Failed to send payment receipt for order {order_id}")

    async def _handle_order_shipped(self, event: dict) -> None:
        """Handle OrderShipped event."""
        order_id = event.get("order_id")
        user_email = event.get("user_email", "customer@example.com")
        tracking_number = event.get("tracking_number")

        success = await self.email_sender.send_shipment_notification(
            user_email, order_id, tracking_number
        )

        if success:
            logger.info(f"Shipment notification sent for order {order_id}")
        else:
            logger.warning(f"Failed to send shipment notification for order {order_id}")
