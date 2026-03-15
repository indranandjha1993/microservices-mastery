"""
Inventory Service - Choreography Pattern Implementation

Inventory service that listens for OrderCreated events and publishes
InventoryReserved or InventoryFailed events based on availability.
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


class ReservationStatus(str, Enum):
    """Reservation statuses"""
    RESERVED = "reserved"
    RELEASED = "released"
    FAILED = "failed"


@dataclass
class InventoryReservedEvent:
    """Event published when inventory is successfully reserved"""
    order_id: str
    items: list
    reservation_id: str
    timestamp: str

    def to_json(self) -> str:
        return json.dumps(asdict(self))


@dataclass
class InventoryFailedEvent:
    """Event published when inventory reservation fails"""
    order_id: str
    reason: str
    timestamp: str

    def to_json(self) -> str:
        return json.dumps(asdict(self))


class InventoryService:
    """Service for managing inventory in choreography pattern"""

    def __init__(self, bootstrap_servers: str = "localhost:9092"):
        self.bootstrap_servers = bootstrap_servers
        self.producer: Optional[AIOKafkaProducer] = None
        self.consumer: Optional[AIOKafkaConsumer] = None

        # Mock inventory database
        self.inventory: Dict[str, int] = {
            "prod-1": 100,
            "prod-2": 50,
            "prod-3": 200,
        }

        # Track reservations
        self.reservations: Dict[str, Dict[str, Any]] = {}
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
                "OrderCreated",
                bootstrap_servers=self.bootstrap_servers,
                group_id="inventory-service-group",
                auto_offset_reset="earliest",
                value_deserializer=lambda m: json.loads(m.decode("utf-8")),
            )
            await self.consumer.start()

            self.running = True
            logger.info("Inventory service started")

            # Start listening for order creation events
            asyncio.create_task(self._listen_for_orders())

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

        logger.info("Inventory service stopped")

    async def reserve_inventory(
        self,
        order_id: str,
        items: list
    ) -> tuple[bool, str]:
        """Reserve inventory for an order"""

        logger.info(f"Attempting to reserve inventory for order {order_id}")

        # Check availability
        for item in items:
            product_id = item.get("product_id")
            quantity = item.get("quantity")

            if product_id not in self.inventory:
                error_msg = f"Product not found: {product_id}"
                logger.warning(error_msg)
                return False, error_msg

            available = self.inventory[product_id]
            if available < quantity:
                error_msg = (
                    f"Insufficient inventory for {product_id}. "
                    f"Available: {available}, Required: {quantity}"
                )
                logger.warning(error_msg)
                return False, error_msg

        # Reserve inventory
        reservation_id = str(uuid.uuid4())

        for item in items:
            product_id = item.get("product_id")
            quantity = item.get("quantity")
            self.inventory[product_id] -= quantity

        self.reservations[reservation_id] = {
            "order_id": order_id,
            "items": items,
            "status": ReservationStatus.RESERVED.value,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        logger.info(
            f"Inventory reserved: {reservation_id} for order {order_id}"
        )

        return True, reservation_id

    async def release_inventory(self, order_id: str) -> bool:
        """Release reserved inventory"""

        # Find reservation
        reservation = None
        reservation_id = None

        for res_id, res in self.reservations.items():
            if res.get("order_id") == order_id:
                reservation = res
                reservation_id = res_id
                break

        if not reservation:
            logger.warning(f"No reservation found for order {order_id}")
            return False

        # Release inventory
        for item in reservation.get("items", []):
            product_id = item.get("product_id")
            quantity = item.get("quantity")
            self.inventory[product_id] += quantity

        self.reservations[reservation_id]["status"] = (
            ReservationStatus.RELEASED.value
        )

        logger.info(f"Inventory released for order {order_id}")
        return True

    async def get_inventory(self) -> Dict[str, int]:
        """Get current inventory levels"""
        return self.inventory.copy()

    async def get_reservation(self, reservation_id: str) -> Optional[Dict]:
        """Get reservation details"""
        return self.reservations.get(reservation_id)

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

    async def _listen_for_orders(self) -> None:
        """Listen for OrderCreated events"""

        if not self.consumer:
            return

        try:
            async for message in self.consumer:
                event = message.value

                if message.topic == "OrderCreated":
                    order_id = event.get("order_id")
                    items = event.get("items")

                    logger.info(
                        f"Received OrderCreated event for {order_id}"
                    )

                    # Try to reserve inventory
                    success, result = await self.reserve_inventory(
                        order_id,
                        items
                    )

                    if success:
                        # Publish InventoryReserved
                        event = InventoryReservedEvent(
                            order_id=order_id,
                            items=items,
                            reservation_id=result,
                            timestamp=datetime.now(timezone.utc).isoformat(),
                        )

                        await self._publish_event(
                            "InventoryReserved",
                            event.to_json()
                        )

                    else:
                        # Publish InventoryFailed
                        event = InventoryFailedEvent(
                            order_id=order_id,
                            reason=result,
                            timestamp=datetime.now(timezone.utc).isoformat(),
                        )

                        await self._publish_event(
                            "InventoryFailed",
                            event.to_json()
                        )

        except Exception as e:
            logger.error(f"Error listening for orders: {e}")


# Demo usage
async def demo():
    """Demonstrate inventory service"""

    print("=== Inventory Service Demo ===\n")

    service = InventoryService()
    await service.start()

    try:
        # Check initial inventory
        inventory = await service.get_inventory()
        print(f"Initial inventory: {inventory}\n")

        # Simulate reservation
        print("Reserving inventory...\n")

        items = [
            {"product_id": "prod-1", "quantity": 5},
            {"product_id": "prod-2", "quantity": 3},
        ]

        success, result = await service.reserve_inventory(
            order_id="order-123",
            items=items
        )

        if success:
            print(f"Reservation successful: {result}\n")
            reservation = await service.get_reservation(result)
            print(f"Reservation details: {reservation}\n")
        else:
            print(f"Reservation failed: {result}\n")

        # Check updated inventory
        inventory = await service.get_inventory()
        print(f"Updated inventory: {inventory}\n")

        # Release inventory
        print("Releasing inventory...\n")

        await service.release_inventory("order-123")

        # Check final inventory
        inventory = await service.get_inventory()
        print(f"Final inventory: {inventory}\n")

        await asyncio.sleep(1)

    finally:
        await service.stop()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(demo())
