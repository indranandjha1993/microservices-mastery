"""User service configuration."""

from pydantic_settings import BaseSettings


class UserServiceConfig(BaseSettings):
    """Configuration for the user service."""

    SERVICE_NAME: str = "user-service"
    SERVICE_VERSION: str = "1.0.0"
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8001
    API_TITLE: str = "User Service API"

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://user:password@postgres-user:5432/user_service"
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 10
    DATABASE_ECHO: bool = False

    # Kafka
    KAFKA_BOOTSTRAP_SERVERS: str = "kafka:9092"
    KAFKA_CONSUMER_GROUP: str = "user-service-group"

    # JWT
    JWT_ALGORITHM: str = "HS256"
    JWT_SECRET_KEY: str = "your-user-service-secret-key"
    JWT_EXPIRATION_HOURS: int = 24

    # Security
    PASSWORD_MIN_LENGTH: int = 8

    class Config:
        env_file = ".env"
        case_sensitive = True
