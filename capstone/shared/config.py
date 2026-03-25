"""
Base configuration for all microservices.
Service-specific configs extend this base.
"""

import os
from pydantic_settings import BaseSettings
from typing import Optional


class BaseConfig(BaseSettings):
    """Base configuration class for all services."""

    # Service info
    SERVICE_NAME: str = "microservice"
    SERVICE_VERSION: str = "1.0.0"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    DEBUG: bool = ENVIRONMENT == "development"

    # API
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_TITLE: str = "Microservice API"
    API_VERSION: str = "1.0.0"
    CORS_ORIGINS: list[str] = ["*"]
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: list[str] = ["*"]
    CORS_ALLOW_HEADERS: list[str] = ["*"]

    # Database
    DATABASE_URL: str = "postgresql://user:password@localhost/dbname"
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 10
    DATABASE_ECHO: bool = DEBUG
    DATABASE_FUTURE: bool = True

    # Redis
    REDIS_URL: str = "redis://redis:6379/0"
    REDIS_TTL: int = 3600  # 1 hour

    # Kafka
    KAFKA_BOOTSTRAP_SERVERS: str = "kafka:9092"
    KAFKA_CONSUMER_GROUP: str = "default-group"
    KAFKA_AUTO_OFFSET_RESET: str = "earliest"

    # Logging
    LOG_LEVEL: str = "INFO" if not DEBUG else "DEBUG"
    LOG_FORMAT: str = "json"

    # Security
    JWT_ALGORITHM: str = "HS256"
    JWT_SECRET_KEY: str = os.getenv(
        "JWT_SECRET_KEY", "your-secret-key-change-in-production"
    )
    JWT_EXPIRATION_HOURS: int = 24
    PASSWORD_MIN_LENGTH: int = 8
    PASSWORD_REQUIRE_SPECIAL: bool = True

    # Timeouts
    HTTP_TIMEOUT_SECONDS: int = 30
    DATABASE_TIMEOUT_SECONDS: int = 10

    # Features
    ENABLE_METRICS: bool = True
    ENABLE_TRACING: bool = True
    ENABLE_HEALTH_CHECK: bool = True

    class Config:
        env_file = ".env"
        case_sensitive = True
