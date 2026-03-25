"""
Kafka producer and consumer utilities using aiokafka.
Handles event serialization/deserialization and error handling.
"""

import json
import logging
from typing import Callable, Optional, Type, Any
from datetime import datetime

from aiokafka import AIOKafkaProducer, AIOKafkaConsumer
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class KafkaProducer:
    """Async Kafka producer wrapper for publishing events."""

    def __init__(self, bootstrap_servers: str = "kafka:9092"):
        """
        Initialize Kafka producer.

        Args:
            bootstrap_servers: Kafka broker addresses (comma-separated)
        """
        self.bootstrap_servers = bootstrap_servers
        self.producer: Optional[AIOKafkaProducer] = None

    async def start(self) -> None:
        """Start the Kafka producer."""
        self.producer = AIOKafkaProducer(
            bootstrap_servers=self.bootstrap_servers,
            value_serializer=lambda v: json.dumps(v, default=str).encode("utf-8"),
        )
        await self.producer.start()
        logger.info("Kafka producer started")

    async def stop(self) -> None:
        """Stop the Kafka producer."""
        if self.producer:
            await self.producer.stop()
            logger.info("Kafka producer stopped")

    async def send_event(
        self, topic: str, event: BaseModel, key: Optional[str] = None
    ) -> None:
        """
        Publish an event to Kafka.

        Args:
            topic: Kafka topic name
            event: Pydantic event model
            key: Optional partition key for ordering guarantees
        """
        if not self.producer:
            raise RuntimeError("Producer not started. Call start() first.")

        event_dict = event.model_dump()
        await self.producer.send_and_wait(
            topic, value=event_dict, key=key.encode() if key else None
        )
        logger.debug(f"Event published to {topic}: {event.event_type}")


class KafkaConsumer:
    """Async Kafka consumer wrapper for consuming events."""

    def __init__(
        self,
        topics: list[str],
        bootstrap_servers: str = "kafka:9092",
        group_id: str = "default-group",
        auto_offset_reset: str = "earliest",
    ):
        """
        Initialize Kafka consumer.

        Args:
            topics: List of topic names to subscribe to
            bootstrap_servers: Kafka broker addresses
            group_id: Consumer group ID
            auto_offset_reset: Where to start reading: 'earliest' or 'latest'
        """
        self.topics = topics
        self.bootstrap_servers = bootstrap_servers
        self.group_id = group_id
        self.auto_offset_reset = auto_offset_reset
        self.consumer: Optional[AIOKafkaConsumer] = None

    async def start(self) -> None:
        """Start the Kafka consumer."""
        self.consumer = AIOKafkaConsumer(
            *self.topics,
            bootstrap_servers=self.bootstrap_servers,
            group_id=self.group_id,
            auto_offset_reset=self.auto_offset_reset,
            value_deserializer=lambda m: json.loads(m.decode("utf-8")),
        )
        await self.consumer.start()
        logger.info(f"Kafka consumer started for topics: {self.topics}")

    async def stop(self) -> None:
        """Stop the Kafka consumer."""
        if self.consumer:
            await self.consumer.stop()
            logger.info("Kafka consumer stopped")

    async def consume_events(
        self,
        event_handler: Callable[[dict], Any],
        event_model: Optional[Type[BaseModel]] = None,
    ) -> None:
        """
        Consume events from Kafka and process them.

        Args:
            event_handler: Async callable that processes each event
            event_model: Optional Pydantic model to validate event structure
        """
        if not self.consumer:
            raise RuntimeError("Consumer not started. Call start() first.")

        try:
            async for message in self.consumer:
                try:
                    event_data = message.value

                    # Validate against model if provided
                    if event_model:
                        event = event_model(**event_data)
                        await event_handler(event)
                    else:
                        await event_handler(event_data)

                    logger.debug(f"Event processed: {event_data.get('event_type')}")

                except Exception as e:
                    logger.error(
                        f"Error processing event: {e}",
                        exc_info=True,
                        extra={"event": message.value},
                    )
                    # Continue processing other events; failed events are not retried
                    continue

        except Exception as e:
            logger.error(f"Consumer error: {e}", exc_info=True)
            raise


class EventBus:
    """High-level event bus for easy pub/sub."""

    def __init__(self, bootstrap_servers: str = "kafka:9092"):
        self.bootstrap_servers = bootstrap_servers
        self.producer = KafkaProducer(bootstrap_servers)
        self.consumers: dict[str, KafkaConsumer] = {}

    async def start(self) -> None:
        """Start the event bus producer and all consumers."""
        await self.producer.start()
        for consumer in self.consumers.values():
            await consumer.start()
        logger.info("Event bus started")

    async def stop(self) -> None:
        """Stop the event bus producer and all consumers."""
        await self.producer.stop()
        for consumer in self.consumers.values():
            await consumer.stop()
        logger.info("Event bus stopped")

    async def publish(self, topic: str, event: BaseModel) -> None:
        """Publish an event."""
        await self.producer.send_event(topic, event)

    def subscribe(
        self,
        topics: list[str],
        group_id: str,
        auto_offset_reset: str = "earliest",
    ) -> KafkaConsumer:
        """Register a consumer and return it for connection."""
        consumer = KafkaConsumer(
            topics=topics,
            bootstrap_servers=self.bootstrap_servers,
            group_id=group_id,
            auto_offset_reset=auto_offset_reset,
        )
        self.consumers[group_id] = consumer
        return consumer
