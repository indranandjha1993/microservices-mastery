"""Payment service configuration."""

from pydantic_settings import BaseSettings


class PaymentServiceConfig(BaseSettings):
    """Configuration for the payment service."""

    SERVICE_NAME: str = "payment-service"
    SERVICE_VERSION: str = "1.0.0"
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8004
    API_TITLE: str = "Payment Service API"

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://user:password@postgres-payment:5432/payment_service"
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 10
    DATABASE_ECHO: bool = False

    # Kafka
    KAFKA_BOOTSTRAP_SERVERS: str = "kafka:9092"
    KAFKA_CONSUMER_GROUP: str = "payment-service-group"

    # Stripe (mock in development)
    STRIPE_API_KEY: str = "sk_test_mock_key"
    STRIPE_WEBHOOK_SECRET: str = "whsec_test_mock"

    class Config:
        env_file = ".env"
        case_sensitive = True
