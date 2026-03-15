"""
Payment Service - Choreography Pattern Implementation

Payment service that listens for InventoryReserved events and publishes
PaymentProcessed or PaymentFailed events.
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


class PaymentStatus(str, Enum):
    """Payment statuses"""
    PROCESSED = "processed"
    FAILED = "failed"
    REFUNDED = "refunded"


@dataclass
class PaymentProcessedEvent:
    """Event published when payment is successfully processed"""
    order_id: str
    transaction_id: str
    amount: float
    timestamp: str

    def to_json(self) -> str:
        return json.dumps(asdict(self))


@dataclass
class PaymentFailedEvent:
    """Event published when payment processing fails"""
    order_id: str
    reason: str
    timestamp: str

    def to_json(self) -> str:
        return json.dumps(asdict(self))


@dataclass
class OrderConfirmedEvent:
    """Event published when order is confirmed (payment successful)"""
    order_id: str
    transaction_id: str
    timestamp: str

    def to_json(self) -> str:
        return json.dumps(asdict(self))


class PaymentService:
    """Service for managing payments in choreography pattern"""

    def __init__(self, bootstrap_servers: str = "localhost:9092"):
        self.bootstrap_servers = bootstrap_servers
        self.producer: Optional[AIOKafkaProducer] = None
        self.consumer: Optional[AIOKafkaConsumer] = None

        # Track payments
        self.payments: Dict[str, Dict[str, Any]] = {}

        # Simulate failed payment for certain amounts
        self.fail_on_amounts: set = {666.66}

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
                "InventoryReserved",
                bootstrap_servers=self.bootstrap_servers,
                group_id="payment-service-group",
                auto_offset_reset="earliest",
                value_deserializer=lambda m: json.loads(m.decode("utf-8")),
            )
            await self.consumer.start()

            self.running = True
            logger.info("Payment service started")

            # Start listening for inventory reserved events
            asyncio.create_task(self._listen_for_reservations())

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

        logger.info("Payment service stopped")

    async def process_payment(
        self,
        order_id: str,
        amount: float
    ) -> tuple[bool, str]:
        """Process payment for an order"""

        logger.info(f"Processing payment for order {order_id}: ${amount}")

        # Simulate payment processing
        await asyncio.sleep(0.1)

        # Check if payment should fail
        if amount in self.fail_on_amounts:
            error_msg = "Payment declined by bank"
            logger.warning(f"Payment failed: {error_msg}")
            return False, error_msg

        # Simulate occasional failures
        if amount > 10000:
            error_msg = "Amount exceeds transaction limit"
            logger.warning(f"Payment failed: {error_msg}")
            return False, error_msg

        # Success
        transaction_id = str(uuid.uuid4())

        self.payments[transaction_id] = {
            "order_id": order_id,
            "amount": amount,
            "status": PaymentStatus.PROCESSED.value,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        logger.info(f"Payment processed: {transaction_id} for ${amount}")

        return True, transaction_id

    async def refund_payment(self, transaction_id: str) -> bool:
        """Refund a payment"""

        if transaction_id not in self.payments:
            logger.warning(f"Transaction not found: {transaction_id}")
            return False

        payment = self.payments[transaction_id]

        # Simulate refund processing
        await asyncio.sleep(0.1)

        payment["status"] = PaymentStatus.REFUNDED.value

        logger.info(
            f"Payment refunded: {transaction_id} "
            f"for ${payment.get('amount')}"
        )

        return True

    async def get_payment(self, transaction_id: str) -> Optional[Dict]:
        """Get payment details"""
        return self.payments.get(transaction_id)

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

    async def _listen_for_reservations(self) -> None:
        """Listen for InventoryReserved events"""

        if not self.consumer:
            return

        try:
            async for message in self.consumer:
                event = message.value

                if message.topic == "InventoryReserved":
                    order_id = event.get("order_id")

                    logger.info(
                        f"Received InventoryReserved event for {order_id}"
                    )

                    # Get amount from order context
                    # (In real system, this would come from order service)
                    amount = event.get("amount", 100.00)

                    # Try to process payment
                    success, result = await self.process_payment(
                        order_id,
                        amount
                    )

                    if success:
                        # Publish PaymentProcessed and OrderConfirmed
                        payment_event = PaymentProcessedEvent(
                            order_id=order_id,
                            transaction_id=result,
                            amount=amount,
                            timestamp=datetime.now(timezone.utc).isoformat(),
                        )

                        await self._publish_event(
                            "PaymentProcessed",
                            payment_event.to_json()
                        )

                        # Also publish OrderConfirmed for order service
                        order_event = OrderConfirmedEvent(
                            order_id=order_id,
                            transaction_id=result,
                            timestamp=datetime.now(timezone.utc).isoformat(),
                        )

                        await self._publish_event(
                            "OrderConfirmed",
                            order_event.to_json()
                        )

                    else:
                        # Publish PaymentFailed
                        event = PaymentFailedEvent(
                            order_id=order_id,
                            reason=result,
                            timestamp=datetime.now(timezone.utc).isoformat(),
                        )

                        await self._publish_event(
                            "PaymentFailed",
                            event.to_json()
                        )

                        # Trigger inventory release
                        await self._publish_event(
                            "InventoryCompensation",
                            json.dumps({"order_id": order_id})
                        )

        except Exception as e:
            logger.error(f"Error listening for reservations: {e}")


# Demo usage
async def demo():
    """Demonstrate payment service"""

    print("=== Payment Service Demo ===\n")

    service = PaymentService()
    await service.start()

    try:
        # Test successful payment
        print("Processing payment...\n")

        success, result = await service.process_payment(
            order_id="order-123",
            amount=299.99
        )

        if success:
            print(f"Payment successful: {result}\n")

            payment = await service.get_payment(result)
            print(f"Payment details: {payment}\n")

            # Test refund
            print("Refunding payment...\n")
            await service.refund_payment(result)

            payment = await service.get_payment(result)
            print(f"Updated payment: {payment}\n")

        else:
            print(f"Payment failed: {result}\n")

        await asyncio.sleep(1)

    finally:
        await service.stop()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(demo())
