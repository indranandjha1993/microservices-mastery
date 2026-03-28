"""Order service configuration."""

from pydantic_settings import BaseSettings


class OrderServiceConfig(BaseSettings):
    """Configuration for the order service."""

    SERVICE_NAME: str = "order-service"
    SERVICE_VERSION: str = "1.0.0"
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8003
    API_TITLE: str = "Order Service API"

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://user:password@postgres-order:5432/order_service"
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 10
    DATABASE_ECHO: bool = False

    # Kafka
    KAFKA_BOOTSTRAP_SERVERS: str = "kafka:9092"
    KAFKA_CONSUMER_GROUP: str = "order-service-group"

    # Service URLs
    PRODUCT_SERVICE_URL: str = "http://product-service:8002"
    PAYMENT_SERVICE_URL: str = "http://payment-service:8004"

    class Config:
        env_file = ".env"
        case_sensitive = True
