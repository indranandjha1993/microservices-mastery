"""Product service configuration."""

from pydantic_settings import BaseSettings


class ProductServiceConfig(BaseSettings):
    """Configuration for the product service."""

    SERVICE_NAME: str = "product-service"
    SERVICE_VERSION: str = "1.0.0"
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8002
    API_TITLE: str = "Product Service API"

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://user:password@postgres-product:5432/product_service"
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 10
    DATABASE_ECHO: bool = False

    # Redis
    REDIS_URL: str = "redis://redis:6379/1"
    REDIS_TTL: int = 3600

    # Kafka
    KAFKA_BOOTSTRAP_SERVERS: str = "kafka:9092"
    KAFKA_CONSUMER_GROUP: str = "product-service-group"

    class Config:
        env_file = ".env"
        case_sensitive = True
