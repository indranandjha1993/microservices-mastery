"""Notification service configuration."""

from pydantic_settings import BaseSettings


class NotificationServiceConfig(BaseSettings):
    """Configuration for the notification service."""

    SERVICE_NAME: str = "notification-service"
    SERVICE_VERSION: str = "1.0.0"
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8005
    API_TITLE: str = "Notification Service API"

    # Kafka
    KAFKA_BOOTSTRAP_SERVERS: str = "kafka:9092"
    KAFKA_CONSUMER_GROUP: str = "notification-service-group"

    # Email
    SMTP_HOST: str = "smtp.example.com"
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = "noreply@example.com"
    SMTP_PASSWORD: str = "password"
    SMTP_FROM: str = "noreply@example.com"
    ENABLE_EMAIL_SENDING: bool = False  # Set to False for mock mode

    class Config:
        env_file = ".env"
        case_sensitive = True
