"""Event publishing for the user service."""

import logging
from typing import Optional
from datetime import datetime
import uuid

from aiokafka import AIOKafkaProducer
import json

from app.models import User
from app.config import UserServiceConfig

logger = logging.getLogger(__name__)
config = UserServiceConfig()


class UserEventPublisher:
    """Publishes user-related events to Kafka."""

    def __init__(self):
        """Initialize the event publisher."""
        self.producer: Optional[AIOKafkaProducer] = None

    async def start(self) -> None:
        """Start the Kafka producer."""
        self.producer = AIOKafkaProducer(
            bootstrap_servers=config.KAFKA_BOOTSTRAP_SERVERS,
            value_serializer=lambda v: json.dumps(v, default=str).encode("utf-8"),
        )
        await self.producer.start()
        logger.info("User event publisher started")

    async def stop(self) -> None:
        """Stop the Kafka producer."""
        if self.producer:
            await self.producer.stop()
            logger.info("User event publisher stopped")

    async def publish_user_created(self, user: User) -> None:
        """
        Publish a UserCreated event.

        Args:
            user: The newly created user
        """
        if not self.producer:
            logger.warning("Producer not started, skipping event publication")
            return

        event = {
            "event_type": "user.created",
            "timestamp": datetime.utcnow().isoformat(),
            "correlation_id": str(uuid.uuid4()),
            "source_service": config.SERVICE_NAME,
            "version": "1.0",
            "user_id": str(user.id),
            "email": user.email,
            "username": user.username,
            "created_at": user.created_at.isoformat(),
        }

        try:
            await self.producer.send_and_wait(
                "user.events",
                value=event,
                key=str(user.id).encode(),
            )
            logger.info(f"Published UserCreated event for user {user.id}")
        except Exception as e:
            logger.error(f"Failed to publish UserCreated event: {e}", exc_info=True)
            # Don't raise; event publishing should not block user creation

    async def publish_user_updated(self, user: User) -> None:
        """
        Publish a UserUpdated event.

        Args:
            user: The updated user
        """
        if not self.producer:
            logger.warning("Producer not started, skipping event publication")
            return

        event = {
            "event_type": "user.updated",
            "timestamp": datetime.utcnow().isoformat(),
            "correlation_id": str(uuid.uuid4()),
            "source_service": config.SERVICE_NAME,
            "version": "1.0",
            "user_id": str(user.id),
            "email": user.email,
            "username": user.username,
            "updated_at": user.updated_at.isoformat(),
        }

        try:
            await self.producer.send_and_wait(
                "user.events",
                value=event,
                key=str(user.id).encode(),
            )
            logger.info(f"Published UserUpdated event for user {user.id}")
        except Exception as e:
            logger.error(f"Failed to publish UserUpdated event: {e}", exc_info=True)
